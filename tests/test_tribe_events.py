import json

import yaml

from scraper.adapters import tribe_events
from scraper.assemble import ROOT
from scraper.filters import keep

from .conftest import fixture

URL = "https://ackermannbogen-ev.de/programm-alles"
API = "https://ackermannbogen-ev.de/wp-json/tribe/events/v1/events"


def test_tribe_events():
    events = tribe_events.parse(json.loads(fixture("ackermannbogen_events.json")))
    soul = next(e for e in events if e.title == "Be My Guest - Soul Charade")
    assert (soul.start, soul.end, soul.type) == ("2026-10-13T20:00", "2026-10-13T22:00", "concert")
    assert soul.url == "https://ackermannbogen-ev.de/programm/be-my-guest-soul-charade/"
    assert soul.venue == "KreativGarage Studio"
    assert soul.address == "Rosa-Aschenbrenner-Bogen 9 / UG, 80797 München"
    assert soul.description.startswith("Tom Reinbrecht") and soul.description.endswith("27,00€")
    assert "BluesJazz" in soul.tags
    assert any(e.title == "tanzbar – DIE Party im Ackermannbogen" for e in events)


def test_tribe_events_blues_filter():
    events = tribe_events.parse(json.loads(fixture("ackermannbogen_events.json")))
    kept = [e.title for e in events if keep(e, "blues_title")]
    assert kept == ["Be My Guest - Soul Charade"]


def test_tribe_events_scrape(make_ctx):
    ctx = make_ctx({API: "ackermannbogen_events.json"})
    source = {"id": "ackermannbogen", "url": URL, "params": {"categories": ["musik", "musik-gesang"]}}
    events = tribe_events.scrape(source, ctx)
    assert events and ctx.http.calls == [
        (API, {"per_page": 50, "categories": "musik,musik-gesang", "page": 1})]


def test_tribe_events_venue_prefix():
    events = tribe_events.parse(json.loads(fixture("ackermannbogen_events.json")), venue_prefix="Ackermannbogen")
    soul = next(e for e in events if e.title == "Be My Guest - Soul Charade")
    assert soul.venue == "Ackermannbogen – KreativGarage Studio"


def test_tribe_events_fixed_venue():
    events = tribe_events.parse(json.loads(fixture("ackermannbogen_events.json")),
                                fixed_venue="Ackermannbogen", fixed_address="Rosa-Aschenbrenner-Bogen 9, 80797 München")
    assert {(e.venue, e.address) for e in events} == {("Ackermannbogen", "Rosa-Aschenbrenner-Bogen 9, 80797 München")}


def test_schlachthof_excludes_blues_as_a_colour():
    """The real config: sources.yaml's filter and exclude list for the Schlachthof."""
    source = next(s for s in yaml.safe_load((ROOT / "sources.yaml").read_text(encoding="utf-8"))["sources"]
                  if s["id"] == "schlachthof")
    params = source["params"]
    events = tribe_events.parse(json.loads(fixture("schlachthof_events.json")), "concert", None,
                                params["venue"], params["address"])
    kept = [(e.start[:10], e.title) for e in events if keep(e, source["filter"], source["exclude"])]
    assert kept == [
        ("2027-01-07", "SALTBRENNT"),         # "sich vor den Wurzeln des Blues zu verbeugen"
        ("2027-02-09", "Blues Briederchen®"),
        ("2027-03-13", "Edwin Kimmler"),      # "aus dem großen Stilbereich Blues, Boogie Woogie, Soul"
        ("2027-05-29", "Franz Offergeld"),    # "seine Wurzeln im Blues und insbesondere im Prewar Blues"
        ("2027-10-02", "Edwin Kimmler"),
        ("2027-10-06", "Stephan Zinner"),     # the "Großstadtblues" programme
    ]
    # dropped: "soulig-bluesigem Sound", "bearded bluespunk", "mit auch bluesigen Anklängen", and a Johnny
    # Cash tribute naming "Folsom Prison Blues"
    dropped = {e.title for e in events if keep(e, source["filter"]) and not keep(e, source["filter"], source["exclude"])}
    assert dropped == {"ALFONS HASENKNOPF & BAND", "The Black Elephant Band", "Mira Cardui", "Roman Hofbauer"}
    assert {(e.venue, e.address) for e in events} == {("Wirtshaus im Schlachthof", "Zenettistraße 9, 80337 München")}
