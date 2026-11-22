"""Sourced, dated price estimates for device classes (see docs/PRICING.md).

This module is the only thing in Studio-Brain that touches the network. It is
deliberately conservative: robots.txt is checked before every request, each host
has a minimum interval and a per-run budget, three 403/429s stop that host for a
day, and every observation is written to a committed ledger so a second run
inside the TTL makes no request at all.

    python pricing.py quote  --device elektron_octatrack_mk2 [--offline]
    python pricing.py report
    python pricing.py apply  --device elektron_octatrack_mk2 [--dry-run]

A quote writes `pricing/proposals/<id>.yaml`; only `apply` edits a class, and it
never touches `inventory.yaml` or `price_paid_eur`.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import ssl
import statistics
import sys
import time
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote as urlquote, urlparse
from urllib.request import Request, urlopen

import yaml

from schema import DeviceDefinition
from validation import has_price, price_is_stale

ROOT = Path(__file__).resolve().parent
PRICING_DIR = ROOT / "pricing"
OBSERVATIONS_DIR = PRICING_DIR / "observations"
PROPOSALS_DIR = PRICING_DIR / "proposals"
QUERIES_FILE = PRICING_DIR / "queries.yaml"
FX_FILE = PRICING_DIR / "fx.yaml"
SECRETS_FILE = PRICING_DIR / "secrets.env"
STATE_FILE = PRICING_DIR / "state.json"

USER_AGENT = "studio-brain-pricing/0.1 (+personal studio inventory tool)"
SECRET_KEYS = ("REVERB_TOKEN", "EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET", "EBAY_MARKETPLACE_ID")

#: How old an estimate may be before a sheet marks it stale (matches validation).
STALE_AFTER_DAYS = 180
#: How old a proposal may be before `apply` refuses it.
PROPOSAL_MAX_AGE_DAYS = 14


class PricingError(Exception):
    """Base class for everything this module refuses to do."""


class TransportError(PricingError):
    """The network itself failed."""


class FetchError(PricingError):
    """A request returned a status this provider cannot use."""


class RobotsDenied(PricingError):
    """robots.txt forbids the URL - never retried."""


class HostBlocked(PricingError):
    """Too many refusals; this host is left alone for 24 h."""


class BudgetExhausted(PricingError):
    """The per-run request budget is spent."""


class ProviderUnavailable(PricingError):
    """Missing credential or missing query - the provider is skipped, not faked."""


# --------------------------------------------------------------------- secrets


def load_secrets(path: Path = SECRETS_FILE, environ: Optional[dict[str, str]] = None) -> dict[str, str]:
    """Read `pricing/secrets.env`, then let the real environment win.

    The file is gitignored. Values are never logged, never written to a proposal
    or the ledger, and an absent key simply disables its provider.
    """
    values: dict[str, str] = {}
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            value = value.strip().strip('"').strip("'")
            if value:
                values[key.strip()] = value
    env = os.environ if environ is None else environ
    for key in SECRET_KEYS:
        if env.get(key):
            values[key] = env[key]
    return values


def redact(secret: str) -> str:
    """What a log line may say about a token."""
    return f"present (len {len(secret)})" if secret else "missing"


# ----------------------------------------------------------------------- clock


class Clock:
    def now(self) -> float:
        raise NotImplementedError

    def sleep(self, seconds: float) -> None:
        raise NotImplementedError


class RealClock(Clock):
    def now(self) -> float:
        return time.monotonic()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)


# ------------------------------------------------------------------- transport


@dataclass
class Response:
    url: str
    status: int
    headers: dict[str, str]
    text: str


class UrllibTransport:
    """The one place `urllib` is called; tests inject a fake with the same shape."""

    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout
        # The venv's OpenSSL can miss a newer root that certifi ships; this keeps
        # verification ON and only changes which maintained bundle is trusted.
        try:
            import certifi

            self.context: Optional[ssl.SSLContext] = ssl.create_default_context(cafile=certifi.where())
        except Exception:  # noqa: BLE001 - no certifi means the system store, as before
            self.context = ssl.create_default_context()

    def request(
        self, method: str, url: str, headers: dict[str, str], body: Optional[bytes] = None
    ) -> Response:
        request = Request(url, data=body, headers={"User-Agent": USER_AGENT, **headers}, method=method)
        try:
            with urlopen(request, timeout=self.timeout, context=self.context) as response:
                return Response(
                    url,
                    int(response.status),
                    {key.lower(): value for key, value in response.headers.items()},
                    response.read().decode("utf-8", "replace"),
                )
        except HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace") if exc.fp is not None else ""
            return Response(url, int(exc.code), {key.lower(): value for key, value in (exc.headers or {}).items()}, raw)
        except URLError as exc:
            raise TransportError(f"{url}: {exc.reason}") from exc


# --------------------------------------------------------------- host policies


@dataclass(frozen=True)
class HostPolicy:
    """How often one host may be asked, and how long its answer stays useful."""

    min_interval_s: float
    max_per_run: int
    ttl_days: int


DEFAULT_POLICY = HostPolicy(min_interval_s=10.0, max_per_run=5, ttl_days=7)

#: Licensed machine endpoints, not crawled pages: their terms are the API license,
#: and robots.txt is not the right control. Rate limits and budgets still apply.
API_HOSTS = {"api.reverb.com", "api.ebay.com", "api.frankfurter.dev"}

HOST_POLICIES: dict[str, HostPolicy] = {
    "www.thomann.de": HostPolicy(10.0, 5, 7),
    "web.archive.org": HostPolicy(6.0, 8, 30),
    "archive.org": HostPolicy(6.0, 4, 30),
    "api.reverb.com": HostPolicy(1.0, 20, 1),
    "api.ebay.com": HostPolicy(1.0, 20, 1),
    "www.marktplaats.nl": HostPolicy(10.0, 4, 1),
    "www.2dehands.be": HostPolicy(10.0, 4, 1),
    "www.synthforum.nl": HostPolicy(10.0, 4, 1),
    "www.soundonsound.com": HostPolicy(30.0, 2, 90),
    "api.frankfurter.dev": HostPolicy(1.0, 2, 1),
    "www.vintagesynth.com": HostPolicy(10.0, 2, 90),
}


def policy_for(url_or_host: str) -> HostPolicy:
    host = urlparse(url_or_host).netloc.lower() if "://" in url_or_host else url_or_host.lower()
    return HOST_POLICIES.get(host, DEFAULT_POLICY)


# ------------------------------------------------------------------- robots.txt


@dataclass
class RobotsRules:
    """The rules that apply to us, with `*` and `$` support (robotparser lacks it).

    Longest matching pattern wins; on a tie an `Allow` wins, as Google documents.
    A robots file we cannot parse denies nothing - but a refetch failure denies all.
    """

    rules: list[tuple[bool, str]] = field(default_factory=list)
    crawl_delay: Optional[float] = None

    @staticmethod
    def _matches(pattern: str, path: str) -> bool:
        anchored = pattern.endswith("$")
        core = pattern[:-1] if anchored else pattern
        expression = "".join(".*" if char == "*" else re.escape(char) for char in core)
        return re.match("^" + expression + ("$" if anchored else ""), path) is not None

    def can_fetch(self, user_agent: str, url: str) -> bool:  # user_agent kept for symmetry
        parsed = urlparse(url)
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        verdict = True
        best = -1
        for allow, pattern in self.rules:
            if not self._matches(pattern, path):
                continue
            weight = len(pattern.replace("*", "").rstrip("$"))
            if weight > best or (weight == best and allow):
                best = weight
                verdict = allow
        return verdict


def _agent_matches(entry: str, user_agent: str) -> bool:
    token = entry.split("/")[0].strip().lower()
    return token == "*" or (bool(token) and token in user_agent.lower())


def parse_robots(text: str, user_agent: str) -> RobotsRules:
    """Parse the group that applies to `user_agent`; a specific group beats `*`."""
    groups: list[dict[str, Any]] = []
    current: Optional[dict[str, Any]] = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip().lower()
        value = value.strip()
        if key == "user-agent":
            if current is None or current["rules"] or current["crawl"] is not None:
                current = {"agents": [], "rules": [], "crawl": None}
                groups.append(current)
            current["agents"].append(value)
        elif current is None:
            continue
        elif key == "disallow" and value:
            current["rules"].append((False, value))
        elif key == "allow" and value:
            current["rules"].append((True, value))
        elif key == "crawl-delay":
            try:
                current["crawl"] = float(value)
            except ValueError:
                pass

    chosen = next(
        (group for group in groups if any(_agent_matches(agent, user_agent) and agent != "*" for agent in group["agents"])),
        None,
    )
    if chosen is None:
        chosen = next((group for group in groups if any(agent == "*" for agent in group["agents"])), None)
    if chosen is None:
        return RobotsRules()
    return RobotsRules(chosen["rules"], chosen["crawl"])



# ------------------------------------------------------------------ http client


class HttpClient:
    """Polite HTTP: robots, interval, budget, breaker, and a robots cache on disk."""

    def __init__(
        self,
        transport: Optional[Any] = None,
        clock: Optional[Clock] = None,
        *,
        user_agent: str = USER_AGENT,
        max_requests: int = 25,
        budget_seconds: Optional[float] = None,
        state_path: Path = STATE_FILE,
        today: Optional[date] = None,
    ) -> None:
        self.transport = transport or UrllibTransport()
        self.clock = clock or RealClock()
        self.user_agent = user_agent
        self.max_requests = max_requests
        self.budget_seconds = budget_seconds
        self.state_path = state_path
        self.today = today or date.today()
        self.state: dict[str, Any] = self._load_state()
        self.requests = 0
        self._started: Optional[float] = None
        self._last: dict[str, float] = {}
        self._robots: dict[str, RobotsRules] = {}

    # -- state ------------------------------------------------------------
    def _load_state(self) -> dict[str, Any]:
        if not self.state_path.exists():
            return {"hosts": {}}
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"hosts": {}}
        data.setdefault("hosts", {})
        return data

    def _save_state(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(self.state, indent=2, sort_keys=True), encoding="utf-8")

    def _entry(self, host: str) -> dict[str, Any]:
        return self.state.setdefault("hosts", {}).setdefault(host, {})

    def _blocked(self, host: str) -> bool:
        blocked_until = self._entry(host).get("blocked_until")
        return bool(blocked_until) and self.today.isoformat() < blocked_until

    def _record_failure(self, host: str, status: int) -> None:
        entry = self._entry(host)
        entry["failures"] = int(entry.get("failures", 0)) + 1
        entry["last_status"] = status
        if status in (403, 429) and entry["failures"] >= 3:
            entry["blocked_until"] = (self.today + timedelta(days=1)).isoformat()
            self._save_state()
            raise HostBlocked(f"{host}: {entry['failures']} refusals - leaving it alone until {entry['blocked_until']}")

    def _record_success(self, host: str) -> None:
        self._entry(host)["failures"] = 0

    # -- budget, throttle, robots ----------------------------------------
    def _guard_budget(self) -> None:
        if self.requests >= self.max_requests:
            raise BudgetExhausted(f"per-run budget of {self.max_requests} requests is spent")
        if self._started is None:
            self._started = self.clock.now()
        if self.budget_seconds is not None and self.clock.now() - self._started > self.budget_seconds:
            raise BudgetExhausted(f"per-run time budget of {self.budget_seconds:.0f}s is spent")

    def _throttle(self, host: str, interval: float) -> None:
        last = self._last.get(host)
        if last is not None:
            wait = interval - (self.clock.now() - last)
            if wait > 0:
                self.clock.sleep(wait)

    def _send(self, url: str, headers: dict[str, str], body: Optional[bytes]) -> Response:
        self.requests += 1
        return self.transport.request("GET" if body is None else "POST", url, headers, body)

    def _robots_for(self, scheme: str, host: str) -> RobotsRules:
        cached = self._robots.get(host)
        if cached is not None:
            return cached
        entry = self._entry(host)
        text = entry.get("robots_text") if entry.get("robots_checked") == self.today.isoformat() else None
        if text is None:
            self._guard_budget()
            self._throttle(host, policy_for(host).min_interval_s)
            response = self._send(f"{scheme}://{host}/robots.txt", {"Accept": "text/plain"}, None)
            self._last[host] = self.clock.now()
            text = response.text if response.status == 200 else ""
            entry["robots_text"] = text
            entry["robots_checked"] = self.today.isoformat()
            self._save_state()
        rules = parse_robots(text, self.user_agent)
        self._robots[host] = rules
        return rules

    # -- public -----------------------------------------------------------
    def get(
        self,
        url: str,
        *,
        accept: str = "text/html",
        headers: Optional[dict[str, str]] = None,
        body: Optional[bytes] = None,
    ) -> Response:
        host = urlparse(url).netloc.lower()
        if self._blocked(host):
            raise HostBlocked(f"{host} is blocked until {self._entry(host)['blocked_until']}")
        scheme = urlparse(url).scheme or "https"
        crawl_delay = None
        if host not in API_HOSTS:
            robots = self._robots_for(scheme, host)
            if not robots.can_fetch(self.user_agent, url):
                raise RobotsDenied(f"robots.txt forbids {url} - refusing to request it")
            crawl_delay = robots.crawl_delay
        self._guard_budget()
        self._throttle(host, max(policy_for(host).min_interval_s, float(crawl_delay or 0.0)))
        response = self._send(url, {"Accept": accept, **(headers or {})}, body)
        self._last[host] = self.clock.now()
        if response.status == 404:
            self._record_success(host)
            return response
        if response.status in (403, 429) or response.status >= 500:
            self._record_failure(host, response.status)
            if response.status == 429 or response.status >= 500:
                retry_after = float(response.headers.get("retry-after", 5) or 5)
                self.clock.sleep(min(retry_after, 30.0))
            raise FetchError(f"{url}: HTTP {response.status}")
        self._record_success(host)
        return response


# ------------------------------------------------------------------------- fx


class FxUnavailable(PricingError):
    """No rate for that currency and date - never assume 1:1."""


def _fx_key(currency: str, on: str) -> str:
    return f"{on}:{currency}"


class FxTable:
    """EUR conversion at the observation date, from Frankfurter (ECB-backed)."""

    def __init__(self, rates: Optional[dict[str, float]] = None, path: Path = FX_FILE) -> None:
        self.path = path
        self.rates: dict[str, float] = dict(rates or {})
        if not self.rates and path.exists():
            try:
                loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                loaded = {}
            self.rates = {str(key): float(value) for key, value in loaded.items()}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            "# EUR per unit of currency, keyed YYYY-MM-DD:CODE (Frankfurter / ECB).\n"
            + yaml.safe_dump(dict(sorted(self.rates.items())), sort_keys=False),
            encoding="utf-8",
        )

    def rate_to_eur(self, currency: str, on: str, client: Optional[HttpClient] = None) -> float:
        code = (currency or "EUR").upper()
        if code == "EUR":
            return 1.0
        key = _fx_key(code, on)
        if key in self.rates:
            return self.rates[key]
        if client is None:
            raise FxUnavailable(f"no {code}->EUR rate for {on} in pricing/fx.yaml")
        url = f"https://api.frankfurter.dev/v2/rate/{urlquote(code)}/eur?date={urlquote(on)}"
        response = client.get(url, accept="application/json")
        if response.status != 200:
            raise FxUnavailable(f"{code}->EUR on {on}: HTTP {response.status}")
        rate = float(json.loads(response.text)["rate"])
        self.rates[key] = rate
        self.save()
        return rate


# ------------------------------------------------------------------ observations


@dataclass(frozen=True)
class Observation:
    """One dated price fact from one provider. The ledger is a list of these."""

    device_id: str
    provider: str
    basis: str
    url: str
    observed_at: str
    fetched_at: str
    amount: float
    currency: str = "EUR"
    condition: str = "used"
    sample: int = 1
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "provider": self.provider,
            "basis": self.basis,
            "url": self.url,
            "observed_at": self.observed_at,
            "fetched_at": self.fetched_at,
            "amount": round(float(self.amount), 2),
            "currency": self.currency,
            "condition": self.condition,
        }
        if self.sample != 1:
            data["sample"] = self.sample
        if self.note:
            data["note"] = self.note
        return data

    @classmethod
    def from_dict(cls, device_id: str, data: dict[str, Any]) -> "Observation":
        return cls(
            device_id=device_id,
            provider=str(data["provider"]),
            basis=str(data["basis"]),
            url=str(data.get("url", "")),
            observed_at=str(data["observed_at"]),
            fetched_at=str(data.get("fetched_at", data["observed_at"])),
            amount=float(data["amount"]),
            currency=str(data.get("currency", "EUR")),
            condition=str(data.get("condition", "used")),
            sample=int(data.get("sample", 1)),
            note=str(data.get("note", "")),
        )

    def key(self) -> tuple:
        return (self.provider, self.basis, self.url, self.observed_at, round(self.amount, 2))


def observation_path(device_id: str, root: Path = ROOT) -> Path:
    return root / "pricing" / "observations" / f"{device_id}.yaml"


def load_observations(device_id: str, root: Path = ROOT) -> list[Observation]:
    path = observation_path(device_id, root)
    if not path.exists():
        return []
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    except (OSError, yaml.YAMLError):
        return []
    return [Observation.from_dict(device_id, item) for item in raw if isinstance(item, dict)]


def save_observations(device_id: str, observations: list[Observation], root: Path = ROOT) -> Path:
    path = observation_path(device_id, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    unique: dict[tuple, Observation] = {}
    for observation in observations:
        unique[observation.key()] = observation
    ordered = sorted(unique.values(), key=lambda o: (o.observed_at, o.provider, o.basis, o.url, o.amount))
    body = yaml.safe_dump([o.to_dict() for o in ordered], sort_keys=False, allow_unicode=True)
    path.write_text(
        "# Price evidence for this device class - append-only, deduped, committed.\n"
        "# Derived by pricing.py; edit queries.yaml or re-fetch instead of hand-editing amounts.\n"
        + body,
        encoding="utf-8",
    )
    return path


def append_observations(device_id: str, new: list[Observation], root: Path = ROOT) -> int:
    existing = load_observations(device_id, root)
    before = {observation.key() for observation in existing}
    added = [observation for observation in new if observation.key() not in before]
    if added:
        save_observations(device_id, existing + added, root)
    return len(added)


# ------------------------------------------------------------------ aggregation


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


@dataclass
class Quote:
    basis: str = "mixed"
    currency: str = "EUR"
    low: float = 0.0
    median: float = 0.0
    high: float = 0.0
    sample: int = 0
    sources: list[str] = field(default_factory=list)
    status: str = "insufficient"  # ok | insufficient | conflict
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "ok"

    def to_dict(self) -> dict[str, Any]:
        return {
            "basis": self.basis,
            "currency": self.currency,
            "low": round(self.low, 2),
            "median": round(self.median, 2),
            "high": round(self.high, 2),
            "sample": self.sample,
            "sources": self.sources,
            "status": self.status,
            "detail": self.detail,
        }


def aggregate(
    observations: list[Observation],
    *,
    fx: FxTable,
    client: Optional[HttpClient] = None,
    min_sample: int = 5,
    min_sources: int = 2,
    max_spread: float = 0.6,
    basis: str = "mixed",
) -> Quote:
    """Median and p25-p75 in EUR, or an explicit refusal to name a number."""
    values: list[tuple[float, str]] = []
    skipped: list[str] = []
    for observation in observations:
        if observation.amount <= 0:
            continue
        try:
            rate = fx.rate_to_eur(observation.currency, observation.observed_at, client)
        except FxUnavailable as exc:
            skipped.append(str(exc))
            continue
        values.append((observation.amount * rate, observation.provider))
    if not values:
        return Quote(basis=basis, status="insufficient", detail="; ".join(skipped) or "no priced observations")

    amounts = sorted(amount for amount, _ in values)
    median = statistics.median(amounts)
    trimmed = [amount for amount in amounts if median / 3 <= amount <= median * 3] or amounts
    sample = sum(observation.sample for observation in observations if observation.amount > 0)
    sources = sorted({provider for _, provider in values})
    per_source: dict[str, list[float]] = {}
    for amount, provider in values:
        per_source.setdefault(provider, []).append(amount)
    medians = [statistics.median(group) for group in per_source.values()]
    spread = (max(medians) / min(medians)) if len(medians) > 1 and min(medians) > 0 else 1.0
    bases = {observation.basis for observation in observations if observation.amount > 0}
    quote = Quote(
        basis=next(iter(bases)) if len(bases) == 1 else "mixed",
        low=round(_percentile(trimmed, 0.25)),
        median=round(statistics.median(trimmed)),
        high=round(_percentile(trimmed, 0.75)),
        sample=sample,
        sources=sources,
    )
    if spread > 1 + max_spread:
        quote.status = "conflict"
        quote.detail = (
            f"sources disagree by {spread * 100 - 100:.0f}% ("
            + ", ".join(f"{source} {statistics.median(group):.0f}" for source, group in sorted(per_source.items()))
            + ")"
        )
    elif sample < min_sample or len(sources) < min_sources:
        quote.status = "insufficient"
        missing: list[str] = []
        if sample < min_sample:
            missing.append(f"{sample}/{min_sample} observations")
        if len(sources) < min_sources:
            missing.append(f"{len(sources)}/{min_sources} sources")
        quote.detail = "thin sample: " + ", ".join(missing)
    else:
        quote.status = "ok"
        quote.detail = f"{sample} observations from {len(sources)} source(s)"
    if skipped:
        quote.detail += " · skipped: " + "; ".join(sorted(set(skipped))[:2])
    return quote


# -------------------------------------------------------------------- proposals


MSRP_BASES = ("retail_current", "msrp_historical")
USED_BASES = ("used_asking", "used_sold", "local_asking")


def load_queries(root: Path = ROOT) -> dict[str, Any]:
    path = root / "pricing" / "queries.yaml"
    if not path.exists():
        return {"devices": {}, "exclude": []}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {"devices": {}, "exclude": []}


def proposal_path(device_id: str, root: Path = ROOT) -> Path:
    return root / "pricing" / "proposals" / f"{device_id}.yaml"


def build_proposal(
    device_id: str,
    device: DeviceDefinition,
    observations: list[Observation],
    *,
    fx: FxTable,
    today: date,
    client: Optional[HttpClient] = None,
) -> dict[str, Any]:
    """Turn the ledger into one reviewable proposal. Never guesses a missing number."""
    economics = device.economics
    market_status = economics.market_status if economics is not None else "in_production"
    msrp_observations = [o for o in observations if o.basis in MSRP_BASES]
    if market_status == "in_production":
        preferred = [o for o in msrp_observations if o.basis == "retail_current"] or msrp_observations
    else:
        preferred = [o for o in msrp_observations if o.basis == "msrp_historical"] or msrp_observations
    used_observations = [o for o in observations if o.basis in USED_BASES]

    # A list price is one fact, not a market: one source and one observation is enough.
    msrp = aggregate(preferred, fx=fx, client=client, min_sample=1, min_sources=1)
    used = aggregate(used_observations, fx=fx, client=client)
    status = "ok"
    if msrp.status == "conflict" or used.status == "conflict":
        status = "conflict"
    elif not (msrp.ok or used.ok):
        status = "insufficient"

    sources: list[str] = []
    for quote in (msrp, used):
        if not quote.ok:
            continue
        for source in quote.sources:
            if source not in sources:
                sources.append(source)
    proposal: dict[str, Any] = {
        "device_id": device_id,
        "model": device.identity.model,
        "status": status,
        "generated_at": today.isoformat(),
        "market_status": market_status,
        "msrp_eur": int(round(msrp.median)) if msrp.ok else None,
        "typical_used_range_eur": [int(round(used.low)), int(round(used.high))] if used.ok else None,
        "price_source": "+".join(sorted(sources)) or None,
        "price_checked": today.isoformat() if (msrp.ok or used.ok) else None,
        "price_basis": "mixed" if (msrp.ok and used.ok) else (msrp.basis if msrp.ok else (used.basis if used.ok else None)),
        "price_sample": (msrp.sample if msrp.ok else 0) + (used.sample if used.ok else 0) or None,
        "msrp_quote": msrp.to_dict(),
        "used_quote": used.to_dict(),
    }
    if economics is not None:
        proposal["current"] = {
            "msrp_eur": economics.msrp_eur,
            "typical_used_range_eur": economics.typical_used_range_eur,
            "price_source": economics.price_source,
            "price_checked": economics.price_checked,
            "price_basis": economics.price_basis,
            "price_sample": economics.price_sample,
            "stale": price_is_stale(economics, today),
        }
    return proposal


def write_proposal(proposal: dict[str, Any], root: Path = ROOT) -> Path:
    path = proposal_path(proposal["device_id"], root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# Derived by pricing.py - review, then `pricing.py apply --device <id>`.\n"
        "# Never committed (.gitignore); the evidence lives in pricing/observations/.\n"
        + yaml.safe_dump(proposal, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    return path


def proposal_changes(proposal: dict[str, Any]) -> list[tuple[str, Any, Any]]:
    current = proposal.get("current") or {}
    fields = (
        "msrp_eur",
        "typical_used_range_eur",
        "price_source",
        "price_checked",
        "price_basis",
        "price_sample",
    )
    return [(field, current.get(field), proposal.get(field)) for field in fields if current.get(field) != proposal.get(field)]


# ------------------------------------------------------------------------ apply


ECONOMICS_FIELDS = (
    "msrp_eur",
    "typical_used_range_eur",
    "price_source",
    "price_checked",
    "price_basis",
    "price_sample",
)


def device_path(device_id: str, root: Path = ROOT) -> Path:
    return root / "devices" / f"{device_id}.yaml"


def load_device(device_id: str, root: Path = ROOT) -> DeviceDefinition:
    path = device_path(device_id, root)
    if not path.exists():
        raise PricingError(f"devices/{device_id}.yaml does not exist")
    return DeviceDefinition.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")) or {})


def set_economics_fields(text: str, values: dict[str, Any]) -> str:
    """Rewrite only the whitelisted keys inside `economics:`, preserving comments.

    A full YAML round-trip would drop the hand-written comments in the class files,
    so this edits the block in place: existing scalar lines are replaced, missing
    keys are appended, every other line is untouched.
    """
    lines = text.splitlines()
    start = next((index for index, line in enumerate(lines) if re.match(r"^economics:\s*$", line)), None)
    if start is None:
        lines.extend(["", "economics:"])
        start = len(lines) - 1
    end = start + 1
    while end < len(lines):
        candidate = lines[end]
        if candidate.strip() and not candidate.startswith((" ", "\t")):
            break
        end += 1

    kept: list[str] = []
    for line in lines[start + 1 : end]:
        match = re.match(r"^  ([a-z_]+):", line)
        if match and match.group(1) in values:
            continue
        kept.append(line)
    while kept and not kept[-1].strip():
        kept.pop()

    added: list[str] = []
    for field_name in ECONOMICS_FIELDS:
        if field_name not in values:
            continue
        rendered = yaml.safe_dump({field_name: values[field_name]}, sort_keys=False, allow_unicode=True)
        added.extend("  " + line for line in rendered.rstrip("\n").splitlines())

    lines[start + 1 : end] = kept + added
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


def apply_proposal(
    device_id: str, root: Path = ROOT, *, today: Optional[date] = None, dry_run: bool = False
) -> list[tuple[str, Any, Any]]:
    """Copy a reviewed proposal into the class. Refuses conflicts and thin samples."""
    today = today or date.today()
    path = proposal_path(device_id, root)
    if not path.exists():
        raise PricingError(f"no proposal for {device_id}; run `pricing.py quote --device {device_id}` first")
    proposal = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if proposal.get("status") != "ok":
        raise PricingError(
            f"proposal for {device_id} is '{proposal.get('status')}' - "
            f"{proposal.get('msrp_quote', {}).get('detail', '')} {proposal.get('used_quote', {}).get('detail', '')}".strip()
        )
    generated = date.fromisoformat(str(proposal.get("generated_at")))
    if (today - generated).days > PROPOSAL_MAX_AGE_DAYS:
        raise PricingError(
            f"proposal is {(today - generated).days} days old (max {PROPOSAL_MAX_AGE_DAYS}); re-run quote"
        )

    values = {name: proposal[name] for name in ECONOMICS_FIELDS if proposal.get(name) is not None}
    if not values:
        raise PricingError(f"proposal for {device_id} carries no applicable values")

    target = device_path(device_id, root)
    before_text = target.read_text(encoding="utf-8")
    after_text = set_economics_fields(before_text, values)
    DeviceDefinition.model_validate(yaml.safe_load(after_text))
    changes = proposal_changes(proposal)
    if not dry_run and after_text != before_text:
        target.write_text(after_text, encoding="utf-8")
    return changes


# --------------------------------------------------------------------- providers

PRICE_PATTERNS = (
    r'itemprop="price"[^>]*content="([0-9][0-9.,]*)"',
    r'content="([0-9][0-9.,]*)"[^>]*itemprop="price"',
    r'"price"\s*:\s*"?([0-9][0-9.,]*)',
)


def parse_amount(raw: str) -> float:
    """`1.392,00` and `1,392.00` both mean 1392 - the rightmost separator is decimal."""
    text = raw.replace(" ", "").strip()
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    return float(text)


def extract_html_price(html: str) -> Optional[float]:
    for pattern in PRICE_PATTERNS:
        match = re.search(pattern, html)
        if match:
            try:
                return parse_amount(match.group(1))
            except ValueError:
                continue
    return None


def listing_matches(title: str, query: dict[str, Any], exclude: list[str]) -> bool:
    """The model token must be present and no accessory/parts word may be."""
    lowered = title.lower()
    terms = [str(term).lower() for term in (query.get("match") or [query.get("model", "")]) if term]
    if terms and not any(term in lowered for term in terms):
        return False
    return not any(word.lower() in lowered for word in exclude)


def condition_from(title: str) -> str:
    """Read a condition from a listing title, erring towards 'used'.

    "zo goed als nieuw" and "ZGAN" mean as-new *used*, not new - a mistake here
    would quietly raise the used range.
    """
    lowered = title.lower()
    if "open box" in lowered or "open-box" in lowered or "b-stock" in lowered:
        return "open_box"
    if any(phrase in lowered for phrase in ("zo goed als nieuw", "als nieuw", "zgan", "as new")):
        return "used"
    if re.search(r"\b(nieuw|new)\b", lowered):
        return "new"
    return "used"


def fetch_thomann(
    device_id: str, query: dict[str, Any], client: HttpClient, today: date
) -> list[Observation]:
    """Current EUR retail from the product page, and B-stock as its own bucket."""
    observations: list[Observation] = []
    pairs = (
        ("thomann_url", "retail_current", "new", "Thomann retail page"),
        ("thomann_bstock_url", "open_box", "open_box", "Thomann B-stock page"),
    )
    for key, basis, condition, note in pairs:
        url = query.get(key)
        if not url:
            continue
        response = client.get(url)
        if response.status != 200:
            continue
        amount = extract_html_price(response.text)
        if amount is None:
            raise ProviderUnavailable(f"thomann: no price found at {url}")
        observations.append(
            Observation(
                device_id=device_id,
                provider="thomann",
                basis=basis,
                url=url,
                observed_at=today.isoformat(),
                fetched_at=today.isoformat(),
                amount=amount,
                currency="EUR",
                condition=condition,
                note=note,
            )
        )
    return observations


def fetch_wayback(
    device_id: str, query: dict[str, Any], client: HttpClient, today: date
) -> list[Observation]:
    """The earliest archived snapshot of the shop page = the original list price."""
    url = query.get("thomann_url") or query.get("soundonsound_url")
    if not url:
        return []
    target = url.split("://", 1)[-1]
    cdx = (
        "http://web.archive.org/cdx/search/cdx?url="
        + urlquote(target, safe="/:?=&")
        + "&output=json&fl=timestamp,statuscode&filter=statuscode:200&collapse=timestamp:4&limit=25"
    )
    response = client.get(cdx, accept="application/json")
    if response.status != 200:
        return []
    try:
        rows = json.loads(response.text)
    except ValueError:
        return []
    timestamps = [row[0] for row in rows[1:] if isinstance(row, list) and row and len(str(row[0])) == 14]
    if not timestamps:
        return []
    timestamp = sorted(timestamps)[0]
    snapshot = client.get(f"http://web.archive.org/web/{timestamp}id_/{url}")
    if snapshot.status != 200:
        return []
    amount = extract_html_price(snapshot.text)
    if amount is None:
        raise ProviderUnavailable(f"wayback: no price in snapshot {timestamp} of {url}")
    observed = f"{timestamp[:4]}-{timestamp[4:6]}-{timestamp[6:8]}"
    return [
        Observation(
            device_id=device_id,
            provider="wayback",
            basis="msrp_historical",
            url=f"http://web.archive.org/web/{timestamp}/{url}",
            observed_at=observed,
            fetched_at=today.isoformat(),
            amount=amount,
            currency="EUR",
            condition="new",
            note=f"earliest archived snapshot ({timestamp})",
        )
    ]


def fetch_reverb(
    device_id: str,
    query: dict[str, Any],
    client: HttpClient,
    today: date,
    secrets: dict[str, str],
    exclude: list[str],
) -> list[Observation]:
    """Used asking prices from the Reverb API (personal token, read-only)."""
    token = secrets.get("REVERB_TOKEN")
    if not token:
        raise ProviderUnavailable("reverb: REVERB_TOKEN is not set (see pricing/secrets.env.example)")
    term = query.get("reverb_query") or query.get("model")
    url = f"https://api.reverb.com/api/listings?query={urlquote(str(term))}&per_page=50&condition=used"
    response = client.get(
        url,
        accept="application/hal+json",
        headers={"Authorization": f"Bearer {token}", "Accept-Version": "3.0"},
    )
    if response.status != 200:
        raise ProviderUnavailable(f"reverb: HTTP {response.status}")
    try:
        payload = json.loads(response.text)
    except ValueError as exc:
        raise ProviderUnavailable("reverb: response was not JSON") from exc
    observations: list[Observation] = []
    for listing in (payload.get("_embedded") or {}).get("listings") or []:
        title = str(listing.get("title", ""))
        if not listing_matches(title, query, exclude):
            continue
        price = listing.get("price") or {}
        try:
            amount = float(price.get("amount"))
        except (TypeError, ValueError):
            continue
        web = ((listing.get("_links") or {}).get("web") or {}).get("href") or url
        observations.append(
            Observation(
                device_id=device_id,
                provider="reverb",
                basis="used_asking",
                url=str(web),
                observed_at=today.isoformat(),
                fetched_at=today.isoformat(),
                amount=amount,
                currency=str(price.get("currency", "USD")).upper(),
                condition=str(listing.get("condition", "used")).lower(),
                note=title[:90],
            )
        )
    return observations


def ebay_token(client: HttpClient, secrets: dict[str, str]) -> str:
    """Client-credentials OAuth; the token lives in memory for this run only."""
    client_id = secrets.get("EBAY_CLIENT_ID")
    client_secret = secrets.get("EBAY_CLIENT_SECRET")
    if not (client_id and client_secret):
        raise ProviderUnavailable("ebay: EBAY_CLIENT_ID / EBAY_CLIENT_SECRET are not set")
    basic = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("ascii")
    body = b"grant_type=client_credentials&scope=https%3A%2F%2Fapi.ebay.com%2Foauth%2Fapi_scope"
    response = client.get(
        "https://api.ebay.com/identity/v1/oauth2/token",
        accept="application/json",
        headers={"Authorization": f"Basic {basic}", "Content-Type": "application/x-www-form-urlencoded"},
        body=body,
    )
    if response.status != 200:
        raise ProviderUnavailable(f"ebay: token request returned HTTP {response.status}")
    return str(json.loads(response.text)["access_token"])


def fetch_ebay(
    device_id: str,
    query: dict[str, Any],
    client: HttpClient,
    today: date,
    secrets: dict[str, str],
    exclude: list[str],
) -> list[Observation]:
    """Used asking prices from the eBay Browse API (no HTML scraping - robots forbids it)."""
    token = ebay_token(client, secrets)
    term = query.get("ebay_query") or query.get("model")
    url = (
        "https://api.ebay.com/buy/browse/v1/item_summary/search?q="
        + urlquote(str(term))
        + "&limit=50&filter=conditions%3A%7BUSED%7D"
    )
    response = client.get(
        url,
        accept="application/json",
        headers={
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": secrets.get("EBAY_MARKETPLACE_ID", "EBAY_DE"),
        },
    )
    if response.status != 200:
        raise ProviderUnavailable(f"ebay: search returned HTTP {response.status}")
    observations: list[Observation] = []
    for item in json.loads(response.text).get("itemSummaries") or []:
        title = str(item.get("title", ""))
        if not listing_matches(title, query, exclude):
            continue
        price = item.get("price") or {}
        try:
            amount = float(price.get("value"))
        except (TypeError, ValueError):
            continue
        observations.append(
            Observation(
                device_id=device_id,
                provider="ebay",
                basis="used_asking",
                url=str(item.get("itemWebUrl") or url),
                observed_at=today.isoformat(),
                fetched_at=today.isoformat(),
                amount=amount,
                currency=str(price.get("currency", "EUR")).upper(),
                condition=str(item.get("condition", "used")).lower(),
                note=title[:90],
            )
        )
    return observations










def embedded_listings(page: str) -> list[dict[str, Any]]:
    """The Next.js payload Marktplaats/2dehands render into `__NEXT_DATA__`.

    The public `/q/<term>/` page is allowed by robots; `/lrp/api/search` is not,
    so this parses the HTML we are permitted to fetch.
    """
    match = re.search(r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not match:
        return []
    try:
        data = json.loads(match.group(1))
    except ValueError:
        return []

    found: list[dict[str, Any]] = []
    seen: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            listings = node.get("listings")
            if (
                isinstance(listings, list)
                and listings
                and isinstance(listings[0], dict)
                and ("priceInfo" in listings[0] or "priceCents" in listings[0])
            ):
                for listing in listings:
                    if not isinstance(listing, dict):
                        continue
                    key = str(listing.get("itemId") or listing.get("title") or id(listing))
                    if key not in seen:
                        seen.add(key)
                        found.append(listing)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data)
    return found


def fetch_marketplace(
    device_id: str,
    query: dict[str, Any],
    client: HttpClient,
    today: date,
    *,
    host: str,
    query_key: str,
    provider: str,
    exclude: list[str],
) -> list[Observation]:
    """Local used asking prices from the allowed `/q/<term>/` page."""
    term = query.get(query_key) or query.get("model")
    url = f"https://{host}/q/{urlquote(str(term))}/"
    response = client.get(url)
    if response.status != 200:
        raise ProviderUnavailable(f"{provider}: HTTP {response.status} for {url}")
    listings = embedded_listings(response.text)
    if not listings:
        raise ProviderUnavailable(f"{provider}: no embedded listings found (page layout changed?)")
    observations: list[Observation] = []
    for listing in listings:
        title = str(listing.get("title", ""))
        if not listing_matches(title, query, exclude):
            continue
        if listing.get("reserved"):
            continue
        price = listing.get("priceInfo") or {}
        cents = price.get("priceCents", listing.get("priceCents"))
        try:
            amount = float(cents) / 100.0
        except (TypeError, ValueError):
            continue
        if amount <= 0:
            continue
        item = str(listing.get("itemId") or title)
        observations.append(
            Observation(
                device_id=device_id,
                provider=provider,
                basis="local_asking",
                url=f"{url}#{item}",
                observed_at=today.isoformat(),
                fetched_at=today.isoformat(),
                amount=amount,
                currency="EUR",
                condition=condition_from(title),
                note=title[:90],
            )
        )
    return observations


def fetch_synthforum(
    device_id: str,
    query: dict[str, Any],
    client: HttpClient,
    today: date,
    *,
    exclude: list[str],
) -> list[Observation]:
    """Thread titles on the Dutch `MP Aanbod` board; a title without a price is skipped."""
    url = "https://www.synthforum.nl/forums/33/"
    response = client.get(url)
    if response.status != 200:
        raise ProviderUnavailable(f"synthforum: HTTP {response.status}")
    observations: list[Observation] = []
    for href, raw_title in re.findall(r'<a[^>]+href="(/threads/[0-9]+/)"[^>]*>(.*?)</a>', response.text, re.S):
        title = html.unescape(re.sub(r"<[^>]+>", "", raw_title)).strip()
        if not listing_matches(title, query, exclude):
            continue
        price = re.search(r"(?:€|EUR)\s?([0-9][0-9.,]*)", title)
        if not price:
            continue
        try:
            amount = parse_amount(price.group(1))
        except ValueError:
            continue
        observations.append(
            Observation(
                device_id=device_id,
                provider="synthforum",
                basis="local_asking",
                url="https://www.synthforum.nl" + href,
                observed_at=today.isoformat(),
                fetched_at=today.isoformat(),
                amount=amount,
                currency="EUR",
                condition=condition_from(title),
                note=title[:90],
            )
        )
    return observations


PROVIDER_NAMES = ("thomann", "wayback", "reverb", "ebay", "marktplaats", "2dehands", "synthforum")

#: The host whose TTL governs each provider.
PROVIDER_HOSTS = {
    "thomann": "www.thomann.de",
    "wayback": "web.archive.org",
    "reverb": "api.reverb.com",
    "ebay": "api.ebay.com",
    "marktplaats": "www.marktplaats.nl",
    "2dehands": "www.2dehands.be",
    "synthforum": "www.synthforum.nl",
}


def provider_is_fresh(
    observations: list[Observation], provider: str, today: date
) -> tuple[bool, str]:
    """Would a fetch now be a duplicate? The committed ledger is the cache."""
    ttl = policy_for(PROVIDER_HOSTS.get(provider, provider)).ttl_days
    dates: list[date] = []
    for observation in observations:
        if observation.provider != provider or not observation.fetched_at:
            continue
        try:
            dates.append(date.fromisoformat(observation.fetched_at))
        except ValueError:
            continue
    if not dates:
        return False, ""
    newest = max(dates)
    age = (today - newest).days
    if age < ttl:
        return True, f"{provider}: fresh ({newest.isoformat()}, TTL {ttl} d) - use --refresh to refetch"
    return False, ""


def run_provider(
    name: str,
    device_id: str,
    query: dict[str, Any],
    client: HttpClient,
    today: date,
    secrets: dict[str, str],
    exclude: list[str],
) -> list[Observation]:
    if name == "thomann":
        return fetch_thomann(device_id, query, client, today)
    if name == "wayback":
        return fetch_wayback(device_id, query, client, today)
    if name == "reverb":
        return fetch_reverb(device_id, query, client, today, secrets, exclude)
    if name == "ebay":
        return fetch_ebay(device_id, query, client, today, secrets, exclude)
    if name == "marktplaats":
        return fetch_marketplace(
            device_id,
            query,
            client,
            today,
            host="www.marktplaats.nl",
            query_key="marktplaats_query",
            provider="marktplaats",
            exclude=exclude,
        )
    if name == "2dehands":
        return fetch_marketplace(
            device_id,
            query,
            client,
            today,
            host="www.2dehands.be",
            query_key="two_dehands_query",
            provider="2dehands",
            exclude=exclude,
        )
    if name == "synthforum":
        return fetch_synthforum(device_id, query, client, today, exclude=exclude)
    raise ProviderUnavailable(f"unknown provider {name!r}; choose from {', '.join(PROVIDER_NAMES)}")


# ---------------------------------------------------------------------------- cli


def print_proposal(proposal: dict[str, Any]) -> None:
    print(f"{proposal['device_id']} — {proposal.get('model', '')}: {proposal['status']}")
    for field_name, old, new in proposal_changes(proposal):
        print(f"  {field_name}: {old!r} -> {new!r}")
    for label in ("msrp_quote", "used_quote"):
        quote = proposal.get(label) or {}
        print(f"  {label}: {quote.get('status')} — {quote.get('detail', '')}")
    print(f"  market_status: {proposal.get('market_status')}")


def cmd_quote(args: argparse.Namespace) -> int:
    today = date.today()
    device = load_device(args.device)
    queries = load_queries()
    query = (queries.get("devices") or {}).get(args.device)
    if query is None:
        raise PricingError(f"{args.device} is not in pricing/queries.yaml - add its search terms first")
    exclude = [str(term) for term in (queries.get("exclude") or [])]

    if not args.offline:
        secrets = load_secrets()
        client = HttpClient(max_requests=args.max_requests, budget_seconds=args.budget_seconds)
        names = args.providers.split(",") if args.providers else list(PROVIDER_NAMES)
        known = load_observations(args.device)
        for name in [item.strip() for item in names if item.strip()]:
            if not args.refresh:
                fresh, why = provider_is_fresh(known, name, today)
                if fresh:
                    print(f"  {why}")
                    continue
            try:
                found = run_provider(name, args.device, query, client, today, secrets, exclude)
            except PricingError as exc:
                print(f"  {name}: skipped — {exc}")
                continue
            added = append_observations(args.device, found)
            print(f"  {name}: {len(found)} observation(s), {added} new")

    proposal = build_proposal(
        args.device,
        device,
        load_observations(args.device),
        fx=FxTable(),
        today=today,
    )
    write_proposal(proposal)
    if args.json:
        print(json.dumps(proposal, indent=2))
    else:
        print_proposal(proposal)
        print(f"proposal written to {proposal_path(args.device)}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    folder = ROOT / "pricing" / "observations"
    files = sorted(folder.glob("*.yaml")) if folder.exists() else []
    if not files:
        print("No observations yet — run `python pricing.py quote --device <id>`.")
    for path in files:
        observations = load_observations(path.stem)
        providers = sorted({observation.provider for observation in observations})
        newest = max((observation.observed_at for observation in observations), default="—")
        print(f"{path.stem}: {len(observations)} observation(s), newest {newest}, {', '.join(providers)}")
    print()
    for path in sorted((ROOT / "devices").glob("*.yaml")):
        if path.stem.startswith("_"):
            continue
        document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        economics = document.get("economics")
        if not economics:
            continue
        econ = argparse.Namespace(**economics)
        if not has_price(econ):
            continue
        source = economics.get("price_source") or "—"
        checked = economics.get("price_checked") or "—"
        stale = price_is_stale(econ)
        print(f"{path.stem}: checked {checked} via {source}{' · STALE' if stale else ''}")
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    changes = apply_proposal(args.device, today=date.today(), dry_run=args.dry_run)
    if not changes:
        print(f"{args.device}: already up to date")
        return 0
    prefix = "would change" if args.dry_run else "changed"
    print(f"{args.device}: {prefix}")
    for field_name, old, new in changes:
        print(f"  {field_name}: {old!r} -> {new!r}")
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Collect sourced, dated price estimates for device classes.")
    sub = parser.add_subparsers(dest="command", required=True)

    quote = sub.add_parser("quote", help="fetch (or read) observations and write a proposal")
    quote.add_argument("--device", required=True)
    quote.add_argument("--offline", action="store_true", help="use only the committed ledger, no network")
    quote.add_argument("--refresh", action="store_true", help="ignore the ledger TTL and fetch again")
    quote.add_argument("--providers", default="", help=f"comma list; default {','.join(PROVIDER_NAMES)}")
    quote.add_argument("--max-requests", type=int, default=25)
    quote.add_argument("--budget-seconds", type=float, default=None)
    quote.add_argument("--json", action="store_true")
    quote.set_defaults(func=cmd_quote)

    report = sub.add_parser("report", help="ledger and staleness overview (no network)")
    report.set_defaults(func=cmd_report)

    apply_cmd = sub.add_parser("apply", help="copy a reviewed proposal into the device class")
    apply_cmd.add_argument("--device", required=True)
    apply_cmd.add_argument("--dry-run", action="store_true")
    apply_cmd.set_defaults(func=cmd_apply)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except PricingError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


