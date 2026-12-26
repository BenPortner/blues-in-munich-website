"""Wix Events — sites built with Wix whose programme is the Events widget (e.g. the Kulturkeller).

The page embeds what the widget shows as JSON, in <script id="wix-warmup-data">:
  appsWarmupData.<app id>.<widget id>.events = {"events": [...], "hasMore": true}
Each event: title, description, slug (page: /event-details/<slug>), location {name, address},
scheduling.config {startDate, endDate (UTC), timeZoneId, scheduleTbd, endDateHidden}.
Only the widget's first page is embedded (18 events, about ten weeks at the Kulturkeller); the rest sits behind
"Mehr laden", an API that wants a session token. The daily run picks those up as they move forward.

params.page_url: the page with the widget (default: the source's url).
params.venue: name to show instead of the location's own.
"""
from __future__ import annotations

import json
from datetime import datetime
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

from ..models import Event, clean_text, guess_type
from ..registry import adapter
from ._html import soup


@adapter("wix_events", allow_empty=True)  # a programme can run empty; a page without the widget raises
def scrape(source, ctx):
    params = source.get("params", {})
    page = params.get("page_url", source["url"])
    return parse(ctx.http.text(page), page, source.get("default_type", "concert"), params.get("venue"))


def parse(html, base_url, default_type="concert", venue=None):
    events, seen = [], set()
    for item in _widget_events(html):
        when = item["scheduling"]["config"]
        title = clean_text(item["title"])
        if not title or item["slug"] in seen or when.get("scheduleTbd") or not when.get("startDate"):
            continue
        seen.add(item["slug"])
        zone = ZoneInfo(when.get("timeZoneId") or "Europe/Berlin")
        end = None if when.get("endDateHidden") else when.get("endDate")
        location = item.get("location") or {}
        events.append(Event(
            title=title,
            type=guess_type(title, default_type),
            start=_local(when["startDate"], zone),
            end=_local(end, zone) if end else None,
            url=urljoin(base_url, f"/event-details/{item['slug']}"),
            venue=venue or location.get("name"),
            address=(location.get("address") or "").removesuffix(", Deutschland") or None,
            description=clean_text(item.get("description")),
        ))
    return events


def _widget_events(html: str) -> list[dict]:
    """The events of every Events widget on the page."""
    script = soup(html).find("script", id="wix-warmup-data")
    apps = json.loads(script.string).get("appsWarmupData", {}) if script else {}
    lists = [widget["events"]["events"] for app in apps.values() if isinstance(app, dict)
             for widget in app.values() if isinstance(widget, dict)
             and isinstance(widget.get("events"), dict) and "events" in widget["events"]]
    if not lists:
        raise RuntimeError("no Wix Events widget in the page's data — page layout may have changed")
    return [event for events in lists for event in events]


def _local(utc: str, zone: ZoneInfo) -> str:
    """'2027-01-30T19:00:00.000Z' -> '2027-01-30T20:00'"""
    return datetime.fromisoformat(utc.replace("Z", "+00:00")).astimezone(zone).strftime("%Y-%m-%dT%H:%M")
