import json
from typing import Any
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from curl_cffi import requests


def _extract_product_nodes(data: Any) -> list[dict[str, Any]]:
    """Recursively find all Schema.org Product objects in a JSON-LD payload."""
    products = []
    if isinstance(data, dict):
        node_type = data.get("@type", "")
        types = node_type if isinstance(node_type, list) else [node_type]
        if any(t in ("Product", "IndividualProduct", "ProductModel") for t in types):
            products.append(data)
        if "@graph" in data and isinstance(data["@graph"], list):
            for item in data["@graph"]:
                products.extend(_extract_product_nodes(item))
    elif isinstance(data, list):
        for item in data:
            products.extend(_extract_product_nodes(item))
    return products


def _normalize_availability(raw_availability: str | None) -> str:
    """Convert Schema.org availability URLs (e.g., https://schema.org/InStock) to clean labels."""
    if not raw_availability:
        return "Unknown"
    return raw_availability.rstrip("/").split("/")[-1]


def _extract_microdata_price(soup: BeautifulSoup) -> tuple[float | None, str | None]:
    """Thomann does not emit JSON-LD; fall back to Schema.org microdata.

    The product page carries `itemprop="price" content="11.9"` (and a visible
    `11,90 €`), plus an optional availability node. Returns (price, currency).
    """
    node = soup.find(attrs={"itemprop": "price"})
    if node is None:
        return None, None
    raw = (node.get("content") or node.get_text(" ", strip=True) or "").strip()
    raw = raw.replace("€", "").replace("EUR", "").replace(" ", "")
    if not raw:
        return None, None
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    try:
        return float(raw), "EUR"
    except ValueError:
        return None, None


def _extract_microdata(soup: BeautifulSoup) -> dict[str, Any] | None:
    price, currency = _extract_microdata_price(soup)
    if price is None:
        return None
    name_node = soup.find("h1")
    name = name_node.get_text(" ", strip=True) if name_node else None
    if not name:
        meta = soup.find("meta", attrs={"property": "og:title"})
        name = meta.get("content") if meta else None
    availability_node = soup.find(attrs={"itemprop": "availability"})
    availability = None
    if availability_node is not None:
        availability = _normalize_availability(
            availability_node.get("content") or availability_node.get_text(" ", strip=True)
        )
    return {
        "name": name,
        "price": price,
        "currency": currency or "EUR",
        "availability": availability or "Unknown",
    }


def fetch_gear_price(url: str, proxy: str | None = None) -> dict[str, Any]:
    """
    Fetch and parse JSON-LD product price, currency, and availability from a
    Thomann or Bax Music product URL.

    Args:
        url: Full product URL (e.g., 'https://www.thomann.de/be/...' or 'https://www.bax-shop.be/...').
        proxy: Optional geo-targeted proxy URL (e.g., 'http://user:pass@host:port').

    Returns:
        Structured dictionary containing price, currency, availability, and identifiers,
        or an error message if blocked/unparseable.
    """
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    if not any(store in domain for store in ("thomann.", "bax-shop.")):
        return {"status": "error", "error": f"Unsupported domain: {domain}"}

    proxies = {"http": proxy, "https": proxy} if proxy else None

    try:
        response = requests.get(
            url,
            impersonate="chrome",
            proxies=proxies,
            timeout=20,
            headers={
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "nl-BE,nl;q=0.9,en;q=0.8,de;q=0.7",
            },
        )
        response.raise_for_status()
    except Exception as exc:
        return {
            "status": "error",
            "url": url,
            "error": f"HTTP fetch failed: {str(exc)}",
        }

    soup = BeautifulSoup(response.text, "html.parser")
    ld_scripts = soup.find_all("script", attrs={"type": "application/ld+json"})

    product_node = None
    for script in ld_scripts:
        raw_text = script.string or script.get_text()
        if not raw_text:
            continue
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError:
            continue

        matches = _extract_product_nodes(payload)
        if matches:
            product_node = matches[0]
            break

    if not product_node:
        microdata = _extract_microdata(soup)
        if microdata is not None:
            return {
                "status": "ok",
                "retailer": "Thomann" if "thomann." in domain else "Bax Music",
                "url": str(response.url),
                **microdata,
                "brand": None,
                "sku": None,
                "mpn": None,
                "gtin": None,
            }
        return {
            "status": "error",
            "url": url,
            "error": "No Schema.org Product JSON-LD or microdata price found (page may have triggered a JS challenge).",
        }

    # Normalize offers (can be dict, list of dicts, or AggregateOffer)
    raw_offers = product_node.get("offers", {})
    if isinstance(raw_offers, list):
        offer = raw_offers[0] if raw_offers else {}
    elif isinstance(raw_offers, dict):
        offer = raw_offers
    else:
        offer = {}

    price = offer.get("price") or offer.get("lowPrice")
    currency = offer.get("priceCurrency")
    availability = _normalize_availability(offer.get("availability"))

    # Extract brand safely (can be dict or string)
    brand_data = product_node.get("brand")
    brand = brand_data.get("name") if isinstance(brand_data, dict) else brand_data

    return {
        "status": "ok",
        "retailer": "Thomann" if "thomann." in domain else "Bax Music",
        "url": str(response.url),
        "name": product_node.get("name"),
        "brand": brand,
        "sku": product_node.get("sku"),
        "mpn": product_node.get("mpn"),
        "gtin": product_node.get("gtin13") or product_node.get("gtin") or product_node.get("gtin8"),
        "price": float(price) if price is not None else None,
        "currency": currency,
        "availability": availability,
    }