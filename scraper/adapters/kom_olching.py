"""KOM — Kulturwerkstatt am Olchinger Mühlbach (the town of Olching's culture centre, ~20 km W).

/besucher/veranstaltungskalender lists the coming months (about half a year, ~50 dates; a "Mehr laden"
button fetches more by JavaScript). Each date is a div.gdc-object:
  .gdc-date "Freitag 12. März" (no year),
  .gdc-time "20:00 Uhr &dash; 22:00 Uhr" (an HTML5 entity the parser leaves as it is: unescaped here),
  .gdc-title a "LUDWIG SEUSS TRIO & ABI WALLENSTEIN", .gdc-description "GROOVIN´ THE BLUES" (a tagline, often
  missing), .gdc-attributes (price)
The title link carries the full date, "…/detail?ludwig-seuss-trio-abi-wallenstein-737901&…&selectedDate=
Freitag, 12.3.2027, 20:00 Uhr", so the date comes from there; the event page needs only its first parameter.
Exhibitions spanning several days list a date range in .gdc-date; they start on the selected date.
"""
from __future__ import annotations

import html
from urllib.parse import parse_qs, urljoin, urlsplit

from ..dates import combine, find_dates, find_time_range
from ..models import Event, clean_text, guess_type
from ..registry import adapter
from ._html import soup, text

VENUE = "KOM Olching"
ADDRESS = "Hauptstraße 68, 82140 Olching"


@adapter("kom_olching")
def scrape(source, ctx):
    listing = urljoin(source["url"], "/besucher/veranstaltungskalender")
    return parse(ctx.http.text(listing), listing)


def parse(page_html, base_url):
    events = []
    for node in soup(page_html).select("div.gdc-object"):
        link = node.select_one(".gdc-title a[href]")
        if link is None:
            continue
        href = urljoin(base_url, link["href"])
        parts = urlsplit(href)
        selected = parse_qs(parts.query).get("selectedDate", [""])[0]
        days = find_dates(selected)
        title = clean_text(link.get_text(" "))
        if not days or not title:
            continue
        start, end = find_time_range(html.unescape(text(node.select_one(".gdc-time"))).replace("\u2010", "-"))
        start = start or find_time_range(selected)[0]
        page = parts._replace(query=parts.query.split("&", 1)[0]).geturl()
        events.append(Event(
            title=title,
            type=guess_type(title, "concert"),
            start=combine(days[0], start),
            end=combine(days[0], end) if end else None,
            url=page,
            venue=VENUE,
            address=ADDRESS,
            description=text(node.select_one(".gdc-description")),
        ))
    return events
