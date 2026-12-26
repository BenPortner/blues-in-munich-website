import json
from datetime import date

from scraper.adapters import (boogie_baeren, glockenbachwerkstatt, ical, inmuenchen, jsonld, mfgigcal,
                              rheinpfalz_schwabing, swinginmunich, ticketmaster, unterfahrt, vintage_club)
from scraper.filters import keep

from .conftest import TODAY, fixture

VC = "https://www.vintage-club.de/"


def blues(events, mode="blues"):
    return [e for e in events if keep(e, mode)]


# --- Vintage Club ------------------------------------------------------------

def test_vintage_club_timetable_finds_blues_courses():
    events = vintage_club.parse_timetable(fixture("vc_classes.html"), VC + "classes.aspx", TODAY)
    assert len(events) > 80  # the whole grid is parsed
    found = {e.title: e for e in blues(events)}
    assert set(found) == {"California Blues · alle Level", "Blues · alle Level"}

    course = found["Blues · alle Level"]
    assert course.type == "class"
    assert course.dates == ["2026-10-21", "2026-10-28", "2026-11-04", "2026-11-11"]
    assert course.start == "2026-10-21T18:45" and course.end == "2026-10-21T19:45"
    assert course.recurrence == "Wednesdays 18:45–19:45"
    assert course.venue == "Vintage Club (VC Studio 2)"
    assert course.description.startswith("Keine Vorkenntnisse")  # Blues Explorers text


def test_vintage_club_timetable_dates_below_undated_heading():
    # "4-Wochen-Kursprogramm Dez/Jan": the weeks are in the paragraph under the h2, across New Year
    html = fixture("vc_classes_undated_heading.html")
    events = vintage_club.parse_timetable(html, VC + "classes.aspx", date(2026, 12, 18))
    found = {e.title: e for e in blues(events)}
    assert set(found) == {"Solo Blues · alle Level", "Blues · alle Level"}
    course = found["Blues · alle Level"]
    assert course.dates == ["2026-12-16", "2027-01-06", "2027-01-13", "2027-01-20"]
    assert course.recurrence == "Wednesdays 18:45–19:45"


def test_vintage_club_course_starting_mid_block():
    days = [date(2026, 10, 21), date(2026, 10, 28), date(2026, 11, 4)]
    assert vintage_club._from_note("alle Level ab 28.10.", days) == days[1:]
    assert vintage_club._from_note("alle Level", days) == days
    assert vintage_club._from_note("ab Aufsteiger", days) == days
    # another course takes over the slot: not a late start
    assert vintage_club._from_note("ab 28.10.2026: **Electro Swing alle Level", days) == days


def test_vintage_club_timetable_registration_marker():
    events = vintage_club.parse_timetable(fixture("vc_classes.html"), VC + "classes.aspx", TODAY)
    shag = next(e for e in events if e.title.startswith("Shag 1"))
    assert not shag.title.startswith("*")
    assert vintage_club.REGISTRATION_NOTE in shag.description


def test_vintage_club_event_blocks():
    events = vintage_club.parse_event_blocks(fixture("vc_workshops.html"), VC + "workshops.aspx", "workshop", TODAY)
    by_title = {e.title: e for e in events}
    git_up = next(e for t, e in by_title.items() if "GIT UP" in t)
    assert (git_up.start, git_up.end, git_up.type) == ("2026-10-18T13:00", "2026-10-18T14:30", "workshop")
    weekend = by_title["Workshop-Weekend mit Nicholas (USA) & Tere (ESP)"]
    assert (weekend.start[:10], weekend.end[:10], weekend.type) == ("2026-10-31", "2026-11-01", "workshop")
    # The dance-style glossary further down mentions blues; it must not leak into blocks
    assert blues(events) == []


def test_vintage_club_record_hop_rnb_is_filtered():
    events = vintage_club.parse_event_blocks(fixture("vc_parties.html"), VC + "parties.aspx", "social", TODAY)
    assert any("Record Hop" in e.title for e in events)
    assert blues(events) == []


def test_vintage_club_scrape_dedupes_repeated_specials(make_ctx):
    ctx = make_ctx({
        VC + "classes.aspx": "vc_classes.html",
        VC + "workshops.aspx": "vc_workshops.html",
        VC + "parties.aspx": "vc_parties.html",
        VC + "index.aspx": "vc_index.html",
    })
    events = vintage_club.scrape({"id": "vc", "url": VC}, ctx)
    keys = [(e.title, e.start[:10]) for e in events if e.type != "class"]
    assert len(keys) == len(set(keys))


# --- Boogie-Bären -------------------------------------------------------------

def test_boogie_baeren_calendar():
    events = boogie_baeren.parse(fixture("bb_kalender.html"), "https://www.boogie-baeren.de/kalender", TODAY)
    assert len(events) == 8
    workshop = next(e for e in events if "Halb-Akro" in e.title)
    assert workshop.type == "workshop"
    assert (workshop.start, workshop.end) == ("2026-10-17T10:00", "2026-10-17T16:00")
    assert workshop.url == "https://www.boogie-baeren.de/eventleser/Halb-Akro_Highlight-Figuren_17102026"
    multi = next(e for e in events if "MoosQuitos" in e.title)
    assert (multi.start, multi.end, multi.venue) == ("2026-10-17", "2026-10-18", None)


def test_boogie_baeren_pagination(make_ctx):
    ctx = make_ctx({
        "https://www.boogie-baeren.de/kalender": "bb_kalender.html",
        "https://www.boogie-baeren.de/training": "bb_training.html",
    })
    events = boogie_baeren.scrape({"id": "bb", "url": "https://www.boogie-baeren.de/", "params": {"max_pages": 2}}, ctx)
    assert ctx.http.calls[1] == ("https://www.boogie-baeren.de/kalender", {"page_e142": 2})
    assert ctx.http.calls[-1] == ("https://www.boogie-baeren.de/training", None)
    assert any(e.title == "Blues Open Level" for e in events)


def test_boogie_baeren_training_finds_blues_class():
    events = boogie_baeren.parse_training(fixture("bb_training.html"), "https://www.boogie-baeren.de/training", TODAY)
    assert len(events) > 50  # the whole grid of both cycles is parsed
    assert not any("Workshop" in e.title or "Clubabend" in e.title for e in events)  # in the calendar
    [course] = blues(events)
    assert (course.title, course.type) == ("Blues Open Level", "class")
    assert course.recurrence == "Tuesdays 20:45–22:15"
    assert (course.start, course.end) == ("2026-09-15T20:45", "2026-09-15T22:15")
    assert course.dates[0] == "2026-09-15" and course.dates[-1] == "2026-10-27" and len(course.dates) == 7
    assert course.venue == "Boogie-Bären Vereinsheim (Obergeschoss)"
    assert course.description.startswith("Teachers: Denise & Marcin.")


def test_boogie_baeren_training_skips_holidays_and_cancellations():
    events = boogie_baeren.parse_training(fixture("bb_training.html"), "https://www.boogie-baeren.de/training", TODAY)
    sunday = next(e for e in events if e.recurrence.startswith("Sundays") and e.dates[0] > "2026-09-14")
    assert "2026-11-01" not in sunday.dates  # Allerheiligen
    summer_friday = next(e for e in events if e.recurrence.startswith("Fridays 19:00") and e.dates[0] < "2026-09-14")
    assert "2026-09-11" not in summer_friday.dates  # "entfällt am 11.09."
    spanning = next(e for e in events if e.title == "Boogie Passion" and e.recurrence.startswith("Mondays"))
    assert spanning.recurrence == "Mondays 18:00–20:30"  # two slots, "Ab 18:00 Uhr"


# --- SwinginMunich.de (swing calendar) ---------------------------------------

def test_swinginmunich_feed_keeps_only_blues():
    events = swinginmunich.parse(fixture("sim_events.ics").encode(), "social", TODAY)
    assert len(events) == 5

    kept = blues(events)
    assert [(e.title, e.start, e.end) for e in kept] == [
        ("Bluesverschwörung Nr. 151", "2027-01-21T20:30", "2027-01-22T01:00")]
    jam = kept[0]
    assert (jam.type, jam.venue, jam.address) == ("social", "Kongress Bar", "Theresienhöhe 15, München, 80339")
    assert jam.url == "https://kongressbar.de/events-live-bands-djs/"  # the venue's page, not the calendar's
    assert jam.tags == ["DJ:ane", "Kostenlos", "Social Dance"]
    # Events Manager HTML-escapes its text
    assert "Rhythm & Blues" in jam.description
    gig = next(e for e in events if e.title.startswith("Martha Miller"))
    assert gig.title == "Martha Miller & The Jitterbugs (Live) // Tag der offenen Türe"
    assert gig.url == "https://swinginmunich.de/?event=martha-miller-the-jitterbugs-live-tag-der-offenen-tuere"
    assert "&nbsp;" not in gig.description
    # The weekly Record Hop lists "Rhythm'n'Blues" in its description; that is not blues dancing
    record_hop = next(e for e in events if e.title == "Fifties Record Hop")
    assert "Rhythm'n'Blues" in record_hop.description


# --- Venues & bands -----------------------------------------------------------

def test_unterfahrt_uses_local_time_and_detail_links():
    events = unterfahrt.parse(fixture("uf_programm.html"), "https://www.unterfahrt.de/programm.php")
    assert len(events) == 24
    first = events[0]
    assert first.title == "FABLES OF MINGUS"
    assert first.start == "2026-11-02T20:30"  # page says "MO•02•11•2026, 20••30"
    assert first.url.startswith("https://www.unterfahrt.de/programm-detail.php?dateID=")
    assert "#" not in first.url
    # November's jazz gigs only mention blues in passing: kept in loose mode, dropped in title mode
    assert {e.title for e in blues(events, "blues")} == {"FABLES OF MINGUS", "KAT EATON", "BOBBY SPARKS II"}
    assert blues(events, "blues_title") == []


def test_glockenbachwerkstatt_fishnblues():
    events = glockenbachwerkstatt.parse(fixture("gbw_fnb.html"), "https://www.glockenbachwerkstatt.de/veranstaltungen/", TODAY)
    assert len(events) == 8
    first = events[0]
    assert (first.title, first.start, first.type) == ("Louis Ville", "2026-10-21T20:30", "concert")
    assert first.url == "https://www.glockenbachwerkstatt.de/events/fishnblues-louis-ville1026/"
    assert "Fish'n Blues" in first.tags
    assert events[-1].start.startswith("2026-12-09")


def test_mfgigcal_band_dates_with_city_filter(make_ctx):
    url = "https://berndbauerbluesband.de/termine/"
    events = mfgigcal.parse(fixture("bbbb.html"), url)
    stormy = events[0]
    assert (stormy.title, stormy.start, stormy.venue) == (
        "Stormy Wednesday", "2026-10-21T20:00", "Kulturzentrum Giesinger Bahnhof")
    assert "81539" in stormy.address
    assert "offene Blues Session" in stormy.description

    ctx = make_ctx({url: "bbbb.html"})
    kept = mfgigcal.scrape({"id": "b", "url": url, "params": {"only_city": "Augsburg"}}, ctx)
    assert kept == []


# --- Generic adapters ---------------------------------------------------------

def test_ticketmaster_parse():
    data = {"_embedded": {"events": [{
        "name": "Joe Bonamassa", "url": "https://tm.example/e/1",
        "dates": {"start": {"localDate": "2027-03-01", "localTime": "20:00:00"}},
        "classifications": [{"genre": {"name": "Blues"}, "subGenre": {"name": "Undefined"}}],
        "_embedded": {"venues": [{"name": "Olympiahalle", "postalCode": "80809",
                                  "city": {"name": "München"}, "address": {"line1": "Spiridon-Louis-Ring 21"}}]},
    }]}}
    [e] = ticketmaster.parse(data)
    assert (e.title, e.start, e.venue, e.tags) == ("Joe Bonamassa", "2027-03-01T20:00", "Olympiahalle", ["Blues"])
    assert e.address == "Spiridon-Louis-Ring 21, 80809 München"


def test_ticketmaster_skips_without_key(make_ctx, monkeypatch):
    import pytest
    from scraper.registry import SkipSource
    monkeypatch.delenv("TICKETMASTER_API_KEY", raising=False)
    with pytest.raises(SkipSource):
        ticketmaster.scrape({"id": "tm", "url": "x"}, make_ctx())


def test_geohash_munich():
    assert ticketmaster.geohash(48.1372, 11.5755, 5) == "u281z"


def test_inmuenchen_parses_dates_venue_and_genres():
    events = {e.title: e for e in inmuenchen.parse(json.loads(fixture("inm_events.json")))}
    assert "Uferlos Festival" not in events  # "Aktuell keine Termine"
    karp = events["Inninger Bluestage 2026: Peter Karp Band + Ana Popovic"]
    assert (karp.start, karp.end, karp.tags) == ("2026-10-16T19:30", "2026-10-16T23:00", ["Blues"])
    assert (karp.venue, karp.address) == ("Alte Brauerei Stegen", "Landsberger Straße 57, 82266 Inning am Ammersee")
    night = events["Neuhauser Musiknacht"]
    assert (night.start, night.end, night.address) == ("2026-10-24T20:00", "2026-10-25T02:00", "80634 München")
    montack = events["Montack & The Ultimate Silverbeet"]
    assert (montack.venue, montack.end) == ("Drehleier – Szenerie", None)


def test_inmuenchen_parses_legacy_head_markup():
    """Markup since 2026-11-12: only the end time says "Uhr", the venue line is the second <p>."""
    events = {e.title: e for e in inmuenchen.parse(json.loads(fixture("inm_events_legacy_head.json")))}
    krissy = events["Krissy Matthews"]
    assert (krissy.start, krissy.end) == ("2027-05-04T20:00", "2027-05-04T23:00")
    assert (krissy.venue, krissy.address) == ("Backstage Halle", "Reitknechtstraße 6, 80639 München")
    zinner = events["Stephan Zinner"]
    assert (zinner.start, zinner.end, zinner.venue) == ("2026-12-01T20:00", None, "Schlachthof")


def test_inmuenchen_keeps_blues_genre_or_title_only():
    kept = [e.title for e in inmuenchen.parse(json.loads(fixture("inm_events.json"))) if keep(e, "blues_title")]
    assert kept == ["Inninger Bluestage 2026: Peter Karp Band + Ana Popovic", "Montack & The Ultimate Silverbeet"]


def test_inmuenchen_records_categories():
    events = {e.title: e for e in inmuenchen.parse(json.loads(fixture("inm_events.json")))}
    assert events["Inninger Bluestage 2026: Peter Karp Band + Ana Popovic"].categories == ["Konzerte"]
    assert events["Neuhauser Musiknacht"].categories == ["Festivals", "Konzerte"]


class InMuenchenApi:
    """Answers the text search, the genre lookup and the listings by genre."""

    def __init__(self, genres):
        self.genres, self.calls = genres, []

    def text(self, url, params=None, delay=None):
        self.calls.append((url.rsplit("/", 1)[-1], params))
        if url.endswith("/event_genre"):
            return json.dumps([{"id": g} for g in self.genres])
        found = json.loads(fixture("inm_events.json"))
        if "event_genre" in params:  # one listing the search has too, one it misses
            found = [e for e in found if "Peter Karp" in e["title"]["rendered"]]
            found += json.loads(fixture("inm_events_by_genre.json"))
        return json.dumps(found)


def scrape_inmuenchen(make_ctx, genres):
    ctx = make_ctx()
    ctx.http = InMuenchenApi(genres)
    return inmuenchen.scrape({"id": "inm", "url": "https://www.in-muenchen.de/"}, ctx), ctx.http.calls


def test_inmuenchen_searches_text_and_genres(make_ctx):
    events, calls = scrape_inmuenchen(make_ctx, [8450, 10873])
    # short pages: one request per query
    assert [name for name, _ in calls] == ["in-event-listing", "event_genre", "in-event-listing"]
    assert calls[0][1]["search"] == calls[1][1]["search"] == "blues"
    assert calls[2][1]["event_genre"] == "8450,10873" and "search" not in calls[2][1]
    # "Cardinal Black" never says blues in its text; Peter Karp comes from both queries but is listed once
    assert len(events) == 5 and len({e.url for e in events}) == 5
    [cardinal] = [e for e in events if e.title == "Cardinal Black"]
    assert (cardinal.start, cardinal.venue) == ("2027-05-05T20:00", "Muffatwerk / Ampere")
    assert cardinal.tags == ["Rock und Blues"] and keep(cardinal, "blues_title")


def test_inmuenchen_without_blues_genres_skips_the_second_query(make_ctx):
    events, calls = scrape_inmuenchen(make_ctx, [])
    assert len(events) == 4 and len(calls) == 2


def test_jsonld_events():
    payload = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": "ignored"},
        {"@type": "MusicEvent", "name": "Blues Night", "startDate": "2026-11-20T20:00:00+01:00",
         "url": "https://venue.example/blues-night",
         "location": {"@type": "Place", "name": "Venue",
                      "address": {"streetAddress": "Str. 1", "postalCode": "80331", "addressLocality": "München"}}},
    ]}
    html = f'<script type="application/ld+json">{json.dumps(payload)}</script>'
    [e] = jsonld.parse(html, "https://venue.example/")
    assert (e.title, e.start, e.venue, e.address) == ("Blues Night", "2026-11-20T20:00", "Venue", "Str. 1, 80331 München")


def test_jsonld_kilians_fallbacks():
    events = jsonld.parse(fixture("kilians_live_music.html"), "https://www.kiliansirishpub.de/de/kilians/live-music",
                          "concert", "Kilians Irish Pub", "Frauenplatz 11, 80331 München", "16:00", "21:00")
    found = {e.title: e for e in events}
    assert len(events) == 8  # the breadcrumb/WebPage graph is skipped
    band = found["The Badrock Blues Band"]
    assert (band.start, band.end) == ("2026-11-07T21:00", "2026-11-08T00:30")  # placeholder 16:00, end after midnight
    assert (band.venue, band.address) == ("Kilians Irish Pub", "Frauenplatz 11, 80331 München")
    assert band.url == "https://reservierung.heyrosi.de/event/kilians-irish-pub/the-badrock-blues-band"
    assert found["Paddy Whack"].start == "2026-10-31T20:30"  # a real time stays
    assert [e.title for e in blues(events, "blues_title")] == ["The Badrock Blues Band"]


def test_ical_expands_weekly_rule():
    ics = (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:test\r\n"
        "BEGIN:VEVENT\r\nUID:1\r\nSUMMARY:Blues Social\r\n"
        "DTSTART;TZID=Europe/Berlin:20261007T200000\r\nDTEND;TZID=Europe/Berlin:20261007T230000\r\n"
        "RRULE:FREQ=WEEKLY;COUNT=6\r\nLOCATION:Somewhere\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    ).encode()
    events = ical.parse(ics, "social", TODAY, horizon_days=30)
    assert [e.start for e in events] == ["2026-10-21T20:00", "2026-10-28T20:00", "2026-11-04T20:00", "2026-11-11T20:00"]
    assert events[0].end == "2026-10-21T23:00"
    assert (events[0].venue, events[0].address, events[0].tags) == ("Somewhere", None, [])


def test_ical_events_manager_feed():
    events = ical.parse(fixture("einewelthaus_events.ics").encode(), "concert", TODAY)
    jam = next(e for e in events if e.title == "Jazz/Blues-Improvisation mit David Becker")
    # a "Workshop" category on an improvisation course: music, not dancing
    assert (jam.start, jam.end, jam.type, jam.tags) == ("2026-10-31T14:30", "2026-10-31T18:00", "other", ["Workshop"])
    assert (jam.venue, jam.address) == ("EineWeltHaus München", "Schwanthalerstr. 80, München, 80336")
    assert jam.url == "https://www.einewelthaus.de/events/jazz-blues-improvisation-mit-david-becker/"
    tango = next(e for e in events if "Antojitos" in e.title)
    assert tango.tags == ["Benefizveranstaltung", "Musik & Tanz", "Performance", "Tanz"]
    assert [e.title for e in events if keep(e, "blues")] == ["Jazz/Blues-Improvisation mit David Becker"]


RP = "https://rheinpfalz-schwabing.de/veranstaltungen/"


def test_rheinpfalz_schwabing_skips_closures_and_notices():
    events = rheinpfalz_schwabing.parse(fixture("rp_events.html"), RP, TODAY)
    titles = [e.title for e in events]
    assert len(events) == 17
    assert not [t for t in titles if "geschlossen" in t.lower() or "trauern" in t]
    first = events[0]
    assert (first.title, first.start, first.end, first.type) == ("Beat Stones", "2026-10-17T20:00", None, "concert")
    assert first.venue == "Rheinpfalz Schwabing" and first.url == RP
    # "20:00 – 20:00" on a private event must not become a zero-length end
    assert all(e.end is None for e in events)


def test_rheinpfalz_schwabing_blues_filter_keeps_blues_gigs():
    events = rheinpfalz_schwabing.parse(fixture("rp_events.html"), RP, TODAY)
    kept = {e.title for e in events if keep(e, "blues")}
    assert {"Back To Zero", "Blue Traces", "Jakarta Blues Band", "Black Patti"} <= kept
    assert not kept & {"Beat Stones", "Roda de choro", "Skillgang"}
