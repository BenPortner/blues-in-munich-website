"""Event model shared by all adapters, the runner and the site builder."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import date

# "other": exhibitions, instrument and singing courses, musical cabaret and shows — blues-related, but
# neither dancing nor a gig
EVENT_TYPES = ("class", "workshop", "social", "concert", "other")


@dataclass
class Event:
    title: str
    type: str  # one of EVENT_TYPES
    # Local Munich time, ISO: "2026-10-21" (all day) or "2026-10-21T20:30"
    start: str
    end: str | None = None
    url: str | None = None
    venue: str | None = None
    address: str | None = None
    description: str = ""
    # Classes: human-readable schedule plus every session date (ISO dates)
    recurrence: str | None = None
    dates: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    # The listing's own event categories ("Konzerte", "Theater"), for a source's `concert_categories`
    categories: list[str] = field(default_factory=list)
    # Filled in by the runner from the source definition
    source_id: str = ""
    source_name: str = ""
    school_name: str | None = None
    school_url: str | None = None
    # Concerts: every act Last.fm knows, as {"name", "url"} (its profile), in bill order
    artists: list[dict] = field(default_factory=list)
    # Concerts: well-known artists on the bill, best-known first (Last.fm, see scraper/artists.py)
    known_artists: list[str] = field(default_factory=list)
    id: str = ""

    def finalize(self, source: dict) -> "Event":
        self.title = tidy_caps(clean_text(self.title))
        self.description = clean_text(self.description)[:600]
        self.source_id = source["id"]
        self.source_name = source["name"]
        if source.get("kind") == "band" and source["name"].lower() not in self.title.lower():
            self.title = f"{source['name']}: {self.title}"
        if source.get("kind") == "school" and self.type in ("class", "workshop", "social"):
            self.school_name = self.school_name or source["name"]
            self.school_url = self.school_url or source["url"]
        if not self.id:
            key = f"{self.source_id}|{slug(self.title)}|{self.start[:10]}"
            self.id = hashlib.sha1(key.encode()).hexdigest()[:12]
        return self

    @property
    def last_date(self) -> str:
        """The last day this event happens on (ISO date)."""
        candidates = [d[:10] for d in [self.start, self.end, *self.dates] if d]
        return max(candidates)

    def next_date(self, today: date) -> str:
        """The next day (on or after today) this event happens on, for sorting; its last day once over."""
        if self.last_date < today.isoformat():
            return self.last_date
        if self.dates:
            upcoming = [d for d in sorted(self.dates) if d >= today.isoformat()]
            if upcoming:
                return upcoming[0]
        return max(self.start[:10], today.isoformat()) if self.end else self.start[:10]

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        known = cls.__dataclass_fields__.keys()
        event = cls(**{k: v for k, v in data.items() if k in known})
        if data.get("known_artist") and not event.known_artists:  # single name in old data files
            event.known_artists = [data["known_artist"]]
        if event.type == "festival":  # legacy type in old data files
            event.type = "concert"
        return event


def clean_text(text: str | None) -> str:
    if not text:
        return ""
    text = text.replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


# A word in a capitalised title that stays capitalised: no vowel ("FFB", "LBT"; "DJ", "NY": short ones may have
# a Y), a dotted abbreviation ("F.E.S."), a Roman numeral ("III", "I"). Abbreviations with a vowel ("SFMO")
# can't be told from words.
_KEEP_CAPS = re.compile(r"[^AEIOUYÄÖÜÉÈÀÁÍÓÚ\W\d_]+|[^AEIOUÄÖÜÉÈÀÁÍÓÚ\W\d_]{1,2}|(?:\w\.)+\w?|[IVX]+")
_WORD = re.compile(r"\w+(?:['’´`.]\w+)*\.?")


def tidy_caps(title: str) -> str:
    """'LUDWIG SEUSS TRIO & ABI WALLENSTEIN' -> 'Ludwig Seuss Trio & Abi Wallenstein'. Some venues write every
    title in capitals. A title with a lowercase letter is left as it is ("SAN2 live", "BB King Tribute"), and
    so is a short one ("ZEP", "SAN2"), which is more likely a name styled that way."""
    letters = [c for c in title if c.isalpha()]
    if len(letters) < 4 or any(c.islower() for c in letters):
        return title

    def word(m: re.Match) -> str:
        w = m.group()
        if _KEEP_CAPS.fullmatch(w):
            return w
        # "MAX.BAB" -> "Max.Bab"; after an apostrophe it goes on in lowercase ("JUMPIN'" -> "Jumpin'")
        return ".".join(part[:1] + part[1:].lower() for part in w.split("."))

    return _WORD.sub(word, title)


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


_INSTRUMENT = (r"gitarre|guitar|harmonica|mundharmonika|blues\s*harp|piano|klavier|ukulele|bass|drums?|"
               r"schlagzeug|gesang|vocals?|singing|instrument|improvisation|singende\s*säge|slide")
_COURSE = r"workshop|kurs|seminar|class|unterricht|lesson"

_TYPE_HINTS = [
    ("other", r"ausstellung|vernissage|finissage|exhibition"),
    # Music courses (a guitar workshop, a singing class) are not dance workshops
    ("other", rf"({_INSTRUMENT}).{{0,40}}({_COURSE})|({_COURSE}).{{0,40}}({_INSTRUMENT})"),
    # Dance festivals (weekenders, camps) are workshops; music festivals are concerts
    ("workshop", r"workshop|weekend|weekender|camp\b"),
    ("concert", r"festival"),
    ("class", r"\bkurs|\bclass|taster|schnupper"),
    ("social", r"party|social|übungsabend|practice|matinee|record hop|tanzabend|brunch|ball\b"),
    ("concert", r"konzert|concert|live|session|jam\b"),
]


def guess_type(text: str, default: str) -> str:
    lowered = text.lower()
    for event_type, pattern in _TYPE_HINTS:
        if re.search(pattern, lowered):
            return event_type
    return default
