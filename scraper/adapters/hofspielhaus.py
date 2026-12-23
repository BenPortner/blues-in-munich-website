"""Hofspielhaus (small theatre off Marienplatz: cabaret, comedy, music theatre, now and then a blues act).

/spielplan/ lists every upcoming date on one page (about four months ahead; ?mo=&yr= only narrows it to
a month). Each date is an a.table-row linking to the production's page:
  .dates "Mittwoch, 27.01.2027", .time "20:00 Uhr",
  .name "Christian Christl – Bayoogie Masters" with span.untertitel "… die Meister aus Blues und Boogie Woogie",
  .art "Konzert" / "Musikkabarett" / "Theater" / "" (the production's kind), .ort "Theater" / "Loft" (the room)
The subtitle is the only text the listing has, so it becomes the description. The kind becomes a category,
so the source's `concert_categories` file cabaret with a blues number as "other".
"""
from __future__ import annotations

from urllib.parse import urljoin

from ..dates import combine, find_dates, find_time_range
from ..models import Event, clean_text, guess_type
from ..registry import adapter
from ._html import soup, text

VENUE = "Hofspielhaus"
ADDRESS = "Falkenturmstraße 8, 80331 München"


@adapter("hofspielhaus")
def scrape(source, ctx):
    listing = urljoin(source["url"], "/spielplan/")
    return parse(ctx.http.text(listing), listing, ctx.today)


def parse(html, base_url, today=None):
    events = []
    for row in soup(html).select("a.table-row"):
        name = row.select_one(".name")
        days = find_dates(text(row.select_one(".dates")), today=today)
        if name is None or not days:
            continue
        subtitle = name.select_one(".untertitel")
        description = text(subtitle)
        for span in name.select("span"):
            span.extract()
        title = clean_text(name.get_text(" "))
        if not title:
            continue
        kind = text(row.select_one(".art"))
        room = text(row.select_one(".ort"))
        start, end = find_time_range(text(row.select_one(".time")))
        events.append(Event(
            title=title,
            type=guess_type(f"{title} {kind}", "concert"),
            start=combine(days[0], start),
            end=combine(days[0], end) if end else None,
            url=urljoin(base_url, row["href"]),
            venue=f"{VENUE} – {room}" if room and room != "Theater" else VENUE,
            address=ADDRESS,
            description=description,
            categories=[kind] if kind else [],
        ))
    return events
