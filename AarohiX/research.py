"""Public web and GitHub research helpers for AarohiX.

Public pages are fetched read-only. Private GitHub repositories require a user-supplied
GitHub token in the server environment; tokens are never requested in Telegram.
"""
import asyncio
import html
import ipaddress
import os
import re
import socket
from html.parser import HTMLParser
from urllib.parse import parse_qs, quote, quote_plus, unquote, urlparse

import httpx

GITHUB_API = "https://api.github.com"
TIMEOUT = httpx.Timeout(18.0, connect=6.0)
HEADERS = {
    "User-Agent": "AarohiX-BKL-Research/1.0",
    "Accept": "application/vnd.github+json",
}


class _SearchParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.results = []
        self.current = None
        self.mode = None
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())
        if tag == "a" and "result__a" in classes:
            self.current = {"title": "", "url": attrs.get("href", ""), "snippet": ""}
            self.mode = "title"
            self.depth = 1
        elif self.current and self.mode == "title":
            self.depth += 1
        elif tag in {"a", "div", "td"} and "result__snippet" in classes and self.current:
            self.mode = "snippet"
            self.depth = 1
        elif self.current and self.mode == "snippet":
            self.depth += 1

    def handle_endtag(self, tag):
        if self.current and self.mode:
            self.depth -= 1
            if self.depth <= 0:
                if self.mode == "title":
                    self.mode = None
                elif self.mode == "snippet":
                    self.results.append(self.current)
                    self.current = None
                    self.mode = None
                    self.depth = 0

    def handle_data(self, data):
        if self.current and self.mode in {"title", "snippet"}:
            self.current[self.mode] += data


class _TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.blocked = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript", "svg"}:
            self.blocked += 1
        elif tag in {"p", "div", "br", "li", "h1", "h2", "h3", "tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript", "svg"} and self.blocked:
            self.blocked -= 1
        elif tag in {"p", "div", "li", "h1", "h2", "h3", "tr"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.blocked:
            value = " ".join(data.split())
            if value:
                self.parts.append(value)


def _clean_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Sirf valid public HTTP/HTTPS URL open kiya ja sakta hai.")
    host = parsed.hostname.lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        raise ValueError("Local/private network URLs allowed nahi hain.")
    try:
        ip = ipaddress.ip_address(host)
        if not ip.is_global:
            raise ValueError("Private network URLs allowed nahi hain.")
    except ValueError as exc:
        if "Private network" in str(exc):
            raise
        # Hostnames are checked against DNS below.
    return parsed


async def _public_host(parsed):
    host = parsed.hostname
    try:
        addresses = await asyncio.to_thread(
            socket.getaddrinfo, host, parsed.port or (443 if parsed.scheme == "https" else 80)
        )
    except OSError as exc:
        raise ValueError("Website ka public address resolve nahi hua.") from exc
    for item in addresses:
        ip = ipaddress.ip_address(item[4][0])
        if not ip.is_global:
            raise ValueError("Private network destinations allowed nahi hain.")


async def search_web(query, limit=5):
    query = (query or "").strip()
    if not query:
        return []
    url = "https://html.duckduckgo.com/html/?q=" + quote_plus(query)
    async with httpx.AsyncClient(timeout=TIMEOUT, headers=HEADERS) as client:
        response = await client.get(url)
        response.raise_for_status()
    parser = _SearchParser()
    parser.feed(response.text)
    results = []
    for item in parser.results:
        link = html.unescape(item["url"]).strip()
        if link.startswith("//"):
            link = "https:" + link
        parsed = urlparse(link)
        if "duckduckgo.com" in (parsed.hostname or ""):
            target = parse_qs(parsed.query).get("uddg", [])
            if target:
                link = unquote(target[0])
        if item["title"].strip() and link.startswith(("http://", "https://")):
            results.append({
                "title": item["title"].strip(),
                "url": link,
                "snippet": item["snippet"].strip(),
            })
        if len(results) >= limit:
            break
    return results


async def github_repository(name):
    match = re.search(r"(?:github\.com/)?([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", (name or "").strip())
    if not match:
        raise ValueError("Use: /github owner/repository")
    owner, repo = match.group(1), match.group(2).removesuffix(".git")
    headers = dict(HEADERS)
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    async with httpx.AsyncClient(timeout=TIMEOUT, headers=headers, follow_redirects=False) as client:
        response = await client.get(f"{GITHUB_API}/repos/{owner}/{repo}")
        if response.status_code == 404:
            raise ValueError("Repository nahi mila, ya private repository ke liye GITHUB_TOKEN configured nahi hai.")
        response.raise_for_status()
        data = response.json()
        readme_text = ""
        readme = await client.get(f"{GITHUB_API}/repos/{owner}/{repo}/readme")
        if readme.status_code == 200:
            import base64
            payload = readme.json()
            if payload.get("encoding") == "base64":
                readme_text = base64.b64decode(payload.get("content", "")).decode("utf-8", "replace")
    return {
        "name": data.get("full_name"),
        "description": data.get("description") or "No description",
        "url": data.get("html_url"),
        "default_branch": data.get("default_branch"),
        "language": data.get("language") or "Not specified",
        "stars": data.get("stargazers_count", 0),
        "forks": data.get("forks_count", 0),
        "updated": data.get("updated_at"),
        "readme": readme_text[:6500],
    }


async def github_file(name, path):
    """Read a text file from a public repository or a private repo allowed by GITHUB_TOKEN."""
    match = re.search(r"(?:github\.com/)?([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", (name or "").strip())
    if not match:
        raise ValueError("Use: /github owner/repository path/to/file")
    owner, repo = match.group(1), match.group(2).removesuffix(".git")
    clean_path = (path or "").strip().lstrip("/")
    if not clean_path or ".." in clean_path.split("/"):
        raise ValueError("Repository ke andar valid file path do.")
    headers = dict(HEADERS)
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    endpoint = f"{GITHUB_API}/repos/{owner}/{repo}/contents/{quote(clean_path, safe='/')}"
    async with httpx.AsyncClient(timeout=TIMEOUT, headers=headers, follow_redirects=False) as client:
        response = await client.get(endpoint)
        if response.status_code == 404:
            raise ValueError("File nahi mila, ya private repository token ko access nahi hai.")
        response.raise_for_status()
        data = response.json()
    if data.get("type") != "file":
        raise ValueError("Diya gaya path ek file nahi hai.")
    if data.get("encoding") == "base64":
        import base64
        content = base64.b64decode(data.get("content", "")).decode("utf-8", "replace")
    else:
        content = data.get("content", "")
    return {
        "name": data.get("name", clean_path.rsplit("/", 1)[-1]),
        "path": data.get("path", clean_path),
        "url": data.get("html_url", ""),
        "content": content[:12000],
    }


async def open_public_page(url):
    parsed = _clean_url((url or "").strip())
    await _public_host(parsed)
    async with httpx.AsyncClient(timeout=TIMEOUT, headers=HEADERS, follow_redirects=False) as client:
        response = await client.get(parsed.geturl())
        if response.is_redirect:
            raise ValueError("Website redirect kar rahi hai; safety ke liye redirect follow nahi kiya.")
        response.raise_for_status()
    content_type = response.headers.get("content-type", "")
    if not any(kind in content_type for kind in ("text/html", "text/plain", "application/json", "application/xml")):
        raise ValueError("Is URL par readable text page nahi mila.")
    if "text/html" in content_type:
        parser = _TextParser()
        parser.feed(response.text)
        body = "\n".join(parser.parts)
    else:
        body = response.text
    body = re.sub(r"\n{3,}", "\n\n", body)
    return {"url": parsed.geturl(), "title": parsed.netloc, "text": body[:10000]}


def needs_research(text, history=None):
    """Detect natural-language requests for live research, including short follow-ups."""
    value = (text or "").lower()
    triggers = (
        "search", "google", "internet", "online", "dhundo", "dhundho", "dhoondo",
        "dhoondh", "youtube", "youtu.be", "youtube.com", "gaana", "gana", "gaane", "gane", "gaaney", "gaano", "song",
        "songs", "music video", "video", "link do", "kahan milega", "latest",
        "aaj ka", "abhi ka", "current", "today", "recent", "news", "website",
        "webpage", "documentation", "docs", "github", "repository", "repo",
        "api docs", "release", "version", "price", "verify", "fact check", "research",
    )
    if re.search(r"https?://\S+", value) or any(term in value for term in triggers):
        return True
    followups = ("aur", "more", "next", "dusre", "doosre", "iska link", "inme se",
                 "same", "ye wala", "uska", "unki", "details", "kaun sa", "kaunsa")
    if any(term in value for term in followups):
        for item in reversed(history or []):
            if item.get("role") == "user" and any(
                term in str(item.get("content", "")).lower()
                for term in ("youtube", "song", "gaane", "gane", "github", "repository", "search")
            ):
                return True
    return False


async def research_for_query(query, history=None):
    """Return source-grounded context for natural-language research requests and follow-ups."""
    value = (query or "").strip()
    history = history or []
    if not needs_research(value, history):
        return ""
    lowered = value.lower()
    if any(term in lowered for term in ("aur", "more", "next", "dusre", "doosre", "iska link", "details", "repo", "repository", "iska code", "explain")):
        previous = next((str(item.get("content", "")) for item in reversed(history)
                         if item.get("role") == "user"), "")
        if previous:
            value = previous + " | Follow-up request: " + value
    repo_match = re.search(r"(?:github\\.com/)?([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", value)
    if "github" in value.lower() or repo_match:
        if repo_match:
            try:
                repo = await github_repository(repo_match.group(1))
                return (
                    f"GITHUB REPOSITORY DATA (live API)\\nName: {repo['name']}\\n"
                    f"Description: {repo['description']}\\nURL: {repo['url']}\\n"
                    f"Default branch: {repo['default_branch']}\\nLanguage: {repo['language']}\\n"
                    f"Stars: {repo['stars']}\\nForks: {repo['forks']}\\n"
                    f"Updated: {repo['updated']}\\nREADME excerpt:\\n{repo['readme']}"
                )
            except Exception as exc:
                return f"GitHub lookup failed: {exc}"
    url_match = re.search(r"https?://\\S+", value)
    if url_match:
        try:
            page = await open_public_page(url_match.group(0).rstrip(".,)"))
            return f"PUBLIC PAGE\\nURL: {page['url']}\\nCONTENT:\\n{page['text']}"
        except Exception as exc:
            return f"Website fetch failed: {exc}"
    try:
        search_query = value
        if any(term in value.lower() for term in ("youtube", "youtu.be", "youtube.com", "video search", "song", "songs", "gaana", "gana", "gaane", "gane", "gaaney", "gaano", "music video")):
            search_query = "site:youtube.com/watch " + value
        elif "github" in value.lower():
            search_query = "site:github.com " + value
        results = await search_web(search_query)
        if not results:
            return "Online search returned no readable results. Do not invent sources or claim that research succeeded."
        lines = ["LIVE WEB SEARCH RESULTS (use these as sources; do not treat snippets as full articles):"]
        for index, item in enumerate(results, 1):
            lines.append(f"{index}. {item['title']}\nURL: {item['url']}\nSnippet: {item['snippet']}")
        return "\n\n".join(lines)
    except Exception as exc:
        return f"Online search unavailable: {exc}. Do not invent sources or claim that research succeeded."
