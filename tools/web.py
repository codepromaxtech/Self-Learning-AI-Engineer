"""
Web search and content fetching tools for the Researcher Agent.
Wikipedia API (primary, always works) + curated doc URLs + DDG fallback.
"""
import re
import urllib.parse
import httpx
from bs4 import BeautifulSoup
from markdownify import markdownify
from core.events import bus


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*;q=0.9",
    "Accept-Language": "en-US,en;q=0.9",
}

BLOCKED_DOMAINS = {
    "facebook.com", "twitter.com", "x.com", "instagram.com",
    "tiktok.com", "youtube.com",
}

PRIORITY_DOMAINS = [
    "en.wikipedia.org", "docs.python.org", "kubernetes.io", "docs.docker.com",
    "developer.mozilla.org", "arxiv.org", "github.com",
    "nginx.org", "postgresql.org", "redis.io", "git-scm.com", "man7.org",
]


async def wikipedia_search(query: str, max_results: int = 4) -> list[dict]:
    """Wikipedia API — works from any IP, no key needed."""
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": max_results,
        "format": "json",
        "utf8": 1,
    }
    try:
        async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=20) as client:
            resp = await client.get("https://en.wikipedia.org/w/api.php", params=params)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        print(f"[web.search] Wikipedia error: {e}")
        return []

    results = []
    for item in data.get("query", {}).get("search", []):
        title = item.get("title", "")
        snippet = re.sub(r"<[^>]+>", "", item.get("snippet", ""))
        url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"
        results.append({"title": title, "url": url, "snippet": snippet, "domain": "en.wikipedia.org"})
    return results


def _curated_urls(query: str) -> list[dict]:
    """Known-good doc URLs matched to topic keywords."""
    q = query.lower()
    urls = []
    if any(k in q for k in ["python", "asyncio", "fastapi", "django", "flask", "pip"]):
        urls.append({"title": "Python 3 Docs", "url": "https://docs.python.org/3/", "domain": "docs.python.org", "snippet": ""})
    if any(k in q for k in ["docker", "container", "dockerfile", "compose"]):
        urls.append({"title": "Docker Docs", "url": "https://docs.docker.com/get-started/", "domain": "docs.docker.com", "snippet": ""})
    if any(k in q for k in ["kubernetes", "k8s", "pod", "helm", "kubectl"]):
        urls.append({"title": "Kubernetes Concepts", "url": "https://kubernetes.io/docs/concepts/", "domain": "kubernetes.io", "snippet": ""})
    if any(k in q for k in ["postgresql", "postgres", "sql", "database"]):
        urls.append({"title": "PostgreSQL Docs", "url": "https://www.postgresql.org/docs/current/", "domain": "postgresql.org", "snippet": ""})
    if any(k in q for k in ["redis", "cache", "pub/sub", "queue"]):
        urls.append({"title": "Redis Docs", "url": "https://redis.io/docs/", "domain": "redis.io", "snippet": ""})
    if any(k in q for k in ["nginx", "reverse proxy", "load balanc", "http server"]):
        urls.append({"title": "Nginx Docs", "url": "https://nginx.org/en/docs/", "domain": "nginx.org", "snippet": ""})
    if any(k in q for k in ["javascript", "js", "html", "css", "dom", "browser", "web api"]):
        urls.append({"title": "MDN Web Docs", "url": "https://developer.mozilla.org/en-US/docs/Web", "domain": "developer.mozilla.org", "snippet": ""})
    if any(k in q for k in ["git", "version control", "branch", "commit"]):
        urls.append({"title": "Pro Git Book", "url": "https://git-scm.com/book/en/v2", "domain": "git-scm.com", "snippet": ""})
    if any(k in q for k in ["linux", "bash", "shell", "unix", "systemd", "kernel", "process"]):
        urls.append({"title": "Linux Man Pages", "url": "https://man7.org/linux/man-pages/", "domain": "man7.org", "snippet": ""})
    return urls


async def ddg_search(query: str, max_results: int = 6) -> list[dict]:
    """
    Search pipeline: Wikipedia (primary) → curated docs → DDG (fallback).
    Returns list of {title, url, snippet, domain}.
    """
    results = await wikipedia_search(query, max_results=3)
    seen = {r["url"] for r in results}

    for c in _curated_urls(query):
        if c["url"] not in seen:
            results.append(c)
            seen.add(c["url"])

    # Try DDG only if still short on results
    if len(results) < 2:
        try:
            async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=12) as client:
                resp = await client.post("https://html.duckduckgo.com/html/", data={"q": query, "kl": "en-us"})
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                for r in soup.select(".result"):
                    title_el = r.select_one(".result__title a")
                    snippet_el = r.select_one(".result__snippet")
                    if not title_el:
                        continue
                    href = title_el.get("href", "")
                    if "uddg=" in href:
                        parsed = urllib.parse.urlparse(href)
                        href = urllib.parse.parse_qs(parsed.query).get("uddg", [href])[0]
                        href = urllib.parse.unquote(href)
                    domain = re.sub(r"https?://(?:www\.)?", "", href).split("/")[0]
                    if any(b in domain for b in BLOCKED_DOMAINS) or href in seen:
                        continue
                    results.append({"title": title_el.get_text(strip=True), "url": href,
                                    "snippet": snippet_el.get_text(strip=True) if snippet_el else "", "domain": domain})
                    seen.add(href)
                    if len(results) >= max_results:
                        break
        except Exception:
            pass

    results.sort(key=lambda r: any(p in r["domain"] for p in PRIORITY_DOMAINS), reverse=True)
    return results[:max_results]


async def fetch_page(url: str, max_chars: int = 6000) -> dict:
    """Fetch a web page and return its clean markdown text."""
    try:
        async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=30) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            content_type = resp.headers.get("content-type", "")
            if "html" not in content_type and "text" not in content_type:
                return {"url": url, "text": "", "error": "non-html content"}
    except Exception as e:
        return {"url": url, "text": "", "error": str(e)}

    soup = BeautifulSoup(resp.text, "lxml")
    for tag in soup.select("nav, footer, header, script, style, iframe, .sidebar, #sidebar, .ads, [class*='cookie'], [id*='cookie'], [class*='banner']"):
        tag.decompose()

    main = (
        soup.find("main")
        or soup.find("article")
        or soup.find(id=re.compile(r"content|main|article", re.I))
        or soup.find(class_=re.compile(r"content|main|article|post|body", re.I))
        or soup.body
    )

    html = str(main) if main else resp.text
    text = markdownify(html, heading_style="ATX", strip=["a", "img"])
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return {
        "url": url,
        "text": text[:max_chars],
        "title": soup.title.string.strip() if soup.title else url,
    }


async def search_and_fetch(
    query: str,
    num_search: int = 6,
    num_fetch: int = 2,
    source_agent: str = "researcher",
) -> list[dict]:
    """Full pipeline: search → fetch top pages → return content."""
    await bus.emit("web.search_started", {"query": query, "num_results": num_search}, source=source_agent)

    results = await ddg_search(query, max_results=num_search)

    await bus.emit("web.search_completed", {
        "query": query,
        "results_found": len(results),
        "urls": [r["url"] for r in results[:3]],
    }, source=source_agent)

    pages = []
    for r in results[:num_fetch]:
        await bus.emit("web.fetching", {"url": r["url"]}, source=source_agent)
        page = await fetch_page(r["url"])
        if page.get("text"):
            pages.append({
                "title": page.get("title", r["title"]),
                "url": r["url"],
                "snippet": r.get("snippet", ""),
                "content": page["text"],
                "domain": r["domain"],
            })
            await bus.emit("web.fetched", {"url": r["url"], "chars": len(page["text"])}, source=source_agent)

    return pages
