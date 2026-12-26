"""Mario Spelthan — a Munich blues guitarist's own site, with the dates of all his bands.

/auftritte/ is a static page with a row per gig, under an h3 for the year:
  <div><div>13.01.2027<span>19:00 Uhr</span></div>          (or "14:00–16:00 Uhr", or no time)
    <div><h4>Kleines Theater Haar</h4>[<p>Fish and Blues</p>]<p>Casinostr. 6, 85540 Haar</p>[<a>venue's site</a>]</div>
    <p>mit den Ramblers</p></div>
The class names are layout utilities (Tailwind), so rows are found by their h4. The act is the title: "mit den
Ramblers" -> "The Ramblers", "mit Blue4Two" -> "Blue4Two".

params.only_postcodes: regex; gigs elsewhere are dropped (the bands tour as far as the Bavarian Forest).
params.postcodes: {town: postcode} for addresses that lack one (the site takes an address without one for Munich).
params.skip_venues: venue names (regexes) to leave out.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from ..dates import combine, find_dates, find_time_range
from ..models import Event
from ..registry import adapter
from ._html import soup, text

_POSTCODE = re.compile(r"\b\d{5}\b")


@adapter("mario_spelthan")
def scrape(source, ctx):
    params = source.get("params", {})
    page = urljoin(source["url"], "/auftritte/")
    return parse(ctx.http.text(page), page, params.get("only_postcodes"),
                 params.get("postcodes"), params.get("skip_venues"))


def parse(html, base_url, only_postcodes=None, postcodes=None, skip_venues=None):
    events = []
    for heading in soup(html).select("h4"):
        place, row = heading.parent, heading.parent.parent
        when = text(row.find("div"))
        days = find_dates(when)
        act = _act(text(row.find("p", recursive=False)))
        lines = [text(p) for p in place.find_all("p")]
        venue, address = text(heading), _with_postcode(lines[-1] if lines else "", postcodes or {})
        postcode = _POSTCODE.search(address)
        if not days or not act:
            continue
        if only_postcodes and postcode and not re.fullmatch(only_postcodes, postcode[0]):
            continue
        if any(re.search(pattern, venue, re.I) for pattern in skip_venues or []):
            continue
        start, end = find_time_range(when)
        events.append(Event(
            title=act,
            type="concert",
            start=combine(days[0], start),
            end=combine(days[0], end) if end else None,
            url=base_url,
            venue=venue,
            address=address or None,
            description=" · ".join([*lines[:-1], "Mit Mario Spelthan"]),
        ))
    return events


def _act(text: str) -> str:
    act = re.sub(r"^mit\s+den\s+", "The ", text)
    return re.sub(r"^mit\s+", "", act)


def _with_postcode(address: str, postcodes: dict) -> str:
    if not _POSTCODE.search(address):
        for town, code in postcodes.items():
            address = re.sub(rf"\b{re.escape(town)}\b", f"{code} {town}", address)
    return address
