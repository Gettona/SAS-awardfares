from app.core.config import get_settings
from app.models import Alert, AvailabilityResult


def build_alert_email(alert: Alert, result: AvailabilityResult) -> str:
    points = f"{result.points:,} points" if result.points else "points unknown"
    return "\n".join(
        [
            f"Alert: {alert.name}",
            f"Route: {result.origin} -> {result.destination}",
            f"Date: {result.departure_date.isoformat()}",
            f"Cabin: {result.cabin}",
            f"Seats: {result.seats}",
            f"Points: {points}",
            f"Source: {result.source}",
            f"Checked at: {result.checked_at.isoformat()}",
            f"Confidence: {result.confidence}",
            "Reminder: confirm all details on SAS before booking.",
        ]
    )


def send_alert_email(alert: Alert, result: AvailabilityResult) -> str:
    settings = get_settings()
    body = build_alert_email(alert, result)
    if settings.mock_emails:
        print(f"[mock-email]\n{body}")
        return "mock_sent"

    # SMTP-ready boundary for later real sending. Keep secrets in .env only.
    if not settings.smtp_host:
        return "smtp_not_configured"

    import smtplib
    from email.message import EmailMessage

    message = EmailMessage()
    message["Subject"] = f"EuroBonus alert: {result.origin}->{result.destination}"
    message["From"] = settings.smtp_from
    message["To"] = settings.alert_email_to
    message.set_content(body)

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
        smtp.starttls()
        if settings.smtp_username and settings.smtp_password:
            smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(message)
    return "sent"
