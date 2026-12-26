"""IN München (city magazine) — event listings from its WordPress REST API.

/wp-json/wp/v2/in-event-listing?search=blues returns every listing that mentions
blues anywhere (~170, almost all upcoming; past listings drop out). Each has:
  _embedded.wp:term  event_genre names, e.g. "Blues", "Bluesrock", "Folk-Pop"
  content            since 2026-11-12:
                     '<p class="event-legacy-when"><strong>Dienstag, 04.05.2027, 20:00<span>–</span>
                     <span> bis </span>23:00 Uhr</strong>…' (only the last time says "Uhr"), then
                     '<p class="event-legacy-where"><strong>Venue / Room</strong>, Street 1, 80331 München'
                     before: "<strong>Freitag, 16.10.2026<br>19:30 Uhr – 23:00 Uhr</strong>"
                     or "Samstag, 24.10.2026 20:00 Uhr bis Sonntag, 25.10.2026 02:00 Uhr",
                     then "<p><strong>Venue</strong> / <strong>Room</strong>, Street 1, 80331 München<br>…"
The search reads only the title and text, not the genres: "Cardinal Black" (genre "Rock und Blues", 05/2027) never
says blues. So a second query asks for the listings of every genre with blues in its name (/event_genre?search=blues,
~40 of them, from "Bluesrock" to "Akustische Blues Session"); ~40 listings, nearly all of them known from the search.
Genres become tags, so `filter: blues_title` keeps listings whose title or genre
says blues and drops ones that only mention it in the description.
Listings saying "Aktuell keine Termine" (no dates) are skipped.
  _embedded.wp:term  also event_category names, e.g. "Konzerte", "Theater", "Kabarett / Comedy";
                     sub-categories ("Festivals") come with their parent ("Konzerte")

Categories are only recorded here; when events.json is built, the source's `concert_categories`
decide which listings are concerts (the others, e.g. musical cabaret, become "other").

params.max_pages: pages of 100 listings to read per query (default 3).
"""
from __future__ import annotations

import html
import json
import re
from urllib.parse import urljoin

from ..models import Event, clean_text, guess_type
from ..registry import adapter
from ._html import soup, text

PER_PAGE = 100
_DATE = re.compile(r"(\d{2})\.(\d{2})\.(\d{4})")
_TIME = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")


@adapter("inmuenchen")
def scrape(source, ctx):
    api = urljoin(source["url"], "/wp-json/wp/v2/")
    params = source.get("params", {})
    search, max_pages = params.get("search", "blues"), params.get("max_pages", 3)
    items = _listings(ctx, api, {"search": search}, max_pages)
    genres = json.loads(ctx.http.text(api + "event_genre", {
        "search": search, "per_page": PER_PAGE, "_fields": "id"}))
    if genres:  # an empty list of ids would match every listing
        ids = ",".join(str(g["id"]) for g in genres)
        items += _listings(ctx, api, {"event_genre": ids}, max_pages)
    unique = {item["link"]: item for item in items}
    return parse(list(unique.values()), source.get("default_type", "concert"))


def _listings(ctx, api: str, query: dict, max_pages: int) -> list[dict]:
    items = []
    for page in range(1, max_pages + 1):
        batch = json.loads(ctx.http.text(api + "in-event-listing", {
            **query,
            "per_page": PER_PAGE,
            "page": page,
            "_embed": "wp:term",
            "_fields": "id,link,title,content,excerpt,_links,_embedded",
        }))
        items.extend(batch)
        if len(batch) < PER_PAGE:
            break
    return items


def parse(items: list[dict], default_type: str = "concert") -> list[Event]:
    events = []
    for item in items:
        page = soup(item["content"]["rendered"])
        when = page.select_one(".event-legacy-when strong") or page.find("strong")
        start, end = _when(when.get_text(" ") if when else "")
        if not start:
            continue
        title = clean_text(html.unescape(item["title"]["rendered"]))
        venue, address = _place(page.select_one("p.event-legacy-where") or page.find("p"))
        events.append(Event(
            title=title,
            type=guess_type(title, default_type),
            start=start,
            end=end,
            url=item["link"],
            venue=venue,
            address=address,
            description=text(soup(item.get("excerpt", {}).get("rendered", ""))),
            tags=_terms(item, "event_genre"),
            categories=_terms(item, "event_category"),
        ))
    return events


def _terms(item: dict, taxonomy: str) -> list[str]:
    return [t["name"] for group in item.get("_embedded", {}).get("wp:term", [])
            for t in group if t["taxonomy"] == taxonomy]


def _when(header: str) -> tuple[str | None, str | None]:
    """'Fr, 16.10.2026 19:30 Uhr – 23:00 Uhr' / '… 20:00 Uhr bis So, 25.10.2026 02:00 Uhr' -> ISO start, end."""
    days = [f"{y}-{m}-{d}" for d, m, y in _DATE.findall(header)]
    times = [f"{int(h):02d}:{mi}" for h, mi in _TIME.findall(header)]
    if not days:
        return None, None
    start = f"{days[0]}T{times[0]}" if times else days[0]
    end_day = days[1] if len(days) > 1 else days[0]
    end = f"{end_day}T{times[1]}" if len(times) > 1 else (end_day if len(days) > 1 else None)
    return start, end


def _place(par) -> tuple[str | None, str | None]:
    """'<strong>Muffatwerk</strong> / <strong>Muffathalle</strong>, Zellstr. 4, 81667 München<br>…'
    or '<strong>Muffatwerk / Muffathalle</strong>, …'"""
    if par is None or not par.find("strong"):
        return None, None
    names = [n.strip() for s in par.find_all("strong") for n in text(s).split(" / ")]
    # "Deutsches Theater / Deutsches Theater Silbersaal" -> just the room
    venue = names[-1] if len(names) == 2 and names[1].startswith(names[0]) else " / ".join(names)
    line = []
    for node in par.children:
        if getattr(node, "name", None) == "br":
            break
        line.append(node.get_text(" ") if hasattr(node, "get_text") else str(node))
    rest = clean_text(" ".join(line)).split(",")[1:]
    address = ", ".join(p.strip() for p in rest if p.strip())
    return venue, address or None
