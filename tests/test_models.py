from scraper.models import Event, tidy_caps


def test_capitalised_titles_are_tidied():
    assert tidy_caps("LUDWIG SEUSS TRIO & ABI WALLENSTEIN") == "Ludwig Seuss Trio & Abi Wallenstein"
    assert tidy_caps("GÖTZ MILDENBERGER") == "Götz Mildenberger"
    assert tidy_caps("KUNSTAUSSTELLUNG: EIN-MAL-ERLEBEN I RITA PLAFKA") == "Kunstausstellung: Ein-Mal-Erleben I Rita Plafka"
    assert tidy_caps("KOM-FRÜHSCHOPPEN MIT THE JUMPIN' ROCKETS") == "Kom-Frühschoppen Mit The Jumpin' Rockets"
    assert tidy_caps("MAX.BAB") == "Max.Bab"
    assert tidy_caps("RES3RVE") == "Res3rve"


def test_abbreviations_stay_capitalised():
    assert tidy_caps("60 JAHRE KREISMUSIKSCHULE FFB: NEUJAHRSKONZERT") == "60 Jahre Kreismusikschule FFB: Neujahrskonzert"
    assert tidy_caps("SIMON COMTE NY QUARTET") == "Simon Comte NY Quartet"
    assert tidy_caps("DJ SET") == "DJ Set"
    assert tidy_caps("F.E.S. FLAT EARTH SOCIETY ORCHESTRA") == "F.E.S. Flat Earth Society Orchestra"
    assert tidy_caps("B.B. KING TRIBUTE") == "B.B. King Tribute"
    assert tidy_caps("PECORINOS III") == "Pecorinos III"
    assert tidy_caps("MC5") == "MC5"


def test_other_titles_are_left_alone():
    assert tidy_caps("SAN2 live") == "SAN2 live"           # a lowercase letter: written that way on purpose
    assert tidy_caps("Blues Briederchen®") == "Blues Briederchen®"
    assert tidy_caps("ZEP") == "ZEP"                       # short: more likely a name styled that way
    assert tidy_caps("SAN2") == "SAN2"


def test_finalize_tidies_every_sources_titles():
    event = Event(title="  SALTBRENNT ", type="concert", start="2027-01-07T20:00").finalize(
        {"id": "schlachthof", "name": "Wirtshaus im Schlachthof"})
    assert event.title == "Saltbrennt"
