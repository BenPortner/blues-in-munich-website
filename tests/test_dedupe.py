from scraper.__main__ import dedupe, same_event
from scraper.models import Event


def ev(title, start="2026-10-21T20:00", venue="Kulturzentrum Giesinger Bahnhof", **kw):
    return Event(title=title, type=kw.pop("type", "concert"), start=start, venue=venue,
                 id=kw.pop("id", title), **kw)


BAND = "Bernd Bauer Blues Band: Stormy Wednesday"


def test_differently_titled_listings_of_one_session():
    assert same_event(ev(BAND), ev("Session Stormy Wednesday"))
    assert same_event(ev("Stephan Zinner", venue="Schlachthof"),
                      ev("Stephan Zinner – Großstadtblues", venue="Schlachthof – Saal"))
    # apostrophes and a different start time (20:00 vs 20:15) don't make two listings different
    assert same_event(ev("William’s Wetsox", venue="Rheinpfalz Schwabing", start="2026-10-24T20:00"),
                      ev("Williams Wetsox", venue="Rheinpfalz Schwabing", start="2026-10-24T20:15"))
    # no venue on one side: the start time has to match instead
    assert same_event(ev(BAND, venue=None), ev("Session Stormy Wednesday"))
    assert not same_event(ev(BAND, venue=None), ev("Session Stormy Wednesday", start="2026-10-21T21:00"))


def test_one_name_spaced_differently():
    assert same_event(ev("Blue 4 Two", venue="Café Gans am Wasser"), ev("Blue4Two", venue="Gans am Wasser"))


def test_different_events_stay_apart():
    assert not same_event(ev(BAND), ev("Session Stormy Wednesday", start="2026-11-18T20:00"))  # other day
    assert not same_event(ev(BAND), ev("Session Stormy Wednesday", venue="Unterfahrt"))       # other place
    assert not same_event(ev("Louis Ville"), ev("Pete Gavin"))                                # other act
    # titles of nothing but filler say nothing about which event it is
    assert not same_event(ev("Bernd Bauer Blues Band: Live-Konzert"), ev("Blues Session live"))
    # a word that only says what kind of place it is doesn't make two places one
    assert not same_event(ev("Chris Kramer", venue="Backstage Club"), ev("Chris Kramer", venue="Hep Cat Club"))
    assert not same_event(ev("Chris Kramer", venue="Lustspielhaus", address="Occamstraße 8"),
                          ev("Chris Kramer", venue="Fraunhofer Theater", address="Fraunhoferstr. 9"))


def test_one_place_named_differently():
    # MVP and IN München, 2027: the rooms in another order, then a street written out
    a = ev("Devon Allman Blues Summit - Jimmy Hall, Claudette King & Bernard Allison", start="2027-03-27T20:00",
           venue="Ampere / Muffatwerk", address="Zellstr. 4, 81667 München")
    b = ev("Devon Allman Blues Summit feat. Jimmy Hall, Claudette King, Bernard Allison", start="2027-03-27T20:00",
           venue="Muffatwerk / Ampere", address="Zellstraße 4, 81667 München")
    assert same_event(a, b)
    # the hall and its quarter, one listing without a time or an address
    assert same_event(ev("The Robert Cray Band - All Over Again", start="2027-06-15",
                         venue="Technikum (im Werksviertel Mitte)"),
                      ev("The Robert Cray Band", start="2027-06-15T20:00", venue="Werksviertel / Technikum",
                         address="Speicherstraße 26, 81671 München"))
    # another name altogether, but "Straße" and "Str." are one street
    assert same_event(ev("Chris Kramer", venue="Alte Brauerei Stegen", address="Landsberger Straße 78"),
                      ev("Chris Kramer", venue="Groundlift Ammersee Live Studios", address="Landsberger Str. 78"))


def test_generic_series_listing_yields_to_the_specific_one():
    series = ev("Inninger Bluestage 2026", id="a", venue="Groundlift Ammersee Live Studios",
                address="Landsberger Straße 57, 82266 Stegen/Inning am Ammersee", start="2026-10-17T19:30")
    night = ev("Inninger Bluestage 2026: Chris Kramer + Al Jones Band", id="b", venue="Alte Brauerei Stegen",
               address="Landsberger Straße 57, 82266 Inning am Ammersee", start="2026-10-17T19:30",
               end="2026-10-17T23:00")
    assert [e.id for e in dedupe([series, night])] == ["b"]
    assert [e.id for e in dedupe([night, series])] == ["b"]


def test_dedupe_keeps_first_source_and_fills_gaps():
    band = ev(BAND, id="a", description="Akustische offene Blues Session, Eintritt frei")
    listing = ev("Session Stormy Wednesday", id="b", end="2026-10-21T22:30", address="Giesinger Bahnhofplatz 1",
                 description="Long magazine blurb")
    other = ev("Louis Ville", id="c", venue="Glockenbachwerkstatt")
    result = dedupe([band, listing, other])
    assert [e.id for e in result] == ["a", "c"]
    kept = result[0]
    assert kept.title == BAND
    assert kept.end == "2026-10-21T22:30" and kept.address == "Giesinger Bahnhofplatz 1"  # taken over
    assert kept.description == "Akustische offene Blues Session, Eintritt frei"          # not overwritten


def test_same_event_ignores_guests():
    a = Event(title="30. Münchner Bluesnacht - mit Zither Manä und Gäste", type="concert", start="2026-11-20T20:00",
              venue="Schlachthof - Saal")
    b = Event(title="30. Münchner Bluesnacht mit Zither Manä, Abi Wallenstein, Ludwig Seuss & Band", type="concert",
              start="2026-11-20T20:00", venue="Schlachthof – Saal")
    assert same_event(a, b)


def test_classes_at_other_times_are_other_classes():
    solo = ev("Solo Blues · alle Level ab 28.10.", start="2026-10-21T17:30", type="class")
    blues = ev("Blues · alle Level", start="2026-10-21T18:45", type="class")
    assert not same_event(solo, blues)
    assert [e.title for e in dedupe([solo, blues])] == [solo.title, blues.title]
    # concerts still match across sources that give different times
    assert same_event(ev(BAND), ev("Session Stormy Wednesday", start="2026-10-21T20:30"))
