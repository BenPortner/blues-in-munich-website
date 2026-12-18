"""Swing and the City — swing dance school; its front page lists the coming workshops and specials.

Each event is a card (WordPress "cmsmasters" icon box):
  div.cmsmasters_icon_box
    h2.icon_box_heading   "Sonntag, 10. Januar 2027", "Sonntag, 17. Januar", "18.-24. Januar 2027"
                          (placeholders like "Donnerstag, xx. Januar" have no date and are skipped)
    div.icon_box_text     h2 title, then p lines, one of them with the time:
                          "13:00-16:00 Uhr: Lindy Hop 1 Einsteiger", "16:00-19.00 Uhr, Block B",
                          "Kongressbar 20:30-1:00 Uhr" (a venue in front of the time)
    a.icon_box_button     "Buchen" (shop link), "Info", "Einfach vorbeikommen" (href "#")

The page writes the Kongress Bar's blues night as "Blues Verschwörung"; it is renamed to the
series' own "Bluesverschwörung" (SwinginMunich, manual_events.yaml), so duplicates merge.

Workshops without a venue on the card take params.venue / params.address (the studio the front
page names for them; it also says the Burlesque workshops are at the Boogie-Bären, which this
ignores). Cards under the "Save the Dates!" heading are specials elsewhere: no venue unless the
card names one. The source's filter keeps the blues events.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from ..dates import combine, find_dates, find_time_range
from ..models import Event, clean_text, guess_type
from ..registry import adapter
from ._html import soup, text

# Venues named on the cards, as the other sources list them
KNOWN_VENUES = {
    "kongressbar": ("Kongress Bar", "Theresienhöhe 15, 80339 München"),
    "kongress bar": ("Kongress Bar", "Theresienhöhe 15, 80339 München"),
}
# Series this page spells differently from their organisers and the other sources
TITLE_FIXES = [
    (re.compile(r"\bBlues\s*-?\s*Verschwörung", re.I), "Bluesverschwörung"),  # Kongress Bar's blues night
]
_DOT_TIME = re.compile(r"\b(\d{1,2})\.(\d{2})(?=\s*Uhr)")  # "19.00 Uhr"
_TIME_START = re.compile(r"\d{1,2}[:.]\d{2}")


@adapter("swingandthecity")
def scrape(source, ctx):
    params = source.get("params", {})
    url = source["url"]
    return parse(ctx.http.text(url), url, ctx.today, params.get("venue"), params.get("address"))


def parse(html, page_url, today=None, default_venue=None, default_address=None):
    events = []
    for card in soup(html).select("div.cmsmasters_icon_box"):
        days = find_dates(text(card.select_one("h2.icon_box_heading")), today=today)
        body = card.select_one("div.icon_box_text")
        title_el = body.find("h2") if body else None
        if not days or title_el is None:
            continue
        title = text(title_el)
        for pattern, fixed in TITLE_FIXES:
            title = pattern.sub(fixed, title)
        lines = [text(p) for p in body.find_all("p")]
        lines = [line for line in lines if line]

        t_start = t_end = None
        # The studio is only the workshops' venue; "Save the Dates!" specials happen elsewhere
        section = card.find_previous("h1", class_="cmsmasters_heading")
        special = section is not None and "save the date" in text(section).lower()
        venue, address = (None, None) if special else (default_venue, default_address)
        for line in lines:
            t_start, t_end = find_time_range(_DOT_TIME.sub(r"\1:\2", line))
            if t_start:
                place = clean_text(line[:_TIME_START.search(line).start()]).strip(" ,:–-")
                if place:
                    venue, address = KNOWN_VENUES.get(place.lower(), (place, None))
                break

        first, last = days[0], days[-1]
        end = _end(first, last, t_start, t_end)
        button = card.select_one("a.icon_box_button")
        href = button.get("href", "") if button else ""
        action = text(button)
        events.append(Event(
            title=title,
            # the title first: a party blurb may mention its "Schnupperkurs"
            type=guess_type(title, "") or guess_type(" ".join(lines), "")
            or ("workshop" if action == "Buchen" else "social"),
            start=combine(first, t_start),
            end=end,
            url=href if href.startswith("http") else page_url,
            venue=venue,
            address=address,
            description=" · ".join(lines),
        ))
    return events


def _end(first: date, last: date, t_start: str | None, t_end: str | None) -> str | None:
    if t_end:
        # "20:30-1:00 Uhr" ends after midnight
        end_day = last + timedelta(days=1) if last == first and t_start and t_end < t_start else last
        return combine(end_day, t_end)
    return last.isoformat() if last != first else None
