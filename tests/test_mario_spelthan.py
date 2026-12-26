from scraper.adapters import mario_spelthan

from .conftest import fixture

URL = "https://marios-music.de/auftritte/"


def parse(**params):
    return mario_spelthan.parse(fixture("mario_spelthan_auftritte.html"), URL, **params)


def test_mario_spelthan_gigs():
    events = parse()
    assert [(e.start, e.title, e.venue) for e in events] == [
        ("2027-01-01T14:00", "Blue4Two", "Gans am Wasser"),
        ("2027-01-13T19:00", "The Ramblers", "Kleines Theater Haar"),
        ("2027-02-19", "The Ramblers", "Kultcafe Gilching"),  # no time given
        ("2027-04-28", "The Ramblers", "Glockenbachwerkstatt"),
        ("2027-05-22", "The Ramblers", "Central Café"),
        ("2027-07-01T19:00", "The Bootleg Twins featuring Reinhard Soll", "Alte Utting"),
        ("2027-07-31", "The Ramblers", "Schloß Buchenau"),
    ]
    gans, haar, _, glocke = events[:4]
    assert (gans.end, haar.end) == ("2027-01-01T16:00", None)
    assert haar.address == "Casinostr. 6, 85540 Haar"
    assert haar.url == URL
    # an extra line between venue and address is a note
    assert (glocke.address, glocke.description) == (
        "Blumenstr. 7, 80331 München", "Fish and Blues · Mit Mario Spelthan")


def test_mario_spelthan_params():
    events = parse(only_postcodes=r"8[0-6]\d{3}", postcodes={"Fürstenfeldbruck": 82256}, skip_venues=["Kultcafe"])
    found = {e.venue: e.address for e in events}
    assert "Schloß Buchenau" not in found and "Kultcafe Gilching" not in found
    assert found["Central Café"] == "Augsburger Str. 12, 82256 Fürstenfeldbruck"
    assert found["Gans am Wasser"] == "Mollsee im Westpark, 81373 München"
