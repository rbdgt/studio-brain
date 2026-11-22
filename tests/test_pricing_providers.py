"""Providers parse real-shaped payloads without touching the network."""

from __future__ import annotations

import json
import unittest
from datetime import date

from pricing import (
    ProviderUnavailable,
    Response,
    fetch_ebay,
    fetch_marketplace,
    fetch_reverb,
    fetch_synthforum,
    fetch_thomann,
    fetch_wayback,
    run_provider,
)

TODAY = date(2026, 11, 21)
QUERY = {
    "model": "Elektron Octatrack MKII",
    "match": ["octatrack"],
    "thomann_url": "https://www.thomann.de/de/elektron_octatrack_mkii_black.htm",
    "thomann_bstock_url": "https://www.thomann.de/de/elektron_octatrack_mkii_black_b_stock.htm",
    "reverb_query": "Elektron Octatrack MKII",
    "ebay_query": "Elektron Octatrack MKII",
    "marktplaats_query": "elektron octatrack mkii",
    "two_dehands_query": "elektron octatrack mkii",
    "synthforum_query": "octatrack",
}
EXCLUDE = ["standaard", "deksaver", "kabel", "gezocht"]


class StubClient:
    def __init__(self, responses: dict[str, Response]) -> None:
        self.responses = responses
        self.seen: list[str] = []

    def get(self, url: str, **kwargs) -> Response:
        self.seen.append(url)
        if url not in self.responses:
            raise AssertionError(f"unexpected request: {url}")
        return self.responses[url]


def page(url: str, html: str, status: int = 200) -> Response:
    return Response(url, status, {}, html)


class ThomannTests(unittest.TestCase):
    def test_retail_and_bstock_are_separate_observations(self):
        client = StubClient(
            {
                QUERY["thomann_url"]: page(QUERY["thomann_url"], '<span itemprop="price" content="1392">x</span>'),
                QUERY["thomann_bstock_url"]: page(
                    QUERY["thomann_bstock_url"], '<span itemprop="price" content="1.190,00">x</span>'
                ),
            }
        )
        observations = fetch_thomann("d", QUERY, client, TODAY)
        self.assertEqual([o.basis for o in observations], ["retail_current", "open_box"])
        self.assertEqual([o.amount for o in observations], [1392.0, 1190.0])
        self.assertTrue(all(o.provider == "thomann" and o.currency == "EUR" for o in observations))

    def test_a_page_without_a_price_is_a_named_failure(self):
        client = StubClient({QUERY["thomann_url"]: page(QUERY["thomann_url"], "<html>sold out</html>")})
        with self.assertRaises(ProviderUnavailable):
            fetch_thomann("d", QUERY, client, TODAY)


class WaybackTests(unittest.TestCase):
    def test_the_earliest_snapshot_becomes_the_historical_list_price(self):
        cdx_url = (
            "http://web.archive.org/cdx/search/cdx?url=www.thomann.de/de/elektron_octatrack_mkii_black.htm"
            "&output=json&fl=timestamp,statuscode&filter=statuscode:200&collapse=timestamp:4&limit=25"
        )
        cdx = json.dumps([["timestamp", "statuscode"], ["20220525202039", "200"], ["20211021004622", "200"]])
        snapshot_url = (
            "http://web.archive.org/web/20211021004622id_/https://www.thomann.de/de/elektron_octatrack_mkii_black.htm"
        )
        client = StubClient(
            {
                cdx_url: page(cdx_url, cdx),
                snapshot_url: page(snapshot_url, 'content="1.299,00" itemprop="price"'),
            }
        )
        observations = fetch_wayback("d", QUERY, client, TODAY)
        self.assertEqual(len(observations), 1)
        self.assertEqual(observations[0].basis, "msrp_historical")
        self.assertEqual(observations[0].observed_at, "2021-10-21")
        self.assertEqual(observations[0].amount, 1299.0)


class ApiProviderTests(unittest.TestCase):
    def test_reverb_keeps_the_listing_currency_and_drops_accessories(self):
        url = "https://api.reverb.com/api/listings?query=Elektron%20Octatrack%20MKII&per_page=50&condition=used"
        payload = {
            "_embedded": {
                "listings": [
                    {
                        "title": "Elektron Octatrack MKII",
                        "price": {"amount": "1200.00", "currency": "USD"},
                        "condition": "Excellent",
                        "_links": {"web": {"href": "https://reverb.com/item/1"}},
                    },
                    {
                        "title": "Standaard voor Elektron Octatrack",
                        "price": {"amount": "50.00", "currency": "EUR"},
                    },
                ]
            }
        }
        client = StubClient({url: page(url, json.dumps(payload))})
        observations = fetch_reverb("d", QUERY, client, TODAY, {"REVERB_TOKEN": "t"}, EXCLUDE)
        self.assertEqual(len(observations), 1)
        self.assertEqual(observations[0].currency, "USD")
        self.assertEqual(observations[0].url, "https://reverb.com/item/1")

    def test_reverb_without_a_token_is_skipped_not_faked(self):
        with self.assertRaises(ProviderUnavailable):
            fetch_reverb("d", QUERY, StubClient({}), TODAY, {}, EXCLUDE)


    def test_ebay_uses_oauth_and_browse_without_scraping(self):
        token_url = "https://api.ebay.com/identity/v1/oauth2/token"
        search_url = (
            "https://api.ebay.com/buy/browse/v1/item_summary/search?q=Elektron%20Octatrack%20MKII"
            "&limit=50&filter=conditions%3A%7BUSED%7D"
        )
        client = StubClient(
            {
                token_url: page(token_url, json.dumps({"access_token": "abc"})),
                search_url: page(
                    search_url,
                    json.dumps(
                        {
                            "itemSummaries": [
                                {
                                    "title": "Elektron Octatrack MK2",
                                    "price": {"value": "980.00", "currency": "EUR"},
                                    "itemWebUrl": "https://ebay.de/itm/1",
                                    "condition": "Used",
                                }
                            ]
                        }
                    ),
                ),
            }
        )
        observations = fetch_ebay(
            "d", QUERY, client, TODAY, {"EBAY_CLIENT_ID": "i", "EBAY_CLIENT_SECRET": "s"}, EXCLUDE
        )
        self.assertEqual(len(observations), 1)
        self.assertEqual(observations[0].amount, 980.0)
        self.assertEqual(observations[0].currency, "EUR")


class LocalProviderTests(unittest.TestCase):
    def test_marktplaats_parses_the_embedded_page_payload(self):
        url = "https://www.marktplaats.nl/q/elektron%20octatrack%20mkii/"
        payload = {
            "props": {
                "pageProps": {
                    "listings": [
                        {"itemId": "m1", "title": "Elektron Octatrack MKII", "priceInfo": {"priceCents": 85000}},
                        {"itemId": "m2", "title": "Deksaver Octatrack", "priceInfo": {"priceCents": 4000}},
                    ]
                }
            }
        }
        html = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(payload)}</script>'
        client = StubClient({url: page(url, html)})
        observations = fetch_marketplace(
            "d",
            QUERY,
            client,
            TODAY,
            host="www.marktplaats.nl",
            query_key="marktplaats_query",
            provider="marktplaats",
            exclude=EXCLUDE,
        )
        self.assertEqual(len(observations), 1)
        self.assertEqual(observations[0].amount, 850.0)
        self.assertEqual(observations[0].basis, "local_asking")

    def test_synthforum_reads_a_price_from_the_thread_title(self):
        url = "https://www.synthforum.nl/forums/33/"
        html = (
            '<a href="/threads/1/">Elektron Octatrack MKII — € 875</a>'
            '<a href="/threads/2/">GEZOCHT: Octatrack</a>'
        )
        observations = fetch_synthforum("d", QUERY, StubClient({url: page(url, html)}), TODAY, exclude=EXCLUDE)
        self.assertEqual(len(observations), 1)
        self.assertEqual(observations[0].amount, 875.0)
        self.assertTrue(observations[0].url.endswith("/threads/1/"))

    def test_an_unknown_provider_is_named(self):
        with self.assertRaises(ProviderUnavailable):
            run_provider("myspace", "d", QUERY, StubClient({}), TODAY, {}, EXCLUDE)


if __name__ == "__main__":
    unittest.main()

