from scraper.adapters import kultcafe
from scraper.filters import keep

from .conftest import fixture


def events(make_ctx):
    ctx = make_ctx({"https://kult.cafe/wp-json/wp/v2/mec-events": "kultcafe_events.json"})
    found = kultcafe.scrape({"url": "https://kult.cafe/"}, ctx)
    assert len(ctx.http.calls) == 1  # fewer than 100 posts: no second page
    return found


def test_kultcafe_dates_and_fields(make_ctx):
    found = events(make_ctx)
    assert [(e.start, e.title) for e in found] == [
        ("2027-01-08T19:00", "Zed Mitchell"),
        ("2027-02-11T19:00", "Black Patti"),
        ("2027-02-06T19:00", "Fever"),
        ("2027-01-20T19:00", "Blue and Lonesome"),
        # an older post: no time, no date in the link, and the excerpt is another gig's ("Am 18.12.2026 begeistert Starnberg BluesRock")
        ("2026-12-19", "Jakarta Blues Band"),
    ]  # "Geschlossene Gesellschaft" has no date at all
    zed, fever = found[0], found[2]
    assert zed.url == "https://kult.cafe/events/zed-mitchell-2027-01-08/"
    assert (zed.type, zed.venue, zed.address) == ("concert", "KultCafe Gilching", "Am Bahnhof 3, 82205 Gilching")
    assert zed.description.startswith("Blues-Rock zum Jahresauftakt")
    assert zed.tags == ["Blues", "Classic Rock"]
    assert fever.tags == ["Classic Rock", "Rock & Pop"]


def test_kultcafe_ignores_dates_without_a_year():
    def post(content):
        return {"link": "https://kult.cafe/events/x/", "title": {"rendered": "X"},
                "content": {"rendered": content}, "excerpt": {"rendered": ""}}
    assert kultcafe.parse([post("<p>Am 3. Oktober ab 19:00 Uhr</p>")]) == []


def test_kultcafe_blues_filter(make_ctx):
    # the genre decides: Blue and Lonesome play bluegrass and Irish folk
    assert [e.title for e in events(make_ctx) if keep(e, "blues_title")] == [
        "Zed Mitchell", "Black Patti", "Jakarta Blues Band"]
