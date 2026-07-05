# EuroBonus Tropical Finder

Private MVP web app for finding, tracking, and alerting on SAS EuroBonus / SkyTeam award-flight availability from Scandinavia to tropical destinations.

This MVP intentionally uses mock and manual data only:

- No airline scraping
- No SAS calls
- No CAPTCHA bypassing
- No airline usernames or passwords
- Cached or estimated availability is labeled as such
- Every result shows source, checked timestamp, freshness, confidence, and EuroBonus booking status

## Project Structure

```text
eurobonus-tropical-finder/
  backend/
    app/
      api/routes.py              # FastAPI routes
      domain/catalog.py          # Airports, hubs, destinations
      providers/                 # Provider interface, mock/manual/future stubs
      services/                  # Route expansion, pricing, freshness, alerts
      models.py                  # SQLModel database models
      jobs.py                    # APScheduler jobs
      seed.py                    # Seed airports, destinations, routes, examples
    tests/                       # Basic backend tests
    requirements.txt
  frontend/
    app/                         # Next.js pages
    components/                  # Shared UI components
    lib/api.ts                   # API client and shared types
```

## Backend Setup

Install Python 3.11 or newer, then run:

```powershell
cd C:\Users\Gettona\Documents\Codex\2026-05-08\eurobonus-tropical-finder\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

The backend seeds SQLite automatically on startup.

Useful backend commands:

```powershell
pytest
uvicorn app.main:app --reload --port 8000
```

## Frontend Setup

```powershell
cd C:\Users\Gettona\Documents\Codex\2026-05-08\eurobonus-tropical-finder\frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open:

- Frontend: http://localhost:3000
- Backend API docs: http://localhost:8000/docs

## Core Pages

- `/` dashboard
- `/search` broad award search and route expansion
- `/results` filterable availability table
- `/calendar` month-style cabin availability view
- `/saved-searches` saved search management
- `/alerts` alert creation, toggling, and mock alert checks
- `/manual-import` manual availability entry
- `/routes` seeded route candidates
- `/settings` Amex 2-for-1 and SAS Mastercard Fly Premium flags
- `/admin` provider and job status
- `/providers/browser` local browser-provider controls and first-run diagnostics

## Data Providers

Provider code lives in `backend/app/providers`.

Implemented for MVP:

- `MockProvider`: returns fake but realistic examples.
- `ManualImportProvider`: documents the manual-entry boundary; entries are created via `/manual-import`.

Future stubs:

- `FutureSeatsAeroProvider`
- `FutureEuroBonusProvider`

Add future real providers by implementing `AwardAvailabilityProvider.check_availability()` and returning `ProviderAvailability` objects. Keep normalization centralized through `normalize_provider_result()` so every source consistently records source, checked_at, freshness, confidence, EuroBonus booking status, raw provider payload, and segments.

Do not add airline scraping, SAS direct calls, credential storage, or CAPTCHA bypassing.

## EuroBonus Booking Status

The app is for finding trips that can be booked with SAS EuroBonus points, not general award tickets. Every availability result stores `eurobonus_status`:

- `confirmed`: found directly through SAS EuroBonus or SAS partner-award search.
- `likely`: found through a strong SkyTeam partner source and likely bookable with EuroBonus, but still needs SAS confirmation.
- `partner_signal_only`: found through Flying Blue, KLM, Air France, Delta, or another partner program without SAS confirmation.
- `unknown`: source does not provide enough information.
- `not_bookable`: a later SAS EuroBonus check did not find the same availability.

Provider priority:

1. SAS EuroBonus Browser Provider, because it checks what EuroBonus can actually book.
2. Flying Blue / KLM / Air France Browser Provider, as partner-signal providers only.

Flying Blue availability must never be saved as EuroBonus-confirmed. Results that are not `confirmed` show "Confirm availability, price, taxes, cabin, and rules on SAS before booking."

## Local Browser Automation

The browser automation MVP is local-only. It is designed to open a visible browser on your machine, use a persistent local browser profile, extract visible partner-award results, label them as estimated, and save them through the same `AvailabilityResult` and alert flow as mock/manual data.

Safety boundaries:

- No SAS scraping or direct SAS calls
- No CAPTCHA bypassing
- No bot-protection bypassing
- No stealth/evasion plugins
- No airline usernames or passwords stored
- Browser runs are disabled by default
- The browser is headed by default
- If login is required, the run stops with `login_required`
- If CAPTCHA or bot protection appears, the run stops with `captcha_or_block_detected`
- Flying Blue browser results are saved as `partner_signal_only`, never `confirmed`
- Every browser result says: "Confirm availability on SAS before booking."

Install Playwright support:

```powershell
cd C:\Users\Gettona\Documents\Codex\2026-05-08\eurobonus-tropical-finder\backend
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
playwright install
```

Enable local browser automation in `backend/.env`:

```env
BROWSER_AUTOMATION_ENABLED=true
BROWSER_HEADLESS=false
BROWSER_PROFILE_DIR=.browser-profile
BROWSER_DAILY_LIMIT=100
BROWSER_MAX_SEARCHES_PER_RUN=20
BROWSER_MIN_DELAY_SECONDS=30
BROWSER_MAX_DELAY_SECONDS=60
BROWSER_PROVIDER_DEFAULT=flyingblue

FLYINGBLUE_PROVIDER_ENABLED=true
FLYINGBLUE_START_URL=https://example-provider-start-url
FLYINGBLUE_SEARCH_URL=https://example-provider-award-search-url
FLYINGBLUE_PROFILE_DIR=.browser-profile/flyingblue
```

Run manually from the app:

- Start backend and frontend.
- Create at least one saved search.
- Open `/providers/browser`.
- Click "Dry-run provider page" to verify the configured provider URL loads and selectors can be found.
- Click "Run first test search" for the controlled CPH-CUR business-cabin test.
- Click "Run saved searches" only after the first controlled test is understood.

### First Browser Automation Test

The first-run flow is deliberately narrow:

- Route: CPH to CUR
- Dates: 2027-02-12 to 2027-02-14
- Cabin: business
- Passengers: 2
- Limit: one browser search

Statuses to expect:

- `completed_with_results`: extraction saved at least one partner-signal result.
- `completed_no_results`: the page loaded and searched, but no results were extracted.
- `login_required`: sign in manually in the opened persistent profile, then run again.
- `captcha_or_block_detected`: the run stopped; no bypass was attempted.
- `provider_config_missing`: configure `FLYINGBLUE_SEARCH_URL`.
- `provider_selector_failed`: inspect local artifacts and tune selectors.
- `provider_failed`: provider runtime failure such as missing Playwright.

Debug artifacts are saved under `backend/provider_debug/screenshots` and `backend/provider_debug/html` when the provider captures them. Send the status, screenshot path, HTML snapshot path, and visible-page observations back to Codex so selectors can be tuned.

API endpoints:

- `GET /api/providers/browser/status`
- `POST /api/providers/browser/run`
- `POST /api/providers/browser/first-run`
- `POST /api/providers/browser/dry-run`
- `GET /api/providers/browser/runs`
- `GET /api/providers/browser/results`
- `GET /api/providers/browser/rate-limit`

What works now:

- Browser-provider base interface and controlled provider errors
- Flying Blue browser-provider shell using Playwright
- Headed persistent profile configuration
- Login/CAPTCHA/block detection stop states
- Local screenshots and HTML snapshots for debugging failures
- Saved-search queue
- Per-run and daily rate limits
- ProviderRun logging with attempted/succeeded/failed counts
- Estimated result normalization into `AvailabilityResult`
- Alert matching after browser results are saved
- Admin browser-provider status and manual run UI

What remains mocked or conservative:

- Flying Blue selectors are intentionally centralized and marked with TODOs because partner-site markup changes often.
- Real form-filling and robust result parsing need to be adjusted against the visible provider page you choose.
- Tests mock browser/provider responses and do not hit live airline websites.

What is intentionally not implemented:

- SAS scraping
- Credential storage
- CAPTCHA solving
- Bot-protection bypass
- Continuous crawling
- Paid API integration

Next recommended steps:

- Configure the real Flying Blue award-search URL locally.
- Run once with a headed browser and manually sign in if required.
- Update selectors in `backend/app/providers/selectors/flyingblue_selectors.py` after inspecting the visible page.
- Keep daily/run limits low while validating extraction quality.

Manual import remains available as a fallback/testing tool at `/manual-import`.

## Background Jobs

APScheduler starts with the backend when `ENABLE_SCHEDULER=true`.

Jobs included:

- Run mock provider checks hourly
- Update freshness labels every 15 minutes
- Check active alerts every 10 minutes
- Record provider runs

Email sending is mocked by default with `MOCK_EMAILS=true`. SMTP configuration is present but not required for the MVP.

## Tests

The backend includes focused tests for:

- Route expansion
- Alert matching
- Provider normalization

Run from `backend/`:

```powershell
pytest
```
