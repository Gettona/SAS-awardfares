# EuroBonus Tropical Finder

Private MVP web app for finding, tracking, and alerting on SAS EuroBonus / SkyTeam award-flight availability from Scandinavia to tropical destinations.

This MVP intentionally uses mock and manual data only:

- No airline scraping
- No SAS calls
- No CAPTCHA bypassing
- No airline usernames or passwords
- Cached or estimated availability is labeled as such
- Every result shows source, checked timestamp, freshness, and confidence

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

## Data Providers

Provider code lives in `backend/app/providers`.

Implemented for MVP:

- `MockProvider`: returns fake but realistic examples.
- `ManualImportProvider`: documents the manual-entry boundary; entries are created via `/manual-import`.

Future stubs:

- `FutureSeatsAeroProvider`
- `FutureEuroBonusProvider`

Add future real providers by implementing `AwardAvailabilityProvider.check_availability()` and returning `ProviderAvailability` objects. Keep normalization centralized through `normalize_provider_result()` so every source consistently records source, checked_at, freshness, confidence, raw provider payload, and segments.

Do not add airline scraping, SAS direct calls, credential storage, or CAPTCHA bypassing.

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
