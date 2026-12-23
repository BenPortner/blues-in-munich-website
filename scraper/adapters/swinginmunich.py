"""SwinginMunich.de — swing calendar (Lindy Hop, Balboa, Shag, Boogie, Blues).

Relaunched on WordPress with the Events Manager plugin (seen 2026-12-23); the old Drupal calendar
(/de/kalender) now redirects there. The plugin's iCal feed (params.ics_url, /?ical=1) lists every
upcoming event, about half a year ahead, one VEVENT per date, so the generic iCal parser reads it.
The URL of each event is its page on swinginmunich.de.
"""
from __future__ import annotations

from datetime import date

from ..models import Event
from ..registry import adapter
from . import ical

KONGRESSBAR_EVENTS = "https://kongressbar.de/events-live-bands-djs/"


@adapter("swinginmunich")
def scrape(source, ctx):
    params = source.get("params", {})
    return parse(ctx.http.get(params["ics_url"]).content, source.get("default_type", "social"), ctx.today)


def parse(raw: bytes, default_type: str, today: date) -> list[Event]:
    events = ical.parse(raw, default_type, today)
    for event in events:
        event.url = _url_override(event.title) or event.url
    return events


def _url_override(title):
    # Bluesverschwörung has its own page at the venue, which is better than the calendar's.
    return KONGRESSBAR_EVENTS if title.lower().startswith("bluesverschwörung") else None
