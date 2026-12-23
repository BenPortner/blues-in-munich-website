"""Polite HTTP client shared by all adapters."""
from __future__ import annotations

import html
import os
import re
import time
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

_REPO = os.environ.get("GITHUB_REPOSITORY")
USER_AGENT = "BluesInMunichBot/1.0 (daily blues event listing; +https://www.bluesinmunich.de{})".format(
    f"; +https://github.com/{_REPO}" if _REPO else "")


class Http:
    def __init__(self, delay: float = 1.0, timeout: float = 30.0):
        self.delay = delay
        self.timeout = timeout
        self._last_hit: dict[str, float] = {}
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "de,en;q=0.8"})
        retry = Retry(total=3, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504))
        self.session.mount("https://", HTTPAdapter(max_retries=retry))
        self.session.mount("http://", HTTPAdapter(max_retries=retry))

    def _wait(self, url: str, delay: float | None = None) -> None:
        host = urlparse(url).netloc
        delay = self.delay if delay is None else max(delay, self.delay)
        elapsed = time.monotonic() - self._last_hit.get(host, 0.0)
        if elapsed < delay:
            time.sleep(delay - elapsed)
        self._last_hit[host] = time.monotonic()

    def get(self, url: str, params: dict | None = None, delay: float | None = None) -> requests.Response:
        """`delay` raises the pause between hits on this host (e.g. a robots.txt Crawl-delay)."""
        self._wait(url, delay)
        resp = self.session.get(url, params=params, timeout=self.timeout)
        check(resp)
        return resp

    def text(self, url: str, params: dict | None = None, delay: float | None = None) -> str:
        resp = self.get(url, params, delay)
        if not resp.encoding or resp.encoding.lower() == "iso-8859-1":
            resp.encoding = resp.apparent_encoding
        return resp.text

    def post_text(self, url: str, data: dict) -> str:
        """POST a form (e.g. a WordPress admin-ajax call) and return the response body."""
        self._wait(url)
        resp = self.session.post(url, data=data, timeout=self.timeout)
        check(resp)
        if not resp.encoding or resp.encoding.lower() == "iso-8859-1":
            resp.encoding = resp.apparent_encoding
        return resp.text

    def json(self, url: str, params: dict | None = None):
        return self.get(url, params).json()


def check(resp: requests.Response) -> None:
    """raise_for_status, but a 403 also says who refused: a site behind Cloudflare may block
    GitHub's runners while it answers everyone else, and only the reply tells the two apart."""
    try:
        resp.raise_for_status()
    except requests.HTTPError as exc:
        if resp.status_code != 403:
            raise
        raise requests.HTTPError(f"{exc} [{refusal(resp)}]", response=resp) from None


def refusal(resp: requests.Response) -> str:
    """'server=cloudflare; cf-mitigated=challenge; cf-ray=…; page: "Just a moment..."'"""
    parts = [f"{name}={resp.headers[name]}" for name in ("server", "cf-mitigated", "cf-ray")
             if resp.headers.get(name)]
    body = resp.text[:50_000]
    code = re.search(r"Error code:?\s*(?:<[^>]+>\s*)*(\d{3,4})", body, re.I)
    if code:
        parts.append(f"error code {code[1]}")
    title = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    page = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", title[1] if title else body))).strip()
    if page:
        parts.append(f'page: "{page[:150]}"')
    return "; ".join(parts) or "no details in the reply"
