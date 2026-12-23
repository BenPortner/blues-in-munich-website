import pytest
import requests
from requests.structures import CaseInsensitiveDict

from scraper.http import check

URL = "https://www.in-muenchen.de/wp-json/wp/v2/in-event-listing?search=blues"


def response(status, body, headers=None, reason="Forbidden"):
    resp = requests.Response()
    resp.status_code, resp.reason, resp.url, resp.encoding = status, reason, URL, "utf-8"
    resp._content = body.encode()
    resp.headers = CaseInsensitiveDict(headers or {})
    return resp


def test_403_from_cloudflare_says_who_refused():
    page = ('<!DOCTYPE html><html><head><title>Attention Required! | Cloudflare</title></head><body>'
            '<h1>Sorry, you have been blocked</h1><span class="cf-error-code">Error code: <b>1020</b></span>')
    resp = response(403, page, {"Server": "cloudflare", "CF-RAY": "a6e8-FRA", "cf-mitigated": "challenge"})
    with pytest.raises(requests.HTTPError) as err:
        check(resp)
    message = str(err.value)
    assert message.startswith(f"403 Client Error: Forbidden for url: {URL} [")
    assert ('server=cloudflare; cf-mitigated=challenge; cf-ray=a6e8-FRA; error code 1020; '
            'page: "Attention Required! | Cloudflare"]') in message
    assert err.value.response is resp


def test_403_without_a_page_title_shows_the_start_of_the_reply():
    resp = response(403, '{"code":"rest_forbidden","message":"Sorry, you are not allowed"}')
    with pytest.raises(requests.HTTPError, match=r'\[page: "\{"code":"rest_forbidden"'):
        check(resp)


def test_other_errors_are_unchanged():
    with pytest.raises(requests.HTTPError) as err:
        check(response(404, "<title>Not here</title>", reason="Not Found"))
    assert str(err.value) == f"404 Client Error: Not Found for url: {URL}"
    check(response(200, "ok", reason="OK"))
