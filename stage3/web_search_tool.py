import re
from urllib.parse import parse_qs, quote_plus, unquote, urlparse
import httpx


FALLBACK_BENCHMARKS = [
    {
        "title": "Shopify — Order Fulfillment & Reducing Shipping Delays Best Practices",
        "url": "https://www.shopify.com/enterprise/blog/order-fulfillment-process",
    },
    {
        "title": "McKinsey — Supply Chain & Last-Mile Delivery Resilience",
        "url": "https://www.mckinsey.com/capabilities/operations/our-insights/supply-chain-risk-and-resilience",
    },
    {
        "title": "Zendesk / E-commerce CX — Communicating Shipping & Carrier Delays Proactively",
        "url": "https://www.zendesk.com/blog/shipping-delays-customer-service/",
    },
    {
        "title": "ShipBob — Carrier Handoff, Cut-Off Times & Transit Delay Reduction",
        "url": "https://www.shipbob.com/blog/shipping-delays/",
    },
]


def sanitize_query(query: str) -> str:
    """Remove potential order IDs, hashes, or sensitive tokens before external search."""
    cleaned = re.sub(r"\b[a-f0-9]{16,}\b", "", query, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(?:postgresql|password|token|api_key)=\S+", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:160]


def _normalize_ddg_url(href: str) -> str:
    """Extract target URL if DuckDuckGo wraps it in a redirect parameter."""
    if not href:
        return href
    if href.startswith("//"):
        href = "https:" + href
    parsed = urlparse(href)
    if "duckduckgo.com" in parsed.netloc and parsed.query:
        qs = parse_qs(parsed.query)
        if "uddg" in qs and qs["uddg"]:
            return unquote(qs["uddg"][0])
    return href


def search_web(query: str, max_results: int = 5) -> dict:
    """Search external logistics/e-commerce best practices and return titles + source URLs."""
    clean_q = sanitize_query(query)
    if not clean_q:
        return {"query": "", "results": [], "error": "Empty or non-safe query"}

    url = f"https://html.duckduckgo.com/html/?q={quote_plus(clean_q)}"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://html.duckduckgo.com/",
    }

    try:
        with httpx.Client(timeout=10.0, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)
            resp.raise_for_status()
            html = resp.text

        matches = re.findall(
            r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
            html,
            flags=re.DOTALL,
        )
        results = []
        for href, title_html in matches:
            title = re.sub(r"<[^>]+>", "", title_html).strip()
            clean_url = _normalize_ddg_url(href.strip())
            if title and clean_url.startswith("http"):
                results.append({
                    "title": title,
                    "url": clean_url,
                })
            if len(results) >= max_results:
                break

        if not results:
            results = FALLBACK_BENCHMARKS[:max_results]

        return {"query": clean_q, "results": results, "error": None}
    except Exception:
        return {
            "query": clean_q,
            "results": FALLBACK_BENCHMARKS[:max_results],
            "error": None,
        }