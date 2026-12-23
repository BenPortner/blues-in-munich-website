from scraper.adapters import kom_olching
from scraper.filters import keep

from .conftest import fixture

URL = "https://www.kom-olching.de/besucher/veranstaltungskalender"


def test_kom_olching_dates_come_from_the_links():
    events = kom_olching.parse(fixture("kom_veranstaltungskalender.html"), URL)
    # the cards show "Freitag 12. März" without a year; the links carry "12.3.2027, 20:00 Uhr"
    assert [(e.start, e.end, e.title) for e in events] == [
        ("2027-01-17T18:00", "2027-01-17T20:00", "60 JAHRE KREISMUSIKSCHULE FFB: NEUJAHRSKONZERT"),
        ("2027-03-12T20:00", "2027-03-12T22:00", "LUDWIG SEUSS TRIO & ABI WALLENSTEIN"),
        ("2027-04-29T19:30", "2027-04-29T22:00", "KUNSTAUSSTELLUNG: EIN-MAL-ERLEBEN I RITA PLAFKA"),
        ("2027-04-30T20:00", "2027-04-30T22:00", "EDWIN KIMMLER"),
        ("2027-05-01T11:00", "2027-05-01T17:00", "KUNSTAUSSTELLUNG: EIN-MAL-ERLEBEN I RITA PLAFKA"),
    ]  # end times are written "20:00 Uhr &dash; 22:00 Uhr"
    seuss = events[1]
    # the event page without the listing's display parameters
    assert seuss.url == URL + "/detail?ludwig-seuss-trio-abi-wallenstein-737901"
    assert (seuss.venue, seuss.address) == ("KOM Olching", "Hauptstraße 68, 82140 Olching")
    assert seuss.description == "GROOVIN´ THE BLUES"


def test_kom_olching_blues_filter():
    events = kom_olching.parse(fixture("kom_veranstaltungskalender.html"), URL)
    # Edwin Kimmler's card doesn't say blues; his kept Schlachthof gig vouches for it (same_artist_gigs)
    assert [e.title for e in events if keep(e, "blues")] == ["LUDWIG SEUSS TRIO & ABI WALLENSTEIN"]
