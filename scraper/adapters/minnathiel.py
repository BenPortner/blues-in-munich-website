"""Minna Thiel (restaurant/bar with an old rail bus, Bernd-Eichinger-Platz) — static programme page.

Listing: /programm/, a hand-edited WordPress page: month headings (h2), then one
details.wp-block-details per event:
  <summary>Mittwoch, 06.05.26, 20 Uhr<br>Schienenbuskonzert mit Andreas Liebert</summary>
  <p>…blurb…</p>
Times vary: "20 Uhr", "19-21 Uhr", "14 – 20 Uhr", "19:30 – 22:00 Uhr".
Summer brings free Wednesday "Schienenbuskonzerte" and open-air gigs (now and then a
blues act); in winter the page has only quiz nights. No detail pages, so events link to
the listing with a text fragment that scrolls to the entry.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from ..dates import combine, find_dates, find_time_range
from ..models import Event, clean_text, guess_type
from ..registry import adapter
from ._html import soup, text
from .stragula import text_fragment

VENUE = "Minna Thiel"
ADDRESS = "Bernd-Eichinger-Platz 1, 80333 München"
# "20 Uhr", "19-21 Uhr", "14 – 20 Uhr" (find_time_range wants hh:mm)
_HOURS = re.compile(r"(?<![\d.:])(\d{1,2})(?::(\d{2}))?(?:\s*[-–]\s*(\d{1,2})(?::(\d{2}))?)?\s*Uhr")


@adapter("minnathiel", allow_empty=True)  # the winter programme can be empty
def scrape(source, ctx):
    listing = urljoin(source["url"], "/programm/")
    return parse(ctx.http.text(listing), listing, ctx.today)


def parse(html, base_url, today=None):
    events = []
    for node in soup(html).select("details.wp-block-details"):
        summary = node.find("summary")
        if summary is None:
            continue
        lines = [clean_text(s) for s in summary.get_text("\n").split("\n") if clean_text(s)]
        if len(lines) < 2:
            continue
        when, title = lines[0], " ".join(lines[1:])
        days = find_dates(when, today=today)
        if not days:
            continue
        start, end = _times(when)
        summary.extract()
        events.append(Event(
            title=title,
            type=guess_type(title, "concert"),
            start=combine(days[0], start),
            end=combine(days[0], end) if end else None,
            url=f"{base_url}#:~:text={text_fragment(title)}",
            venue=VENUE,
            address=ADDRESS,
            description=text(node),
        ))
    return events


def _times(when: str) -> tuple[str | None, str | None]:
    start, end = find_time_range(when)
    if start:
        return start, end
    m = _HOURS.search(when.split(",", 2)[-1])  # skip the date so "26.05.26" isn't read as hours
    if not m:
        return None, None
    h1, m1, h2, m2 = m.groups()
    return f"{int(h1):02d}:{m1 or '00'}", (f"{int(h2):02d}:{m2 or '00'}" if h2 else None)
