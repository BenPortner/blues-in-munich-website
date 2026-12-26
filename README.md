# Blues in Munich

A static site listing **blues events in Munich**: blues dance classes, workshops and socials, plus live blues concerts and sessions. A GitHub Actions job scrapes the sources once a day, commits `data/raw/` and `data/events.json` and redeploys the site to GitHub Pages.

Visitors can switch between a list and a month / week / year calendar (FullCalendar 6, loaded from jsDelivr only when the calendar is opened), or subscribe to the iCal feed.

```
sources.yaml ──► python -m scraper ──► data/raw/<source>.json ──► python -m scraper.assemble ──► data/events.json ──► python -m web.build ──► dist/
 (targets)        (adapters)              (committed daily)          (blues filter, dedupe, Last.fm)    (committed daily)     (index.html, events.ics, events.json)
```

## Sources

The scrape targets are listed in [`sources.yaml`](sources.yaml). Currently enabled:

| Source | Kind | What it gives |
|---|---|---|
| Vintage Club | school | blues courses from the timetable (with session dates), blues workshops/socials |
| Boogie-Bären München | school | blues classes from the training timetable (with session dates), calendar events that mention blues |
| Hep Cat Club (Augsburg) | school | blues classes from the school calendar (with session dates), blues workshops and parties |
| Oksana Pavlova | school | blues workshops announced as news posts (via the WordPress API) |
| Glockenbachwerkstatt | venue | the weekly *Fish'n Blues* concerts |
| Bernd Bauer Blues Band | band | gigs in Munich, incl. the *Stormy Wednesday* open blues session |
| Jazzclub Unterfahrt | venue | gigs billed as blues (title or "Blues" series) |
| Mister B's | venue | live programme of the month, gigs billed as blues |
| Café Gans am Wasser | venue | culture programme of the Westpark beer garden (monthly pages, Herbstfest, Open Stages, Winterzauber), gigs that mention blues |
| Village Habach | venue | programme of the blues club in the Kulturtal Obermühle near Murnau, gigs that mention blues |
| Tollwood | venue | concerts in the summer and winter festival calendars whose billed genre is blues |
| Stragula | venue | Saturday stage programme of the Westend restaurant, gigs billed as blues |
| Wirtshaus im Schlachthof | venue | cabaret and roots stage (The Events Calendar API), gigs whose blurb says blues (not just "bluesig") |
| Hofspielhaus | venue | small theatre off Marienplatz, dates whose title or subtitle says blues |
| KOM Olching | venue | Olching's culture centre, dates whose title or tagline says blues |
| KultCafe Gilching | venue | live music most evenings (WordPress API), gigs filed under the genre Blues |
| Antons | venue | Giesing bar (monthly Munich Blues Session, blues duos), dates whose title or blurb says blues |
| Kulturkeller | venue | Westend jam and gig cellar (Wix Events), dates whose title or blurb says blues |
| Bluesharp Stammtisch | venue | monthly meet-up of blues harp players with a guest guitarist |
| Mario Spelthan | aggregator | gigs of the blues guitarist's bands (The Ramblers, The Bootleg Twins, Blue4Two) in the Munich area |
| SwinginMunich.de | aggregator | swing dance calendar, filtered to events that mention blues |
| IN München | aggregator | city magazine listings whose title or genre says blues (WordPress API) |
| Ticketmaster | aggregator | genre "Blues" within 30 km of Munich (needs a free API key) |
| `manual_events.yaml` | manual | hand-curated events |

Candidates that were checked but can't be scraped yet are listed at the bottom of `sources.yaml`.

Events from swing schools are **filtered to blues**. The filter ignores "Rhythm'n'Blues"/"R&B", which is a rock'n'roll-era label and not blues dancing. Class and workshop cards link to the school as well as the event.

### Adding a source

1. If the site publishes schema.org JSON-LD events, an `.ics` feed, or uses the mfgigcal WordPress plugin, add an entry to `sources.yaml` with `adapter: jsonld`, `ical` or `mfgigcal`. You're done.
2. Otherwise, copy a small adapter such as `scraper/adapters/glockenbachwerkstatt.py`. Register it with `@adapter("name")`, import it in `scraper/adapters/__init__.py`, save a sample page in `tests/fixtures/`, and add a test.
3. Pick a `filter`:
   - `blues`: keyword anywhere
   - `blues_title`: title/tags only, for venues that mention blues in passing
   - `none`: all-blues sources

Then try it with `python -m scraper --dry-run --source <id>`.

To add a one-off event (a festival or an exchange), add it to `manual_events.yaml`.

### Past events

Events that ended on or after `archive.since` in `sources.yaml` (currently 1 Jan 2026) stay listed after they're over, under a collapsed "Past events" section and in the calendar. Add `archive.types` to keep only some event types. Sites take past events off their pages, so each run carries archived events over from the previous `data/events.json`. If a source's page still lists the event, the freshly scraped copy replaces the archived one. Archived events of a source that's disabled or removed drop out.

### Robustness

Each source runs in isolation. If a site is down, or its page suddenly yields no events at all (a layout change), the scraper keeps that source's events from the previous run, and the site footer shows that source's count with the date of its last successful update ("as of 21 Oct"). The error itself is in `events.json` and the GitHub Actions run summary. Search APIs (Ticketmaster) are the exception: zero results there just means nothing is on, so the source still counts as ok. A source whose API key is missing is skipped.

### Highlights

Some events get a ★ Highlight badge and their own filter chip. [`highlights.yaml`](highlights.yaml) decides which:

- `events`: events you pick by hand, by title (optionally with a date, for one night of a recurring event).
- `always`: event types from a given source, e.g. every Boogie-Bären workshop.
- concerts with a well-known artist: the scraper picks artist names out of concert titles and looks them up on Last.fm. An artist counts at `artists.min_listeners` (50k) listeners or more; `artists.ignore` and `artists.aliases` fix wrong or missed matches; `artists.links` sets an act's card link by hand (another Last.fm page or the band's own site, also for acts Last.fm doesn't know). Needs a `LASTFM_API_KEY`; without one this rule is off. Every act Last.fm knows is linked to its Last.fm profile on the event card; only names and profile links end up in `data/events.json`; the lookup cache (`data/artists.json`, with listener counts) is git-ignored and kept in the GitHub Actions cache. When the rule is in use, the footer credits Last.fm ("powered by AudioScrobbler"), as its API terms require. **Those terms also require Last.fm's written approval before the public site uses its data**, so don't add the key to the repository secrets until you have it.
- concerts and festivals in big venues: rough capacities and a cutoff (`min_capacity`, currently 400). Venues that aren't listed never count. `python -m web.build` prints the concert venues it couldn't find, so you can add them.

Above the list, an *Upcoming highlights* box sums up the highlights of the next two months, counted from the day of the build (shown with the *All* filter only). With two or fewer in that time, it looks further ahead, a month at a time, until it lists at least three or there are no more.

## Local development

Targets Python 3.15 (the version CI uses).

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m scraper --dry-run              # print what would be listed
.venv/bin/python -m scraper                        # scrape into data/raw, then write data/events.json
.venv/bin/python -m scraper --source vintage-club   # rescrape only these sources (repeatable); the rest come from data/raw
.venv/bin/python -m scraper.assemble               # rebuild data/events.json from data/raw, no scraping
.venv/bin/python -m web.build                      # render dist/
.venv/bin/python -m http.server -d dist 8000       # open http://localhost:8000
```

With conda instead (e.g. on Windows). PyYAML has no Python 3.15 wheel on PyPI yet, so it comes from conda:

```bash
conda create -n blues-in-munich python=3.15 pyyaml=6.0.3 pip
conda activate blues-in-munich
pip install -r requirements.txt
python -m pytest -q
```

To include Ticketmaster or Last.fm locally, copy `.env.example` to `.env` and fill in `TICKETMASTER_API_KEY=` / `LASTFM_API_KEY=`. The scraper reads `.env` on start; `.env` is git-ignored.

## Deploying to GitHub Pages

The site is served from the `gh-pages` branch, which holds only the built `dist/`.

**Remote (automatic).** The daily run tests, scrapes, commits `data/raw/` and `data/events.json` (so the git history doubles as an event archive), builds `dist/` and force-pushes it to `gh-pages`. A push to `main` skips the scrape: it tests, rebuilds from the committed `data/events.json` and deploys, so code changes go live without touching the data. **Actions → Scrape & deploy → Run workflow** scrapes by default; untick *Scrape sources* to only rebuild.

**Local (manual).** Run `python -m web.build` and push the contents of `dist/` to `gh-pages` yourself. The newest push wins, so the next daily run overwrites a local deploy unless you also push your changes to `main`.

One-time setup:

1. Push this repo to GitHub (branch `main`).
2. Optional: add a `TICKETMASTER_API_KEY` repository secret. Get a free key at <https://developer.ticketmaster.com>.
   Likewise `LASTFM_API_KEY` for well-known-artist highlights (free key at <https://www.last.fm/api/account/create>), once Last.fm has approved the site.
3. **Actions → Scrape & deploy → Run workflow** (or push `dist/` yourself) to create the `gh-pages` branch.
4. **Settings → Pages → Build and deployment → Source: Deploy from a branch → `gh-pages` / `(root)`.**

To host on S3 instead, run the same steps and replace the two Pages actions with `aws s3 sync dist/ s3://<bucket> --delete`.
