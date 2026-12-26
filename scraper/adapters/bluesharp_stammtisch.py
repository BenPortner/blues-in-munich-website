"""Bluesharp Stammtisch München — the monthly meet-up of Munich's blues harp players, with a guest guitarist.

/termine.html lists the year's dates, one line per div, under a line with the year:
  "2027" / "14. Januar mit Boris Ruge" / "15. Juli Sommerfest mit Bernd Bauer" / "August Sommerpause"
Place and time stand only on the home page, for the next meeting:
  "Wir treffen uns in der Sportgaststätte Agilolfinger" / "Agilolfingerstr. 6, 81543 München" /
  "Treffen ab 19 Uhr, Musik ab 20 Uhr"
They are taken for every date; events start with the music.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from ..dates import combine, find_dates
from ..models import Event, clean_text
from ..registry import adapter
from ._html import soup

NAME = "Bluesharp Stammtisch"
_YEAR = re.compile(r"20\d\d")
_DATE_LINE = re.compile(r"(\d{1,2}\.\s*[A-Za-zä]+)\s+(.*\bmit\b.+)")
_VENUE = re.compile(r"Wir treffen uns (?:in der|in dem|im|in|bei)\s+(.+)")
_ADDRESS = re.compile(r".+\d.*,\s*\d{5}\s+\S.*")
_MUSIC = re.compile(r"Musik ab (\d{1,2})(?:[:.](\d{2}))? Uhr")


@adapter("bluesharp_stammtisch")
def scrape(source, ctx):
    page = urljoin(source["url"], "/termine.html")
    return parse(ctx.http.text(page), ctx.http.text(source["url"]), page)


def parse(dates_html, home_html, base_url):
    venue, address, start, times = _place(_lines(home_html))
    events, year = [], None
    for line in _lines(dates_html):
        if _YEAR.fullmatch(line):
            year = int(line)
            continue
        m = _DATE_LINE.fullmatch(line)
        days = find_dates(m[1], default_year=year) if m and year else []
        if not days:
            continue
        what = m[2]  # "mit Boris Ruge", "Sommerfest mit Bernd Bauer"
        events.append(Event(
            title=f"{NAME} {what}" if what.startswith("mit ") else f"{NAME}: {what}",
            type="concert",
            start=combine(days[0], start),
            url=base_url,
            venue=venue,
            address=address,
            description=" ".join(filter(None, [
                "Monatliches Treffen der Münchner Bluesharp-Spieler, zum Mitspielen oder Zuhören.", times])),
        ))
    return events


def _lines(html):
    """The text of each innermost block of the page's content."""
    content = soup(html).select_one("main#imContent")
    blocks = content.find_all(["div", "p"]) if content else []
    lines = (clean_text(b.get_text("")) for b in blocks if not b.find(["div", "p"]))
    return [line for line in lines if line]


def _place(lines):
    """(venue, address, start of the music, "Treffen ab 19 Uhr, Musik ab 20 Uhr.") — None for what is missing."""
    venue = address = start = times = None
    for line in lines:
        if m := _VENUE.fullmatch(line):
            venue = m[1]
        elif venue and not address and _ADDRESS.fullmatch(line):
            address = line
        elif m := _MUSIC.search(line):
            start, times = f"{int(m[1]):02d}:{m[2] or '00'}", line.rstrip(".") + "."
    return venue, address, start, times
