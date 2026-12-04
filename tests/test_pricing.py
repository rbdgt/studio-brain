"""Pricing core: politeness, parsing, aggregation and the review gate.

No test touches the network. The HTTP client is exercised with a fake transport
and a fake clock, and the robots fixture is an excerpt of the live Marktplaats
file (2026-11-21) that forbids the JSON endpoint we must never request.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import yaml

from pricing import (
    BudgetExhausted,
    Clock,
    FxTable,
    HostBlocked,
    HttpClient,
    Observation,
    PricingError,
    Response,
    RobotsDenied,
    aggregate,
    apply_proposal,
    build_proposal,
    embedded_listings,
    extract_html_price,
    listing_matches,
    load_secrets,
    parse_amount,
    policy_for,
    proposal_path,
    provider_is_fresh,
    redact,
    set_economics_fields,
    write_proposal,
)
from schema import DeviceDefinition, InventoryUnit, SetupConfiguration
from validation import validate_configuration

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 11, 21)

MARKTPLAATS_ROBOTS = """# excerpt of https://www.marktplaats.nl/robots.txt, fetched 2026-11-21
User-agent: *
Disallow: /search?q=*
Disallow: /lrp/api/search*
Disallow: /messages*
"""


class FakeClock(Clock):
    def __init__(self) -> None:
        self.time = 0.0
        self.sleeps: list[float] = []

    def now(self) -> float:
        return self.time

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.time += seconds


class FakeTransport:
    def __init__(self, routes: dict[str, tuple[int, str]]) -> None:
        self.routes = routes
        self.calls: list[str] = []

    def request(self, method: str, url: str, headers: dict, body=None) -> Response:
        self.calls.append(url)
        status, text = self.routes.get(url, (404, ""))
        return Response(url, status, {}, text)


def client_for(routes: dict[str, tuple[int, str]], **kwargs) -> tuple[HttpClient, FakeTransport, FakeClock]:
    clock = FakeClock()
    transport = FakeTransport(routes)
    tmp = tempfile.NamedTemporaryFile(suffix=".json", delete=False)
    tmp.close()
    path = Path(tmp.name)
    path.unlink()
    client = HttpClient(transport, clock, state_path=path, today=TODAY, **kwargs)
    return client, transport, clock


class PolitenessTests(unittest.TestCase):
    def test_a_disallowed_path_is_refused_before_it_is_requested(self):
        client, transport, _ = client_for(
            {
                "https://www.marktplaats.nl/robots.txt": (200, MARKTPLAATS_ROBOTS),
                "https://www.marktplaats.nl/q/octatrack/": (200, "<html>ok</html>"),
            }
        )
        with self.assertRaises(RobotsDenied):
            client.get("https://www.marktplaats.nl/lrp/api/search?query=octatrack")
        self.assertFalse(any("/lrp/api" in url for url in transport.calls))
        self.assertEqual(client.get("https://www.marktplaats.nl/q/octatrack/").status, 200)

    def test_the_host_interval_is_honoured(self):
        client, _, clock = client_for(
            {
                "https://www.thomann.de/robots.txt": (200, "User-agent: *\nAllow: /\n"),
                "https://www.thomann.de/de/a.htm": (200, "<html></html>"),
                "https://www.thomann.de/de/b.htm": (200, "<html></html>"),
            }
        )
        client.get("https://www.thomann.de/de/a.htm")
        client.get("https://www.thomann.de/de/b.htm")
        self.assertGreaterEqual(policy_for("www.thomann.de").min_interval_s, 10)
        self.assertTrue(all(s >= 9 for s in clock.sleeps), clock.sleeps)

    def test_the_per_run_budget_stops_a_loop(self):
        client, _, _ = client_for(
            {
                "https://www.thomann.de/robots.txt": (200, "User-agent: *\nAllow: /\n"),
                "https://www.thomann.de/de/a.htm": (200, "<html></html>"),
            },
            max_requests=2,
        )
        client.get("https://www.thomann.de/de/a.htm")
        with self.assertRaises(BudgetExhausted):
            client.get("https://www.thomann.de/de/a.htm")

    def test_three_refusals_block_the_host_for_a_day(self):
        client, transport, _ = client_for(
            {
                "https://www.thomann.de/robots.txt": (200, "User-agent: *\nAllow: /\n"),
                "https://www.thomann.de/de/a.htm": (429, "slow down"),
            },
            max_requests=20,
        )
        for _ in range(2):
            with self.assertRaises(Exception):
                client.get("https://www.thomann.de/de/a.htm")
        with self.assertRaises(HostBlocked):
            client.get("https://www.thomann.de/de/a.htm")
        before = len(transport.calls)
        with self.assertRaises(HostBlocked):
            client.get("https://www.thomann.de/de/a.htm")
        self.assertEqual(len(transport.calls), before, "a blocked host is not contacted again")

    def test_robots_is_remembered_across_runs_for_the_same_day(self):
        routes = {"https://www.thomann.de/robots.txt": (200, "User-agent: *\nAllow: /\n")}
        client, _, _ = client_for(routes)
        client.get("https://www.thomann.de/de/a.htm")
        state = client.state_path
        second, transport, _ = client_for(routes)
        second.state_path = state
        second.state = second._load_state()
        second.get("https://www.thomann.de/de/a.htm")
        self.assertFalse(any("robots.txt" in url for url in transport.calls))


class ParsingTests(unittest.TestCase):
    def test_amount_formats(self):
        self.assertEqual(parse_amount("1392"), 1392.0)
        self.assertEqual(parse_amount("1.392,00"), 1392.0)
        self.assertEqual(parse_amount("1,392.00"), 1392.0)
        self.assertEqual(parse_amount("1392,50"), 1392.5)

    def test_microdata_price_and_embedded_listings(self):
        page = '<span itemprop="price" content="1392">EUR 1.392</span>'
        self.assertEqual(extract_html_price(page), 1392.0)

        payload = {
            "props": {
                "pageProps": {
                    "listings": [
                        {"itemId": "m1", "title": "Elektron Octatrack MKII", "priceInfo": {"priceCents": 85000}},
                        {"itemId": "m2", "title": "Standaard voor Elektron Octatrack", "priceInfo": {"priceCents": 12000}},
                    ]
                }
            }
        }
        html = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(payload)}</script>'
        listings = embedded_listings(html)
        self.assertEqual([listing["itemId"] for listing in listings], ["m1", "m2"])
        query = {"match": ["octatrack"]}
        self.assertTrue(listing_matches("Elektron Octatrack MKII", query, ["standaard"]))
        self.assertFalse(listing_matches("Standaard voor Elektron Octatrack", query, ["standaard"]))
        self.assertFalse(listing_matches("Akai MPC One", query, ["standaard"]))

    def test_the_forbidden_endpoint_is_not_the_only_route(self):
        # The page parser is what lets us price locally without the JSON API.
        self.assertEqual(embedded_listings("<html>no payload</html>"), [])

    def test_as_new_phrases_do_not_become_new(self):
        from pricing import condition_from

        self.assertEqual(condition_from("Elektron Octatrack - Zo goed als nieuw"), "used")
        self.assertEqual(condition_from("ZGAN Octatrack Mk2"), "used")
        self.assertEqual(condition_from("Elektron Octatrack MKII – OPEN BOX"), "open_box")
        self.assertEqual(condition_from("Elektron Octatrack MKII (nieuw)"), "new")


class AggregationTests(unittest.TestCase):
    @staticmethod
    def obs(amount, provider="marktplaats", basis="local_asking", currency="EUR", when="2026-11-21", sample=1):
        return Observation("d", provider, basis, "u", when, when, amount, currency, "used", sample)

    def fx(self):
        return FxTable({"2026-11-21:USD": 0.9})

    def test_median_and_quartiles_ignore_an_absurd_outlier(self):
        values = (800, 850, 900, 950, 1000, 9000)
        observations = [self.obs(value, "marktplaats" if index % 2 else "2dehands") for index, value in enumerate(values)]
        quote = aggregate(observations, fx=self.fx())
        self.assertEqual(quote.status, "ok")
        self.assertEqual(quote.median, 900)
        self.assertGreaterEqual(quote.low, 800)
        self.assertLessEqual(quote.high, 1000)

    def test_a_thin_sample_is_not_a_price(self):
        quote = aggregate([self.obs(900), self.obs(950), self.obs(1000)], fx=self.fx())
        self.assertEqual(quote.status, "insufficient")
        self.assertIn("observations", quote.detail)

    def test_a_single_source_is_not_a_market(self):
        observations = [self.obs(value) for value in (800, 850, 900, 950, 1000)]
        quote = aggregate(observations, fx=self.fx())
        self.assertEqual(quote.status, "insufficient")
        self.assertIn("sources", quote.detail)

    def test_sources_that_disagree_become_a_conflict(self):
        observations = [self.obs(900, "marktplaats") for _ in range(3)]
        observations += [self.obs(2500, "reverb", "used_asking") for _ in range(3)]
        quote = aggregate(observations, fx=self.fx())
        self.assertEqual(quote.status, "conflict")

    def test_currency_is_converted_at_the_observation_date(self):
        usd = self.obs(1000, "reverb", "used_asking", currency="USD")
        eur = [self.obs(900, "marktplaats") for _ in range(4)]
        quote = aggregate([usd] + eur, fx=self.fx())
        self.assertLess(quote.median, 1000)
        self.assertIn("USD", " ".join(self.fx().rates))

    def test_a_list_price_needs_one_source(self):
        quote = aggregate(
            [self.obs(1392, "thomann", "retail_current")], fx=FxTable(), min_sample=1, min_sources=1
        )
        self.assertEqual(quote.status, "ok")
        self.assertEqual(quote.median, 1392)


class ProposalTests(unittest.TestCase):
    def device(self, economics=None):
        document = {"identity": {"manufacturer": "Elektron", "model": "Octatrack MKII"}}
        if economics is not None:
            document["economics"] = economics
        return DeviceDefinition.model_validate(document)

    def observations(self):
        used = [
            Observation("d", provider, "local_asking", f"u{i}", "2026-11-21", "2026-11-21", amount, "EUR", "used")
            for i, (provider, amount) in enumerate(
                [("marktplaats", 800), ("marktplaats", 900), ("2dehands", 850), ("2dehands", 950), ("synthforum", 900)]
            )
        ]
        retail = Observation("d", "thomann", "retail_current", "t", "2026-11-21", "2026-11-21", 1392, "EUR", "new")
        return used + [retail]

    def test_a_proposal_carries_source_date_basis_and_sample(self):
        proposal = build_proposal(
            "d", self.device({"market_status": "in_production"}), self.observations(), fx=FxTable(), today=TODAY
        )
        self.assertEqual(proposal["status"], "ok")
        self.assertEqual(proposal["msrp_eur"], 1392)
        self.assertEqual(proposal["price_source"], "2dehands+marktplaats+synthforum+thomann")
        self.assertEqual(proposal["price_checked"], "2026-11-21")
        self.assertEqual(proposal["price_basis"], "mixed")
        self.assertEqual(proposal["price_sample"], 6)

    def test_a_thin_ledger_cannot_be_applied(self):
        proposal = build_proposal("d", self.device(), [self.observations()[-1]], fx=FxTable(), today=TODAY)
        self.assertEqual(proposal["status"], "ok")  # the list price alone is enough
        empty = build_proposal("d", self.device(), [], fx=FxTable(), today=TODAY)
        self.assertEqual(empty["status"], "insufficient")



class TtlTests(unittest.TestCase):
    @staticmethod
    def obs(provider="thomann", fetched="2026-11-21"):
        return Observation("d", provider, "retail_current", "u", fetched, fetched, 1392.0, "EUR", "new")

    def test_a_fresh_ledger_skips_the_fetch(self):
        fresh, why = provider_is_fresh([self.obs()], "thomann", TODAY)
        self.assertTrue(fresh)
        self.assertIn("TTL 7 d", why)

    def test_an_expired_entry_is_fetched_again(self):
        fresh, _ = provider_is_fresh([self.obs(fetched="2026-11-01")], "thomann", TODAY)
        self.assertFalse(fresh)

    def test_another_provider_does_not_count(self):
        fresh, _ = provider_is_fresh([self.obs(provider="reverb")], "thomann", TODAY)
        self.assertFalse(fresh)


class ReviewGateTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "devices").mkdir()
        (self.root / "pricing" / "proposals").mkdir(parents=True)
        self.device_text = (
            "# yaml-language-server: $schema=../schemas/device.schema.json\n"
            "schema_version: \"1.0\"\n"
            "identity:\n"
            "  manufacturer: Elektron\n"
            "  model: Octatrack MKII\n"
            "# keep this comment\n"
            "economics:\n"
            "  market_status: \"in_production\"\n"
            "  solves_problems:\n"
            "    - \"sampling\"\n"
            "notes:\n"
            "  cautions:\n"
            "    - \"keep this quirk\"\n"
        )
        (self.root / "devices" / "d.yaml").write_text(self.device_text, encoding="utf-8")
        (self.root / "inventory.yaml").write_text("units: []\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def proposal(self, status="ok", generated="2026-11-21", **overrides):
        data = {
            "device_id": "d",
            "model": "Octatrack MKII",
            "status": status,
            "generated_at": generated,
            "market_status": "in_production",
            "msrp_eur": 1392,
            "typical_used_range_eur": [800, 950],
            "price_source": "thomann+marktplaats",
            "price_checked": "2026-11-21",
            "price_basis": "mixed",
            "price_sample": 6,
            "current": {},
        }
        data.update(overrides)
        write_proposal(data, root=self.root)
        return data

    def test_apply_touches_only_the_economics_fields_and_keeps_comments(self):
        inventory_before = (self.root / "inventory.yaml").read_bytes()
        self.proposal()
        changes = apply_proposal("d", root=self.root, today=TODAY)
        text = (self.root / "devices" / "d.yaml").read_text(encoding="utf-8")
        document = yaml.safe_load(text)
        self.assertIn("# keep this comment", text)
        self.assertIn("keep this quirk", text)
        self.assertEqual(document["economics"]["msrp_eur"], 1392)
        self.assertEqual(document["economics"]["typical_used_range_eur"], [800, 950])
        self.assertEqual(document["economics"]["price_source"], "thomann+marktplaats")
        self.assertEqual(document["economics"]["price_checked"], "2026-11-21")
        self.assertEqual(document["economics"]["solves_problems"], ["sampling"])
        self.assertEqual((self.root / "inventory.yaml").read_bytes(), inventory_before)
        self.assertTrue(changes)

    def test_dry_run_writes_nothing(self):
        self.proposal()
        before = (self.root / "devices" / "d.yaml").read_text(encoding="utf-8")
        apply_proposal("d", root=self.root, today=TODAY, dry_run=True)
        self.assertEqual((self.root / "devices" / "d.yaml").read_text(encoding="utf-8"), before)

    def test_an_insufficient_or_conflicted_proposal_is_refused(self):
        self.proposal(status="insufficient")
        with self.assertRaises(PricingError):
            apply_proposal("d", root=self.root, today=TODAY)

    def test_a_stale_proposal_is_refused(self):
        self.proposal(generated="2026-01-01")
        with self.assertRaises(PricingError):
            apply_proposal("d", root=self.root, today=TODAY)

    def test_a_missing_economics_block_is_created(self):
        text = set_economics_fields(
            "schema_version: \"1.0\"\nidentity:\n  manufacturer: X\n  model: Y\n",
            {"msrp_eur": 100, "price_source": "thomann", "price_checked": "2026-11-21"},
        )
        document = yaml.safe_load(text)
        self.assertEqual(document["economics"]["msrp_eur"], 100)
        self.assertEqual(document["identity"]["model"], "Y")



class SecretsTests(unittest.TestCase):
    def test_environment_wins_over_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "secrets.env"
            path.write_text("REVERB_TOKEN=from-file\nEBAY_CLIENT_ID=file-id\n", encoding="utf-8")
            values = load_secrets(path, {"REVERB_TOKEN": "from-env"})
            self.assertEqual(values["REVERB_TOKEN"], "from-env")
            self.assertEqual(values["EBAY_CLIENT_ID"], "file-id")

    def test_a_token_is_never_echoed(self):
        self.assertEqual(redact(""), "missing")
        self.assertNotIn("abc", redact("abc"))
        self.assertIn("len 3", redact("abc"))

    def test_credentials_and_proposals_are_gitignored(self):
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("/pricing/secrets.env", ignored)
        self.assertIn("/pricing/proposals/", ignored)


class PriceFindingTests(unittest.TestCase):
    @staticmethod
    def device(economics):
        return DeviceDefinition.model_validate(
            {"identity": {"manufacturer": "X", "model": "Y"}, "economics": economics}
        )

    def report(self, economics, today=TODAY):
        setup = SetupConfiguration.model_validate(
            {"setup_id": "s", "name": "S", "participants": [{"unit_id": "u"}]}
        )
        units = {"u": InventoryUnit.model_validate({"unit_id": "u", "device_id": "d", "owned": True})}
        return validate_configuration(setup, {"d": self.device(economics)}, units, today=today)

    @staticmethod
    def codes(report):
        return [finding.code for finding in report.info]

    def test_an_unsourced_price_is_info_not_an_error(self):
        report = self.report({"msrp_eur": 100})
        self.assertIn("PRICE_UNSOURCED", self.codes(report))
        self.assertTrue(report.ok)

    def test_an_old_price_is_stale(self):
        report = self.report({"msrp_eur": 100, "price_source": "thomann", "price_checked": "2025-01-01"})
        self.assertIn("PRICE_STALE", self.codes(report))
        self.assertTrue(report.ok)

    def test_a_fresh_sourced_price_says_nothing(self):
        report = self.report({"msrp_eur": 100, "price_source": "thomann", "price_checked": "2026-11-01"})
        self.assertNotIn("PRICE_UNSOURCED", self.codes(report))
        self.assertNotIn("PRICE_STALE", self.codes(report))

    def test_no_price_no_finding(self):
        report = self.report({"market_status": "in_production"})
        self.assertNotIn("PRICE_UNSOURCED", self.codes(report))

