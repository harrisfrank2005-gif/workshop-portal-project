"""Domain validators for workshop schedules, capacity, and durations."""

from datetime import date, time, timedelta

from django.core.exceptions import ValidationError
from django.utils import timezone


MIN_DURATION_MINUTES = 15
MAX_DURATION_MINUTES = 480
MAX_SEAT_LIMIT = 500
MAX_HORIZON_DAYS = 730


def validate_positive_seats(value: int) -> None:
    """Ensure seat capacity is a strictly positive integer within venue bounds."""
    if value is None or value < 1:
        raise ValidationError("Seat capacity must be at least 1.")
    if value > MAX_SEAT_LIMIT:
        raise ValidationError(f"Seat capacity cannot exceed {MAX_SEAT_LIMIT}.")


def validate_workshop_duration(value: int) -> None:
    """Ensure workshop duration is logical (15 minutes to 8 hours)."""
    if value is None or value < MIN_DURATION_MINUTES:
        raise ValidationError(
            f"Workshop duration must be at least {MIN_DURATION_MINUTES} minutes."
        )
    if value > MAX_DURATION_MINUTES:
        raise ValidationError(
            f"Workshop duration cannot exceed {MAX_DURATION_MINUTES} minutes (8 hours)."
        )


def validate_upcoming_session_date(value: date) -> None:
    """Ensure newly scheduled sessions or proposals are not set in the past."""
    if value is None:
        return
    today = timezone.localdate()
    if value < today:
        raise ValidationError("Session date cannot be in the past.")
    if value > today + timedelta(days=MAX_HORIZON_DAYS):
        raise ValidationError("Session date cannot be more than 2 years in the future.")


def validate_academic_hours(start: time, duration_minutes: int) -> None:
    """Ensure workshop start and calculated end time fall within campus operating hours."""
    if start is None or duration_minutes is None:
        return
    if start < time(7, 0) or start > time(21, 0):
        raise ValidationError(
            "Sessions must begin during campus hours (07:00 to 21:00)."
        )
    total_minutes = start.hour * 60 + start.minute + duration_minutes
    if total_minutes > 22 * 60 + 30:
        raise ValidationError(
            "Workshop end time cannot extend past 22:30. Please choose an earlier start time or shorter duration."
        )
