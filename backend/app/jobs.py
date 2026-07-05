from datetime import datetime, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from sqlmodel import Session

from app.db import engine
from app.models import ProviderRun
from app.providers.mock import MockProvider
from app.services.alerts import check_alerts
from app.services.availability import save_provider_availabilities, update_freshness_statuses


def run_mock_provider_job() -> int:
    with Session(engine) as session:
        run = ProviderRun(provider_name=MockProvider.name)
        session.add(run)
        session.commit()
        session.refresh(run)
        try:
            results = MockProvider().check_availability()
            saved = save_provider_availabilities(session, results)
            run.status = "success"
            run.results_found = len(saved)
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            return len(saved)
        except Exception as exc:  # pragma: no cover - defensive job boundary
            run.status = "failed"
            run.error_message = str(exc)
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            raise


def update_freshness_job() -> int:
    with Session(engine) as session:
        return update_freshness_statuses(session)


def check_alerts_job() -> int:
    with Session(engine) as session:
        hits = check_alerts(session)
        return len(hits)


def build_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(run_mock_provider_job, "interval", minutes=60, id="mock_provider", replace_existing=True)
    scheduler.add_job(update_freshness_job, "interval", minutes=15, id="freshness", replace_existing=True)
    scheduler.add_job(check_alerts_job, "interval", minutes=10, id="alerts", replace_existing=True)
    return scheduler
