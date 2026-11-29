"""Kulturzentrum Giesinger Bahnhof — static programme page.

Listing: /programm/ (~140 events, about three months ahead; the site's Events Manager
.ics feed stops after 50 events, so it misses the later months). Each event:
  div.event
    div.event__dates  span.dates "Mi. 20.01.27" or "Mo. 16.11.26 – Di. 22.12.26",
                      span.times "20:00 Uhr" or "11:00 – 17:00 Uhr"
    div.event__container
      a[href=detail page] > span.subcategory "Session", h3.title, h4.subtitle?, p…
      div.event__buttons  div.block "<strong>Eintritt</strong> …"
"""
from __future__ import annotations

from urllib.parse import urljoin

from ..dates import combine, find_dates, find_time_range
from ..models import Event, clean_text, guess_type
from ..registry import adapter
from ._html import soup, text

VENUE = "Kulturzentrum Giesinger Bahnhof"
ADDRESS = "Giesinger Bahnhofplatz 1, 81539 München"


@adapter("giesinger_bahnhof")
def scrape(source, ctx):
    listing = urljoin(source["url"], "/programm/")
    return parse(ctx.http.text(listing), listing, ctx.today)


def parse(html, base_url, today=None):
    events = []
    for node in soup(html).select("div.event"):
        days = find_dates(text(node.select_one(".event__dates .dates")), today=today)
        title_el = node.select_one(".event__container h3.title")
        if not days or title_el is None:
            continue
        t_start, t_end = find_time_range(text(node.select_one(".event__dates .times")))
        link = node.select_one(".event__container a[href]")
        content = node.select_one(".event__container__content")
        category = clean_text(text(content.select_one(".subcategory"))) if content else ""
        subtitle = text(content.select_one("h4.subtitle")) if content else ""
        body = " ".join(text(p) for p in content.find_all("p")) if content else ""
        entry = next((text(b).removeprefix("Eintritt").strip() for b in node.select(".event__buttons .block")
                      if text(b).startswith("Eintritt")), "")
        title = text(title_el)
        last = days[-1]
        events.append(Event(
            title=title,
            type=guess_type(f"{title} {category}", "concert"),
            start=combine(days[0], t_start),
            end=combine(last, t_end) if t_end else (last.isoformat() if last != days[0] else None),
            url=urljoin(base_url, link["href"]) if link else base_url,
            venue=VENUE,
            address=ADDRESS,
            description=" · ".join(p for p in [subtitle, body, f"Eintritt: {entry}" if entry else ""] if p),
            tags=[category] if category else [],
        ))
    return events
