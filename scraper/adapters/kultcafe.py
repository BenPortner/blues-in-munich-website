"""KultCafe Gilching (~20 km W) — small stage with live music most evenings, about a third of it blues.

WordPress with Modern Events Calendar; /wp-json/wp/v2/mec-events lists the events, newest post first, past ones
included (~180 gigs a year). The API has no date field, so date and time come from what each post does have:
  link               ".../events/zed-mitchell-2027-01-08/" (posts up to 12/2026 have a copied slug without a date)
  content, excerpt   "Am Freitag, den 8. Januar 2027, …", "Beginn ist um 19:00 Uhr."; before: "Am 18.12.2026 …", no time
  _embedded.wp:term  mec_category names, the genres: "Blues", "Classic Rock", "Rock &amp; Pop"
A date in the text counts only with its year: old posts stay in the list, and guessing the year could turn a
past gig into a coming one. The content goes before the excerpt, which was sometimes left over from another gig.
Genres become tags, so `filter: blues_title` keeps the gigs the venue itself files under Blues.

params.max_pages: pages of 100 posts to read (default 3).
"""
from __future__ import annotations

import html
import json
import re
from datetime import date
from urllib.parse import urljoin

from ..dates import combine, find_dates, find_time_range
from ..models import Event, clean_text, guess_type
from ..registry import adapter
from ._html import soup, text

VENUE = "KultCafe Gilching"
ADDRESS = "Am Bahnhof 3, 82205 Gilching"
PER_PAGE = 100
_LINK_DATE = re.compile(r"-(\d{4})-(\d{2})-(\d{2})/?$")
_FULL_DATE = re.compile(r"\b\d{1,2}\.\s*(?:\d{1,2}\.|[A-Za-zä]+)\s*20\d\d\b")


@adapter("kultcafe")
def scrape(source, ctx):
    api = urljoin(source["url"], "/wp-json/wp/v2/mec-events")
    events = []
    for page in range(1, source.get("params", {}).get("max_pages", 3) + 1):
        items = json.loads(ctx.http.text(api, {
            "per_page": PER_PAGE,
            "page": page,
            "_embed": "wp:term",
            "_fields": "link,title,content,excerpt,_links,_embedded",
        }))
        events.extend(parse(items))
        if len(items) < PER_PAGE:
            break
    return events


def parse(items: list[dict]) -> list[Event]:
    events = []
    for item in items:
        title = clean_text(html.unescape(item["title"]["rendered"]))
        content, excerpt = (text(soup(item[k]["rendered"])) for k in ("content", "excerpt"))
        day = _day(item["link"], content, excerpt)
        if not title or not day:
            continue
        start = find_time_range(content)[0] or find_time_range(excerpt)[0]
        events.append(Event(
            title=title,
            type=guess_type(title, "concert"),
            start=combine(day, start),
            url=item["link"],
            venue=VENUE,
            address=ADDRESS,
            description=content or excerpt,
            tags=[html.unescape(t["name"]) for group in item.get("_embedded", {}).get("wp:term", [])
                  for t in group if t["taxonomy"] == "mec_category"],
        ))
    return events


def _day(link: str, *texts: str) -> date | None:
    m = _LINK_DATE.search(link)
    if m:
        try:
            return date(*map(int, m.groups()))
        except ValueError:
            pass
    for body in texts:
        m = _FULL_DATE.search(body)
        days = find_dates(m[0]) if m else []
        if days:
            return days[0]
    return None
