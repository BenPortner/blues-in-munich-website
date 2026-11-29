from datetime import date

from scraper.adapters import rockthatswing

from .conftest import fixture

SCHEDULE = "https://rockthatswing.com/mobileschedule"


def events(home=None, schedule=None):
    return rockthatswing.parse(home or fixture("rockthatswing_home.html"),
                               schedule or fixture("rockthatswing_mobileschedule.html"), SCHEDULE)


def test_festival_days():
    days = rockthatswing.festival_days(fixture("rockthatswing_home.html"))
    assert (days[0], days[-1], len(days)) == (date(2027, 2, 4), date(2027, 2, 8), 5)


def test_blues_classes_one_event_per_day():
    evs = events()
    assert [(e.start, e.end) for e in evs] == [
        ("2027-02-04T11:00", "2027-02-04T15:30"),  # Thursday: three all-level classes
        ("2027-02-05T16:00", "2027-02-05T17:00"),
        ("2027-02-06T16:00", "2027-02-06T17:00"),
        ("2027-02-07T11:00", "2027-02-07T17:00"),
    ]
    sunday = evs[-1]
    assert (sunday.title, sunday.type, sunday.url) == ("Rock That Swing Festival: Blues classes", "workshop", SCHEDULE)
    assert sunday.description.startswith("11:00–12:00 Blues Intermediate+: Funky Blues (Fabien & Lisa) · 12:30–13:30")
    assert "16:00–17:00 Blues Intermediate+: Jook Joint Party (Adamo & Vicci)" in sunday.description
    assert sunday.description.endswith("Dance camp pass required.")
    assert "Landwehrstr. 13" in sunday.address


def test_last_years_schedule_is_ignored():
    next_year = fixture("rockthatswing_home.html").replace("February 8, 2027", "February 7, 2028") \
        .replace("February 4", "February 3")
    assert events(home=next_year) == []
    assert events(home="<p>Save the date!</p>") == []
