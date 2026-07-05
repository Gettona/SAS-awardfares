import json
from calendar import monthrange
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.db import get_session
from app.domain.catalog import DESTINATION_BY_CODE
from app.models import (
    Alert,
    AlertHit,
    AvailabilityResult,
    Destination,
    ProviderRun,
    Route,
    SearchRequest,
    UserSettings,
)
from app.providers.base import normalize_eurobonus_status
from app.providers.mock import MockProvider
from app.providers.registry import get_provider_statuses
from app.schemas import AlertCreate, ManualImportCreate, SavedSearchCreate, SearchPayload, SettingsUpdate
from app.services.alerts import check_alerts, load_json_list
from app.services.availability import save_provider_availabilities, update_freshness_statuses
from app.services.browser_queue import BrowserRunService, provider_run_to_dict
from app.services.freshness import FRESHNESS_ORDER, freshness_for
from app.services.pricing import companion_voucher_note, fly_premium_hint, value_label
from app.services.route_expander import expand_routes

router = APIRouter()


def dumps_list(values: list[str]) -> str:
    return json.dumps([value.upper() if len(value) == 3 else value for value in values])


def parse_segments(value: str | None) -> list:
    if not value:
        return []
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return []


def result_to_dict(result: AvailabilityResult, settings: UserSettings | None = None) -> dict:
    payload = result.model_dump()
    payload["segments"] = parse_segments(result.segments_json)
    payload["value_label"] = value_label(result.points, result.destination, result.cabin)
    payload["confirm_on_sas_reminder"] = "Confirm availability, price, taxes, cabin, and rules on SAS before booking."
    if result.eurobonus_status == "confirmed":
        payload["confirm_on_sas_reminder"] = None
    payload["notes"] = result.notes
    payload["companion_voucher_note"] = companion_voucher_note(2, bool(settings and settings.has_amex_2_for_1))
    payload["fly_premium_hint"] = fly_premium_hint(
        result.airline,
        bool(settings and settings.has_sas_mastercard_fly_premium),
    )
    return payload


def search_to_dict(search: SearchRequest) -> dict:
    payload = search.model_dump()
    payload["origins"] = load_json_list(search.origins_json)
    payload["destinations"] = load_json_list(search.destinations_json)
    payload["regions"] = load_json_list(search.regions_json)
    return payload


def alert_to_dict(alert: Alert, hit_count: int = 0) -> dict:
    payload = alert.model_dump()
    payload["origins"] = load_json_list(alert.origins_json)
    payload["destinations"] = load_json_list(alert.destinations_json)
    payload["regions"] = load_json_list(alert.regions_json)
    payload["hit_count"] = hit_count
    return payload


def matches_result_filters(
    result: AvailabilityResult,
    origin: str | None = None,
    destination: str | None = None,
    region: str | None = None,
    cabin: str | None = None,
    min_seats: int | None = None,
    freshness: str | None = None,
    confidence: str | None = None,
    source: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    max_points: int | None = None,
) -> bool:
    definition = DESTINATION_BY_CODE.get(result.destination)
    if origin and result.origin != origin.upper():
        return False
    if destination and result.destination != destination.upper():
        return False
    if region and (not definition or definition.region != region):
        return False
    if cabin and result.cabin != cabin.lower():
        return False
    if min_seats and (result.seats is None or result.seats < min_seats):
        return False
    if freshness and result.freshness != freshness:
        return False
    if confidence and result.confidence.lower() != confidence.lower():
        return False
    if source and source.lower() not in result.source.lower():
        return False
    if start_date and result.departure_date < start_date:
        return False
    if end_date and result.departure_date > end_date:
        return False
    if max_points is not None and result.points is not None and result.points > max_points:
        return False
    return True


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "checked_at": datetime.now(timezone.utc).isoformat()}


@router.get("/destinations")
def destinations(session: Session = Depends(get_session)) -> list[dict]:
    rows = session.exec(select(Destination).where(Destination.active == True)).all()  # noqa: E712
    return sorted([row.model_dump() for row in rows], key=lambda row: (row["region"], row["name"]))


@router.get("/routes")
def routes(
    origin: str | None = None,
    destination: str | None = None,
    region: str | None = None,
    session: Session = Depends(get_session),
) -> list[dict]:
    rows = session.exec(select(Route).where(Route.active == True)).all()  # noqa: E712
    output = []
    for row in rows:
        definition = DESTINATION_BY_CODE.get(row.destination)
        if origin and row.origin != origin.upper():
            continue
        if destination and row.destination != destination.upper():
            continue
        if region and (not definition or definition.region != region):
            continue
        payload = row.model_dump()
        payload["region"] = definition.region if definition else None
        payload["destination_name"] = definition.name if definition else row.destination
        output.append(payload)
    return output


@router.get("/results")
def results(
    origin: str | None = None,
    destination: str | None = None,
    region: str | None = None,
    cabin: str | None = None,
    min_seats: int | None = None,
    freshness: str | None = None,
    confidence: str | None = None,
    source: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    max_points: int | None = None,
    session: Session = Depends(get_session),
) -> list[dict]:
    settings = session.get(UserSettings, 1)
    rows = session.exec(select(AvailabilityResult)).all()
    filtered = [
        result
        for result in rows
        if matches_result_filters(
            result,
            origin,
            destination,
            region,
            cabin,
            min_seats,
            freshness,
            confidence,
            source,
            start_date,
            end_date,
            max_points,
        )
    ]
    filtered.sort(key=lambda row: (FRESHNESS_ORDER.get(row.freshness, 99), row.departure_date))
    return [result_to_dict(result, settings) for result in filtered]


@router.get("/dashboard")
def dashboard(session: Session = Depends(get_session)) -> dict:
    settings = session.get(UserSettings, 1)
    all_results = session.exec(select(AvailabilityResult)).all()
    searches = session.exec(select(SearchRequest)).all()
    alerts = session.exec(select(Alert)).all()
    hits = session.exec(select(AlertHit)).all()
    provider_runs = session.exec(select(ProviderRun)).all()

    best = sorted(
        all_results,
        key=lambda result: (
            FRESHNESS_ORDER.get(result.freshness, 99),
            0 if value_label(result.points, result.destination, result.cabin) == "Excellent value" else 1,
            result.points or 999999,
        ),
    )[:5]
    recent = sorted(all_results, key=lambda result: result.created_at, reverse=True)[:5]
    routes_checked = sorted({f"{result.origin}->{result.destination}" for result in all_results if result.freshness in {"Live", "Fresh", "Recent"}})
    stale_routes = sorted({f"{result.origin}->{result.destination}" for result in all_results if result.freshness in {"Stale", "Very stale", "Estimated"}})
    last_run = provider_run_to_dict(max(provider_runs, key=lambda run: run.started_at)) if provider_runs else None

    return {
        "best_current_finds": [result_to_dict(result, settings) for result in best],
        "new_availability": [result_to_dict(result, settings) for result in recent],
        "saved_searches": [search_to_dict(search) for search in sorted(searches, key=lambda row: row.created_at, reverse=True)[:5]],
        "active_alerts": [alert_to_dict(alert) for alert in alerts if alert.active],
        "routes_checked_recently": routes_checked,
        "stale_routes": stale_routes,
        "provider_status": get_provider_statuses(),
        "last_provider_run": last_run,
        "counts": {
            "searches": len(searches),
            "availability_results": len(all_results),
            "active_alerts": len([alert for alert in alerts if alert.active]),
            "alert_hits": len(hits),
        },
    }


@router.post("/search")
def run_search(payload: SearchPayload, session: Session = Depends(get_session)) -> dict:
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="end_date must be after start_date")

    if payload.save:
        search = SearchRequest(
            name=payload.name,
            origins_json=dumps_list(payload.origins),
            destinations_json=dumps_list(payload.destinations),
            regions_json=json.dumps(payload.regions),
            start_date=payload.start_date,
            end_date=payload.end_date,
            cabin=payload.cabin.lower(),
            passengers=payload.passengers,
            min_seats=payload.min_seats,
            max_points=payload.max_points,
            trip_type=payload.trip_type,
        )
        session.add(search)
        session.commit()

    expanded = expand_routes(payload.origins, payload.destinations, payload.regions)
    allowed_pairs = {(route["origin"], route["destination"]) for route in expanded}
    settings = session.get(UserSettings, 1)
    rows = session.exec(select(AvailabilityResult)).all()
    filtered = [
        result
        for result in rows
        if (result.origin, result.destination) in allowed_pairs
        and matches_result_filters(
            result,
            cabin=payload.cabin,
            min_seats=payload.min_seats,
            start_date=payload.start_date,
            end_date=payload.end_date,
            max_points=payload.max_points,
        )
    ]
    filtered.sort(key=lambda row: (FRESHNESS_ORDER.get(row.freshness, 99), row.departure_date))
    return {
        "expanded_routes": expanded[:80],
        "results": [result_to_dict(result, settings) for result in filtered],
        "companion_voucher_note": companion_voucher_note(
            payload.passengers,
            bool(settings and settings.has_amex_2_for_1),
        ),
    }


@router.get("/calendar")
def calendar(
    month: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    origin: str | None = None,
    destination: str | None = None,
    session: Session = Depends(get_session),
) -> dict:
    year, month_number = [int(part) for part in month.split("-")]
    first_day = date(year, month_number, 1)
    last_day = date(year, month_number, monthrange(year, month_number)[1])
    rows = session.exec(select(AvailabilityResult)).all()
    matching = [
        result
        for result in rows
        if matches_result_filters(result, origin=origin, destination=destination, start_date=first_day, end_date=last_day)
    ]
    by_date: dict[str, dict] = {}
    for day in range(1, last_day.day + 1):
        current = date(year, month_number, day).isoformat()
        by_date[current] = {"date": current, "economy": None, "premium": None, "business": None, "sources": []}

    for result in matching:
        cell = by_date[result.departure_date.isoformat()]
        current = cell.get(result.cabin)
        if current is None or current["seats"] is None or (result.seats is not None and result.seats > current["seats"]):
            cell[result.cabin] = {
                "seats": result.seats,
                "freshness": result.freshness,
                "confidence": result.confidence,
                "points": result.points,
                "source": result.source,
                "checked_at": result.checked_at,
                "eurobonus_status": result.eurobonus_status,
                "confirm_on_sas_reminder": result.eurobonus_status != "confirmed",
            }
        cell["sources"].append(result.source)

    return {"month": month, "days": list(by_date.values())}


@router.get("/saved-searches")
def saved_searches(session: Session = Depends(get_session)) -> list[dict]:
    rows = session.exec(select(SearchRequest)).all()
    return [search_to_dict(search) for search in sorted(rows, key=lambda row: row.created_at, reverse=True)]


@router.post("/saved-searches")
def create_saved_search(payload: SavedSearchCreate, session: Session = Depends(get_session)) -> dict:
    search = SearchRequest(
        name=payload.name or "Saved tropical search",
        origins_json=dumps_list(payload.origins),
        destinations_json=dumps_list(payload.destinations),
        regions_json=json.dumps(payload.regions),
        start_date=payload.start_date,
        end_date=payload.end_date,
        cabin=payload.cabin.lower(),
        passengers=payload.passengers,
        min_seats=payload.min_seats,
        max_points=payload.max_points,
        trip_type=payload.trip_type,
    )
    session.add(search)
    session.commit()
    session.refresh(search)
    return search_to_dict(search)


@router.get("/alerts")
def alerts(session: Session = Depends(get_session)) -> list[dict]:
    rows = session.exec(select(Alert)).all()
    hits = session.exec(select(AlertHit)).all()
    hit_counts = {}
    for hit in hits:
        hit_counts[hit.alert_id] = hit_counts.get(hit.alert_id, 0) + 1
    return [alert_to_dict(alert, hit_counts.get(alert.id or 0, 0)) for alert in rows]


@router.post("/alerts")
def create_alert(payload: AlertCreate, session: Session = Depends(get_session)) -> dict:
    alert = Alert(
        name=payload.name,
        origins_json=dumps_list(payload.origins),
        destinations_json=dumps_list(payload.destinations),
        regions_json=json.dumps(payload.regions),
        start_date=payload.start_date,
        end_date=payload.end_date,
        cabin=payload.cabin.lower(),
        min_seats=payload.min_seats,
        max_points=payload.max_points,
        freshness_requirement=payload.freshness_requirement,
        active=payload.active,
    )
    session.add(alert)
    session.commit()
    session.refresh(alert)
    return alert_to_dict(alert)


@router.patch("/alerts/{alert_id}/toggle")
def toggle_alert(alert_id: int, session: Session = Depends(get_session)) -> dict:
    alert = session.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.active = not alert.active
    session.add(alert)
    session.commit()
    session.refresh(alert)
    return alert_to_dict(alert)


@router.post("/alerts/check")
def run_alert_check(session: Session = Depends(get_session)) -> dict:
    hits = check_alerts(session)
    return {"hits_created": len(hits), "hits": [hit.model_dump() for hit in hits]}


@router.post("/manual-import")
def manual_import(payload: ManualImportCreate, session: Session = Depends(get_session)) -> dict:
    result = AvailabilityResult(
        origin=payload.origin.upper(),
        destination=payload.destination.upper(),
        departure_date=payload.departure_date,
        return_date=payload.return_date,
        cabin=payload.cabin.lower(),
        seats=payload.seats,
        points=payload.points,
        taxes=payload.taxes,
        airline=payload.airline,
        flight_numbers=payload.flight_numbers,
        segments_json=json.dumps(
            [
                {
                    "origin": payload.origin.upper(),
                    "destination": payload.destination.upper(),
                    "airline": payload.airline,
                    "flight_number": payload.flight_numbers,
                    "cabin": payload.cabin.lower(),
                }
            ]
        ),
        source=payload.source,
        raw_provider_json=json.dumps({"notes": payload.notes, "imported_by": "manual_form"}),
        freshness=freshness_for(payload.checked_at, payload.source, payload.confidence),
        confidence=payload.confidence,
        eurobonus_status=normalize_eurobonus_status(payload.eurobonus_status, payload.source),
        mixed_cabin=payload.mixed_cabin,
        notes=payload.notes,
        checked_at=payload.checked_at,
    )
    session.add(result)
    session.commit()
    session.refresh(result)
    return result_to_dict(result, session.get(UserSettings, 1))


@router.get("/settings")
def settings(session: Session = Depends(get_session)) -> dict:
    row = session.get(UserSettings, 1)
    if not row:
        row = UserSettings(id=1)
        session.add(row)
        session.commit()
        session.refresh(row)
    return row.model_dump()


@router.put("/settings")
def update_settings(payload: SettingsUpdate, session: Session = Depends(get_session)) -> dict:
    row = session.get(UserSettings, 1) or UserSettings(id=1)
    row.has_amex_2_for_1 = payload.has_amex_2_for_1
    row.has_sas_mastercard_fly_premium = payload.has_sas_mastercard_fly_premium
    row.updated_at = datetime.now(timezone.utc)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row.model_dump()


@router.get("/admin")
def admin(session: Session = Depends(get_session)) -> dict:
    searches = session.exec(select(SearchRequest)).all()
    results_rows = session.exec(select(AvailabilityResult)).all()
    alerts_rows = session.exec(select(Alert)).all()
    hits = session.exec(select(AlertHit)).all()
    runs = session.exec(select(ProviderRun)).all()
    failed_jobs = [provider_run_to_dict(run) for run in runs if run.status == "failed"]
    recent_errors = [run.error_message for run in runs if run.error_message]
    stale_routes = sorted({f"{result.origin}->{result.destination}" for result in results_rows if result.freshness in {"Stale", "Very stale", "Estimated"}})
    last_run = provider_run_to_dict(max(runs, key=lambda run: run.started_at)) if runs else None
    return {
        "number_of_searches": len(searches),
        "number_of_availability_results": len(results_rows),
        "active_alerts": len([alert for alert in alerts_rows if alert.active]),
        "alert_hits_sent": len(hits),
        "provider_status": get_provider_statuses(),
        "last_provider_run": last_run,
        "stale_routes": stale_routes,
        "failed_jobs": failed_jobs,
        "recent_errors": recent_errors[-10:],
        "browser_provider": BrowserRunService().status(session),
    }


@router.get("/api/providers/browser/status")
def browser_provider_status(session: Session = Depends(get_session)) -> dict:
    return BrowserRunService().status(session)


@router.post("/api/providers/browser/run")
def run_browser_provider(session: Session = Depends(get_session)) -> dict:
    return BrowserRunService().run_saved_searches(session)


@router.post("/api/providers/browser/first-run")
def run_browser_provider_first_test(session: Session = Depends(get_session)) -> dict:
    return BrowserRunService().run_first_test_search(session)


@router.post("/api/providers/browser/dry-run")
def run_browser_provider_dry_run(session: Session = Depends(get_session)) -> dict:
    return BrowserRunService().dry_run(session)


@router.get("/api/providers/browser/runs")
def browser_provider_runs(session: Session = Depends(get_session)) -> list[dict]:
    provider_name = BrowserRunService().provider_name
    rows = session.exec(
        select(ProviderRun)
        .where(ProviderRun.provider_name == provider_name)
        .order_by(ProviderRun.started_at.desc())
    ).all()
    return [provider_run_to_dict(row) for row in rows[:25]]


@router.get("/api/providers/browser/results")
def browser_provider_results(session: Session = Depends(get_session)) -> list[dict]:
    settings = session.get(UserSettings, 1)
    provider_name = BrowserRunService().provider_name
    rows = session.exec(
        select(AvailabilityResult)
        .where(AvailabilityResult.source == provider_name)
        .order_by(AvailabilityResult.checked_at.desc())
    ).all()
    return [result_to_dict(result, settings) for result in rows[:50]]


@router.get("/api/providers/browser/rate-limit")
def browser_provider_rate_limit(session: Session = Depends(get_session)) -> dict:
    return BrowserRunService().rate_limit_info(session)


@router.post("/providers/mock/run")
def run_mock_provider(session: Session = Depends(get_session)) -> dict:
    run = ProviderRun(provider_name=MockProvider.name)
    session.add(run)
    session.commit()
    session.refresh(run)
    try:
        saved = save_provider_availabilities(session, MockProvider().check_availability())
        update_freshness_statuses(session)
        hits = check_alerts(session)
        run.status = "success"
        run.results_found = len(saved)
        run.finished_at = datetime.now(timezone.utc)
        session.add(run)
        session.commit()
        return {"results_saved": len(saved), "alert_hits_created": len(hits)}
    except Exception as exc:
        run.status = "failed"
        run.error_message = str(exc)
        run.finished_at = datetime.now(timezone.utc)
        session.add(run)
        session.commit()
        raise
