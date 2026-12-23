from datetime import date

from scraper.adapters import hofspielhaus
from scraper.filters import file_type, keep

from .conftest import fixture

URL = "https://www.hofspielhaus.de/spielplan/"
TODAY = date(2026, 12, 23)  # the fixture was saved on this day


def test_hofspielhaus_rows():
    events = hofspielhaus.parse(fixture("hofspielhaus_spielplan.html"), URL, TODAY)
    assert [(e.start, e.title) for e in events] == [
        ("2026-12-23T20:00", "Beatles go Christmas"),
        ("2026-12-25T20:00", "Und morgen kommt der Hartmann"),  # "Weihnachtsshow" note in the date cell
        ("2026-12-26T20:00", "Loriots dramatische Werke"),
        ("2026-12-30T20:00", "DER KONTRABASS"),
        ("2027-01-27T20:00", "Christian Christl – Bayoogie Masters"),
    ]
    christl = events[-1]
    assert christl.url == "https://www.hofspielhaus.de/stuecke/christian-christl-bayoogie-masters/"
    assert (christl.venue, christl.address) == ("Hofspielhaus", "Falkenturmstraße 8, 80331 München")
    assert christl.description == "Bayoogie Masters – die Meister aus Blues und Boogie Woogie"  # the subtitle
    assert events[3].venue == "Hofspielhaus – Loft"
    # the production's kind is a category: cabaret is not filed as a concert
    assert events[1].categories == ["Musikkabarett"]
    assert file_type(events[1], ["Konzert"]) == "other"
    assert file_type(christl, ["Konzert"]) == "concert"  # no kind given


def test_hofspielhaus_blues_filter():
    events = hofspielhaus.parse(fixture("hofspielhaus_spielplan.html"), URL, TODAY)
    assert [e.title for e in events if keep(e, "blues")] == ["Christian Christl – Bayoogie Masters"]
