import pytest

from scraper.adapters import antons
from scraper.filters import keep

from .conftest import fixture

URL = "http://antons-online.de/veranstaltungen"


def test_antons_events():
    events = antons.parse(fixture("antons_veranstaltungen.html"), URL)
    assert [(e.start, e.title) for e in events] == [
        # 26.12. "Session entfällt" is only a notice
        ("2026-12-31T21:30", "Rudi Kellerer"),
        ("2027-01-16T20:30", "»Sir« Oliver Mally & Peter Schneider"),
        ("2027-01-30T20:30", "Munich Blues Session"),
    ]
    kellerer, mally, session = events
    # the page leaves a div open per event: each blurb must still be its own
    assert kellerer.description == "Live in Concert"
    assert session.description == "Session-Leitung: Axel Seifert Einsteiger willkommen, Eintritt frei!"
    assert mally.description.startswith("Das Blues Duo der Extraklasse!")
    assert (mally.type, mally.venue, mally.address) == ("concert", "Antons", "St.-Martin-Straße 7, 81541 München")
    assert session.type == "concert"
    assert session.url.startswith(URL + "#:~:text=")


def test_antons_blues_filter():
    events = antons.parse(fixture("antons_veranstaltungen.html"), URL)
    assert [e.title for e in events if keep(e, "blues")] == [
        "»Sir« Oliver Mally & Peter Schneider", "Munich Blues Session"]


def test_antons_empty_programme_is_not_a_changed_page():
    assert antons.parse('<ul id="events"></ul>', URL) == []
    with pytest.raises(RuntimeError):
        antons.parse("<p>Wartungsarbeiten</p>", URL)
