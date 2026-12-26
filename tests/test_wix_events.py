import json

import pytest

from scraper.adapters import wix_events
from scraper.filters import keep

from .conftest import fixture

URL = "https://www.kulturkeller.com/"


def kulturkeller():
    return wix_events.parse(fixture("kulturkeller_home.html"), URL, "concert", "Kulturkeller")


def test_wix_events_fields():
    events = kulturkeller()
    assert [(e.start, e.end, e.title) for e in events] == [
        ("2027-01-15T21:00", "2027-01-15T23:59", "WestEndJam"),
        ("2027-01-30T20:00", "2027-01-30T23:00", "LUMBERJACK special guest BlueS X"),  # given as 19:00 UTC
        ("2027-02-26T21:00", "2027-02-26T23:59", "WestEndJam"),
        ("2027-03-06T20:00", "2027-03-06T23:00", "SWAMP ‚N‘ ROLL AMBASSADORS"),
    ]
    lumberjack = events[1]
    assert lumberjack.url == "https://www.kulturkeller.com/event-details/lumberjack-special-guest-blues-x"
    assert (lumberjack.type, lumberjack.venue) == ("concert", "Kulturkeller")
    assert lumberjack.address == "Westendstraße 76/im Hinterhof, 80339 München"
    assert lumberjack.description == "Handmade Blues und Southern Rock Einlass 19:30 Eintritt frei"


def test_wix_events_blues_filter():
    # the weekly jam is excluded in sources.yaml: one night's blurb lists blues among other styles
    assert [e.title for e in kulturkeller() if keep(e, "blues", ["WestEndJam"])] == [
        "LUMBERJACK special guest BlueS X", "SWAMP ‚N‘ ROLL AMBASSADORS"]


def page(config=None):
    events = [] if config is None else [{"title": "Gig", "slug": "gig", "scheduling": {"config": config}}]
    data = {"appsWarmupData": {"app": {"widget": {"events": {"events": events, "hasMore": False}}}}}
    return f'<script type="application/json" id="wix-warmup-data">{json.dumps(data)}</script>'


def test_wix_events_summer_time_hidden_end_and_open_dates():
    [gig] = wix_events.parse(page({"startDate": "2027-07-10T18:00:00.000Z", "endDate": "2027-07-10T21:00:00.000Z",
                                   "timeZoneId": "Europe/Berlin", "endDateHidden": True}), URL)
    assert (gig.start, gig.end, gig.venue, gig.address) == ("2027-07-10T20:00", None, None, None)
    assert wix_events.parse(page({"scheduleTbd": True}), URL) == []


def test_wix_events_empty_programme_is_not_a_changed_page():
    assert wix_events.parse(page(), URL) == []
    with pytest.raises(RuntimeError):
        wix_events.parse("<p>new site</p>", URL)
