from scraper.adapters import bluesharp_stammtisch

from .conftest import fixture

URL = "https://bluesharp-muenchen.de/termine.html"


def test_bluesharp_stammtisch_dates():
    events = bluesharp_stammtisch.parse(fixture("bluesharp_termine.html"), fixture("bluesharp_home.html"), URL)
    assert [(e.start, e.title) for e in events] == [
        ("2027-01-14T20:00", "Bluesharp Stammtisch mit Boris Ruge"),
        ("2027-02-11T20:00", "Bluesharp Stammtisch mit Chicken Pete"),
        ("2027-03-11T20:00", "Bluesharp Stammtisch mit Saschmo Bibergeil"),
        ("2027-04-15T20:00", "Bluesharp Stammtisch mit Robert Wildfeuer"),
        ("2027-05-13T20:00", "Bluesharp Stammtisch mit Olaf Lenke"),
        ("2027-06-10T20:00", "Bluesharp Stammtisch mit Peter Crow C."),
        ("2027-07-15T20:00", "Bluesharp Stammtisch: Sommerfest mit Bernd Bauer"),
        # "August Sommerpause"
        ("2027-09-23T20:00", "Bluesharp Stammtisch mit Robert Richter"),
        ("2027-10-14T20:00", "Bluesharp Stammtisch mit Landi Landinger"),
        ("2027-11-11T20:00", "Bluesharp Stammtisch mit Marc Tepelmann"),
        ("2027-12-09T20:00", "Bluesharp Stammtisch mit Schorsch Hampel"),
    ]
    first = events[0]
    # place and time come from the home page
    assert (first.venue, first.address) == ("Sportgaststätte Agilolfinger", "Agilolfingerstr. 6, 81543 München")
    assert first.description.endswith("Treffen ab 19 Uhr, Musik ab 20 Uhr.")


def test_bluesharp_stammtisch_without_place_on_the_home_page():
    [event] = bluesharp_stammtisch.parse(
        '<main id="imContent"><div>2027</div><div>14. Januar mit Boris Ruge</div></main>',
        '<main id="imContent"><p>Herzlich Willkommen</p></main>', URL)
    assert (event.start, event.venue, event.address) == ("2027-01-14", None, None)
