from datetime import date

from scraper.adapters import swingandthecity
from scraper.filters import keep

from .conftest import fixture

HOME = "https://www.swingandthecity.com/"
TODAY = date(2026, 12, 18)  # fixture captured on this day
STUDIO = ("Vijnana Yoga Studio", "Orleansstraße 45a, 81667 München")


def events(html=None):
    return swingandthecity.parse(html or fixture("swingandthecity_home.html"), HOME, TODAY, *STUDIO)


def test_swingandthecity_front_page_cards():
    evs = events()
    # 12 cards; "Donnerstag, xx. Januar" (Blues Verschwörung) has no date yet
    assert len(evs) == 11
    assert "Blues Verschwörung" not in {e.title for e in evs}

    ws = evs[0]
    assert (ws.title, ws.start, ws.end, ws.type) == \
        ("Lindy Hop 1 Workshop", "2027-01-10T13:00", "2027-01-10T16:00", "workshop")
    assert ws.url == HOME + "produkt/lindy-hop-1-einsteiger-workshop/"
    assert (ws.venue, ws.address) == STUDIO
    assert ws.description == "13:00-16:00 Uhr: Lindy Hop 1 Einsteiger, 6-Count"

    refresh = evs[1]  # "16:00-19.00 Uhr" — a dot in the end time
    assert (refresh.start, refresh.end) == ("2027-01-10T16:00", "2027-01-10T19:00")

    burlesque = next(e for e in evs if e.title == "Burlesque Workshop")  # "Sonntag, 17. Januar", no year
    assert burlesque.start == "2027-01-17T10:30" and burlesque.url == "https://www.instagram.com/teasetastics"

    waltz = next(e for e in evs if e.title == "Waltz Week Vienna")  # "18.-24. Januar 2027"
    assert (waltz.start, waltz.end, waltz.type) == ("2027-01-18", "2027-01-24", "workshop")
    assert waltz.url.startswith("https://www.wetravel.com/")
    assert waltz.venue is None  # a "Save the Dates!" special, not at the studio

    party = next(e for e in evs if e.title.startswith("Flüsterparty"))  # button href is a bare e-mail address
    assert (party.start, party.type, party.url) == ("2027-02-20", "social", HOME)  # blurb names a Schnupperkurs


def test_swingandthecity_dated_blues_night():
    html = fixture("swingandthecity_home.html").replace("Donnerstag, xx. Januar", "Donnerstag, 21. Januar")
    evs = events(html)
    night = next(e for e in evs if e.title == "Blues Verschwörung")
    # "Kongressbar 20:30-1:00 Uhr": venue in front of the time, ends after midnight
    assert (night.start, night.end) == ("2027-01-21T20:30", "2027-01-22T01:00")
    assert (night.venue, night.address) == ("Kongress Bar", "Theresienhöhe 15, 80339 München")
    assert night.type == "social"  # "Einfach vorbeikommen", no booking
    assert [e.title for e in evs if keep(e, "blues_title")] == ["Blues Verschwörung"]


def test_swingandthecity_lindy_workshops_are_filtered_out():
    assert not [e for e in events() if keep(e, "blues_title")]
