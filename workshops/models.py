"""Domain models for workshops, participant proposals, and seat registrations."""

from datetime import datetime, time, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MinLengthValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from .validators import validate_academic_hours, validate_positive_seats, validate_workshop_duration


class Workshop(models.Model):
    """A scheduled departmental workshop, research colloquium, or seminar."""

    CATEGORY_WORKSHOP = "workshop"
    CATEGORY_COLLOQUIUM = "colloquium"
    CATEGORY_SEMINAR = "seminar"

    CATEGORY_CHOICES = [
        (CATEGORY_WORKSHOP, "Hands-on Workshop"),
        (CATEGORY_COLLOQUIUM, "Research Colloquium"),
        (CATEGORY_SEMINAR, "Seminar Series"),
    ]

    title = models.CharField(
        max_length=160,
        validators=[MinLengthValidator(5, "Title must be at least 5 characters long.")],
    )
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_WORKSHOP,
    )
    speaker_name = models.CharField(
        max_length=120,
        validators=[MinLengthValidator(2, "Speaker name must be at least 2 characters.")],
    )
    speaker_email = models.EmailField(max_length=160)
    speaker_affiliation = models.CharField(
        max_length=150,
        blank=True,
        default="Postgraduate CS Faculty / Invited Speaker",
    )
    session_date = models.DateField()
    start_time = models.TimeField(default=time(14, 0))
    duration_minutes = models.PositiveIntegerField(
        default=90,
        validators=[validate_workshop_duration],
        help_text="Duration in minutes (15–480).",
    )
    venue = models.CharField(
        max_length=150,
        validators=[MinLengthValidator(3, "Venue must be at least 3 characters.")],
    )
    seat_limit = models.PositiveIntegerField(
        validators=[validate_positive_seats],
        help_text="Maximum participant capacity (1–500).",
    )
    registered_seats = models.PositiveIntegerField(default=0)
    description = models.TextField(
        validators=[MinLengthValidator(20, "Description must be at least 20 characters long.")]
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_workshops",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["session_date", "start_time", "title"]
        constraints = [
            models.UniqueConstraint(
                fields=["title", "session_date"],
                name="unique_workshop_title_per_date",
            )
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.session_date})"

    def get_absolute_url(self) -> str:
        return reverse("workshops:detail", kwargs={"pk": self.pk})

    def clean(self) -> None:
        super().clean()
        if self.seat_limit is not None and self.registered_seats > self.seat_limit:
            raise ValidationError(
                {
                    "seat_limit": (
                        f"Seat limit ({self.seat_limit}) cannot be smaller than "
                        f"currently confirmed seats ({self.registered_seats})."
                    )
                }
            )
        if self.start_time and self.duration_minutes:
            validate_academic_hours(self.start_time, self.duration_minutes)

    @property
    def end_time(self) -> time:
        start_dt = datetime.combine(self.session_date, self.start_time)
        return (start_dt + timedelta(minutes=self.duration_minutes)).time()

    @property
    def is_past(self) -> bool:
        return self.session_date < timezone.localdate()

    @property
    def is_today(self) -> bool:
        return self.session_date == timezone.localdate()

    @property
    def seats_remaining(self) -> int:
        return max(0, self.seat_limit - self.registered_seats)

    @property
    def occupancy_percent(self) -> int:
        if self.seat_limit <= 0:
            return 100
        return min(100, round((self.registered_seats / self.seat_limit) * 100))

    @property
    def schedule_badge(self) -> tuple[str, str]:
        if self.is_past:
            return ("Completed", "badge-muted")
        if self.is_today:
            return ("Today", "badge-accent")
        return ("Upcoming", "badge-primary")

    @property
    def capacity_badge(self) -> tuple[str, str]:
        if self.seats_remaining == 0:
            return ("Full", "badge-danger")
        if self.seats_remaining <= max(3, int(self.seat_limit * 0.2)):
            return (f"{self.seats_remaining} Left", "badge-warning")
        return (f"{self.seats_remaining} Seats Open", "badge-success")


class WorkshopProposal(models.Model):
    """A participant-submitted proposal for an upcoming departmental session."""

    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_DECLINED = "declined"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending Review"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_DECLINED, "Declined"),
    ]

    title = models.CharField(
        max_length=160,
        validators=[MinLengthValidator(5, "Proposal title must be at least 5 characters.")],
    )
    category = models.CharField(
        max_length=20,
        choices=Workshop.CATEGORY_CHOICES,
        default=Workshop.CATEGORY_WORKSHOP,
    )
    proposer_name = models.CharField(
        max_length=120,
        validators=[MinLengthValidator(2, "Proposer name is required.")],
    )
    proposer_email = models.EmailField(max_length=160)
    proposed_speaker = models.CharField(
        max_length=120,
        validators=[MinLengthValidator(2, "Proposed speaker name is required.")],
    )
    preferred_date = models.DateField()
    duration_minutes = models.PositiveIntegerField(
        default=90,
        validators=[validate_workshop_duration],
    )
    expected_seats = models.PositiveIntegerField(
        default=30,
        validators=[validate_positive_seats],
    )
    abstract = models.TextField(
        validators=[MinLengthValidator(30, "Abstract must be at least 30 characters long.")]
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    submitted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="workshop_proposals",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Proposal: {self.title} ({self.get_status_display()})"

    @property
    def status_badge_class(self) -> str:
        return {
            self.STATUS_PENDING: "badge-warning",
            self.STATUS_APPROVED: "badge-success",
            self.STATUS_DECLINED: "badge-danger",
        }.get(self.status, "badge-muted")


class SeatRegistration(models.Model):
    """Verified participant seat reservation linked to a workshop."""

    workshop = models.ForeignKey(
        Workshop,
        on_delete=models.CASCADE,
        related_name="registrations",
    )
    participant = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="seat_registrations",
    )
    reserved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-reserved_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["workshop", "participant"],
                name="unique_seat_per_participant",
            )
        ]

    def __str__(self) -> str:
        return f"{self.participant.username} -> {self.workshop.title}"
