"""Rock That Swing Festival (annual swing dance festival, February) — its dance camp's blues classes,
one event per day.

The English home page (/en/rtsf/rtsf) names the festival dates: "… in Munich from February 4 to
February 8, 2027." (the first such range; a save-the-date for the next edition may follow).
/mobileschedule lists every class of the dance camp as a card:
  div.card.THU.BLUES.ALLLEVELS …   (day and dance as classes)
    span.dayname "THU 11:00 – 12:00", span.dance "Blues All Levels",
    span.classname "Close Embrace", span.teachers "Fabien & Lisa",
    div.class-description, div.class-address (empty until shortly before the festival)
Weekdays are mapped onto the festival's dates; each day's blues classes become one workshop
event from the first class's start to the last one's end, the classes listed in the description.
Between festivals the schedule is empty or last year's (its <title> year differs from the
announced dates), which yields nothing.
params.dance: the dance class on the cards to keep (default BLUES).
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from urllib.parse import urljoin

from ..dates import find_time_range
from ..models import Event, clean_text
from ..registry import adapter
from ._html import soup, text

# The studios are announced shortly before the festival, all within walking distance of the check-in
CHECK_IN = "Check-in: CVJM, Landwehrstr. 13, 80336 München"
WEEKDAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]
_DATES = re.compile(rf"from\s+({'|'.join(MONTHS)})\s+(\d{{1,2}})(?:,\s*(\d{{4}}))?\s+to\s+"
                    rf"({'|'.join(MONTHS)})\s+(\d{{1,2}}),\s*(\d{{4}})", re.I)


@adapter("rockthatswing", allow_empty=True)  # nothing to list between festivals
def scrape(source, ctx):
    # The English home page: our Accept-Language gets the German one ("vom 4. Februar bis …")
    home = ctx.http.text(urljoin(source["url"], "/en/rtsf/rtsf"))
    schedule_url = urljoin(source["url"], "/mobileschedule")
    return parse(home, ctx.http.text(schedule_url), schedule_url, source.get("params", {}).get("dance", "BLUES"))


def festival_days(home_html: str) -> list[date]:
    m = _DATES.search(text(soup(home_html)))
    if not m:
        return []
    m1, d1, y1, m2, d2, y2 = m.groups()
    end = date(int(y2), MONTHS.index(m2.lower()) + 1, int(d2))
    start = date(int(y1 or y2), MONTHS.index(m1.lower()) + 1, int(d1))
    if start > end:  # "from December 30 to January 3, 2027"
        start = start.replace(year=start.year - 1)
    return [start + timedelta(n) for n in range((end - start).days + 1)]


def parse(home_html: str, schedule_html: str, schedule_url: str, dance: str = "BLUES") -> list[Event]:
    days = festival_days(home_html)
    schedule = soup(schedule_html)
    # "Rock That Swing 2027 - Mobile Schedule": after a festival the home page may already
    # announce next year's dates while the schedule still shows the last one's classes
    year = re.search(r"\b(20\d\d)\b", text(schedule.title) if schedule.title else "")
    if not days or not year or int(year[1]) != days[-1].year:
        return []
    by_weekday = {WEEKDAYS[d.weekday()]: d for d in days}
    per_day: dict[date, list[tuple[str, str | None, str]]] = {}
    for card in schedule.select("div.card"):
        classes = card.get("class", [])
        if dance not in classes:
            continue
        when = text(card.select_one(".dayname"))
        day = by_weekday.get(when[:3].upper())
        start, end = find_time_range(when)
        if day is None or start is None:
            continue
        parts = [text(card.select_one(s)) for s in (".dance", ".classname")]
        line = ": ".join(p for p in parts if p)
        teachers = text(card.select_one(".teachers"))
        if teachers:
            line += f" ({teachers})"
        per_day.setdefault(day, []).append((start, end, line))
    events = []
    for day, items in sorted(per_day.items()):
        items.sort()
        last_end = max((e or s) for s, e, _ in items)
        events.append(Event(
            title=f"Rock That Swing Festival: {dance.title()} classes",
            type="workshop",
            start=f"{day.isoformat()}T{items[0][0]}",
            end=f"{day.isoformat()}T{last_end}",
            url=schedule_url,
            venue="Rock That Swing Festival dance camp",
            address=CHECK_IN,
            description=clean_text(" · ".join(
                f"{s}–{e} {line}" if e else f"{s} {line}" for s, e, line in items))
            + " · Dance camp pass required.",
        ))
    return events
