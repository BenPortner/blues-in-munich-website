from datetime import date

from scraper.adapters import minnathiel
from scraper.filters import keep

from .conftest import fixture

LISTING = "https://minnathiel.de/programm/"


def summer():
    return minnathiel.parse(fixture("minnathiel_programm_2026-05.html"), LISTING, date(2026, 5, 15))


def test_minnathiel_summer_programme():
    events = summer()
    assert len(events) == 16  # the cookie banner's <details> are not events
    first = events[0]
    assert (first.title, first.start, first.end, first.type) == \
        ("Open Air Konzert mit Pier", "2026-05-02T20:00", None, "concert")
    assert first.venue == "Minna Thiel" and "80333 München" in first.address
    assert first.description.startswith("Pier kehren")
    paint = next(e for e in events if e.title == "Sip & Paint")
    assert (paint.start, paint.end) == ("2026-05-26T19:00", "2026-05-26T21:00")  # "19-21 Uhr"
    fest = next(e for e in events if e.title.startswith("Minna Thiel Sommerfest"))
    assert (fest.start, fest.end) == ("2026-06-07T14:00", "2026-06-07T20:00")  # "14 – 20 Uhr"
    claire = next(e for e in events if "Claire Jul" in e.title)
    assert claire.url == LISTING + "#:~:text=Schienenbuskonzert%20mit%20Claire%20Jul%20%26%20Kamel%20Miadi"


def test_minnathiel_blues_filter():
    kept = [e.title for e in summer() if keep(e, "blues")]
    assert kept == ["Schienenbuskonzert mit Claire Jul & Kamel Miadi"]  # "Soul und Blues" in the blurb


def test_minnathiel_winter_programme():
    events = minnathiel.parse(fixture("minnathiel_programm_2026-11.html"), LISTING, date(2026, 11, 27))
    assert [(e.title, e.start, e.end) for e in events] == [
        ("Pub Quiz Night – Movie Edition (bereits ausgebucht)", "2026-11-26T19:30", "2026-11-26T22:00"),
        ("Musik Quiz Night", "2026-12-03T19:30", "2026-12-03T22:00"),
    ]
    assert not any(keep(e, "blues") for e in events)
