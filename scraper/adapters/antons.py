"""Antons (bar and restaurant in Giesing, the former Grünes Eck) — static programme page.

/veranstaltungen lists the coming weeks, about four dates, in ul#events:
  <li class="event"><div title="Sa., 16. Jan. 2027, 20:30 Uhr">…</div>
    <div><h4 title="»Sir« Oliver Mally &amp; Peter Schneider">…</h4><div><p>…blurb…</p></div></li>
The second div is never closed, so the parser nests every later event inside it: events are read from their h4,
not from the li. Cancelled dates stay as a notice ("Session entfällt") and are skipped. There are no event pages
(the h4 links to the artist's site), so events link to the listing with a text fragment that scrolls to the entry.
The site answers over plain http only.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from ..dates import combine, find_dates, find_time_range
from ..models import Event, clean_text, guess_type
from ..registry import adapter
from ._html import soup, text
from .stragula import text_fragment

VENUE = "Antons"
ADDRESS = "St.-Martin-Straße 7, 81541 München"
_CANCELLED = re.compile(r"entfällt|abgesagt", re.I)


@adapter("antons", allow_empty=True)  # few dates at a time, so the list can run empty
def scrape(source, ctx):
    listing = urljoin(source["url"], "/veranstaltungen")
    return parse(ctx.http.text(listing), listing)


def parse(html, base_url):
    programme = soup(html).select_one("ul#events")
    if programme is None:
        raise RuntimeError("no ul#events on the page — page layout may have changed")
    events = []
    for heading in programme.select("h4"):
        title = clean_text(heading.get("title") or text(heading))
        when = heading.find_previous("div", title=True)
        days = find_dates(when["title"]) if when else []
        if not title or not days or _CANCELLED.search(title):
            continue
        events.append(Event(
            title=title,
            type=guess_type(title, "concert"),
            start=combine(days[0], find_time_range(when["title"])[0]),
            url=f"{base_url}#:~:text={text_fragment(title)}",
            venue=VENUE,
            address=ADDRESS,
            description=text(heading.find_next_sibling("div")),
        ))
    return events
