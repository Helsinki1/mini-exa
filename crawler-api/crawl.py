"""Fetch one approved URL. Every discovered URL goes back to corpus-api."""

from time import monotonic, sleep
from urllib.parse import urldefrag, urljoin

import httpx
from bs4 import BeautifulSoup
from bs4.exceptions import ParserRejectedMarkup
from protego import Protego

AGENT = "MiniExaBot"
MAX_BYTES = 1_048_576
MAX_LINKS = 500


def resolve(base, href):
    """Resolve HTTP links without deciding whether they deserve another fetch."""
    try:
        url = httpx.URL(urldefrag(urljoin(base, href.strip())).url)
        if (
            url.scheme in ("http", "https")
            and url.host
            and not url.userinfo
            and len(str(url)) <= 2048
        ):
            return str(url)
    except (ValueError, httpx.InvalidURL):
        pass
    return None


def extract(url, html):
    soup = BeautifulSoup(html, "html.parser")
    base = soup.find("base", href=True)
    base_url = (resolve(url, base["href"]) if base else None) or url
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    for tag in soup(["script", "style", "template", "head"]):
        tag.decompose()

    links = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith("#"):
            continue
        target = resolve(base_url, href)
        if target:
            links.append({"url": target, "anchor": tag.get_text(" ", strip=True)[:256]})
            if len(links) == MAX_LINKS:
                break
    return {"title": title, "text": soup.get_text(" ", strip=True), "links": links}


class Fetcher:
    """Single worker. Only operator-configured origins may receive requests."""

    def __init__(self, origins, transport=None):
        self.origins = origins
        self.transport = transport
        self.robots = {}
        self.last_request = {}

    def get(self, client, origin, url, delay=1):
        remaining = self.last_request.get(origin, 0) + delay - monotonic()
        if remaining > 30:
            raise ValueError("origin delay exceeds worker wait limit")
        if remaining > 0:
            sleep(remaining)
        self.last_request[origin] = monotonic()
        with client.stream("GET", url) as response:
            if response.status_code == 200:
                data = bytearray()
                for chunk in response.iter_bytes(chunk_size=16384):
                    if len(data) + len(chunk) > MAX_BYTES:
                        raise ValueError("response too large")
                    data.extend(chunk)
                return response, bytes(data)
            return response, b""

    def rules(self, client, origin):
        expires, rules = self.robots.get(origin, (0, None))
        if expires <= monotonic():
            response, data = self.get(client, origin, origin + "/robots.txt")
            if response.status_code not in (200, 404, 410):
                raise ValueError("robots unavailable")
            rules = Protego.parse(data.decode("utf-8", "replace"))
            self.robots[origin] = (monotonic() + 3600, rules)
        return rules

    def fetch(self, url):
        page = {"url": url, "status": None, "links": []}
        origin = str(httpx.URL(url).copy_with(path="", query=None, fragment=None))
        if origin not in self.origins:
            return {**page, "error": "unconfigured origin"}

        try:
            with httpx.Client(
                transport=self.transport,
                follow_redirects=False,
                timeout=10,
                trust_env=False,
                headers={"User-Agent": AGENT, "Accept-Encoding": "identity"},
            ) as client:
                rules = self.rules(client, origin)
                if not rules.can_fetch(url, AGENT):
                    return {**page, "error": "robots denied"}
                response, body = self.get(
                    client, origin, url, max(1, rules.crawl_delay(AGENT) or 0)
                )
            page["status"] = response.status_code
            if response.has_redirect_location:
                # Redirects need their own admission decision, even on the same host.
                target = resolve(url, response.headers["location"])
                if target:
                    page["links"].append(
                        {"url": target, "anchor": "", "redirect": True}
                    )
            elif response.status_code != 200:
                page["error"] = "HTTP error"
            elif (
                response.headers.get("content-type", "").split(";")[0].strip().lower()
                != "text/html"
            ):
                page["error"] = "expected HTML"
            else:
                page.update(extract(url, body))
        except (httpx.HTTPError, httpx.InvalidURL, ParserRejectedMarkup) as exc:
            page["error"] = type(exc).__name__
        except ValueError as exc:
            page["error"] = str(exc)
        return page
