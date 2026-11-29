from datetime import date

from scraper.adapters import giesinger_bahnhof
from scraper.filters import keep

from .conftest import fixture

LISTING = "https://giesinger-bahnhof.de/programm/"


def events():
    return giesinger_bahnhof.parse(fixture("giesinger_bahnhof_programm.html"), LISTING, date(2026, 11, 29))


def test_giesinger_bahnhof_programme():
    evs = events()
    assert len(evs) == 144
    show = evs[0]  # a date range: "Mo. 16.11.26 – Di. 22.12.26", "11:00 – 17:00 Uhr"
    assert (show.title, show.start, show.end, show.type) == \
        ("Magie des Augenblicks", "2026-11-16T11:00", "2026-12-22T17:00", "other")
    assert show.tags == ["Ausstellung"] and show.url == LISTING + "magie-des-augenblicks/"
    assert show.venue == "Kulturzentrum Giesinger Bahnhof" and show.address.endswith("81539 München")
    stormy = next(e for e in evs if e.title == "Stormy Wednesday")
    assert (stormy.start, stormy.end, stormy.type) == ("2027-01-20T20:00", None, "concert")
    assert stormy.url == LISTING + "stormy-wednesday-3-2027-01-20/"
    assert stormy.description.startswith("Die akustische offene Blues Session im Giesinger Bahnhof · open session")
    assert stormy.description.endswith("Eintritt: kein Eintritt - freiwillige Spende für Musiker*innen erwünscht")


def test_giesinger_bahnhof_blues_filter():
    kept = [(e.title, e.start) for e in events() if keep(e, "blues")]
    assert kept == [("Stormy Wednesday", "2027-01-20T20:00"), ("Stormy Wednesday", "2027-02-17T20:00")]
