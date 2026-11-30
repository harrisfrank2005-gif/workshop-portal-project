"""Django forms with client-side HTML5 attrs and server-side domain validation."""

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Workshop, WorkshopProposal
from .validators import (
    MAX_DURATION_MINUTES,
    MAX_SEAT_LIMIT,
    MIN_DURATION_MINUTES,
    validate_academic_hours,
    validate_upcoming_session_date,
)


class WorkshopForm(forms.ModelForm):
    """Create and update form for departmental workshops."""

    class Meta:
        model = Workshop
        fields = [
            "title",
            "category",
            "speaker_name",
            "speaker_email",
            "speaker_affiliation",
            "session_date",
            "start_time",
            "duration_minutes",
            "venue",
            "seat_limit",
            "description",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "e.g. Distributed Systems & Consensus Lab",
                    "minlength": "5",
                    "maxlength": "160",
                    "required": True,
                }
            ),
            "category": forms.Select(attrs={"class": "form-input", "required": True}),
            "speaker_name": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "e.g. Dr. Kavita Rao",
                    "minlength": "2",
                    "required": True,
                }
            ),
            "speaker_email": forms.EmailInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "speaker@cs.university.edu",
                    "required": True,
                }
            ),
            "speaker_affiliation": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Research Lab / Department / Industry",
                }
            ),
            "session_date": forms.DateInput(
                attrs={
                    "class": "form-input",
                    "type": "date",
                    "required": True,
                }
            ),
            "start_time": forms.TimeInput(
                attrs={
                    "class": "form-input",
                    "type": "time",
                    "required": True,
                }
            ),
            "duration_minutes": forms.NumberInput(
                attrs={
                    "class": "form-input",
                    "min": str(MIN_DURATION_MINUTES),
                    "max": str(MAX_DURATION_MINUTES),
                    "step": "5",
                    "required": True,
                }
            ),
            "venue": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "e.g. Turing Seminar Hall, CS Block B",
                    "minlength": "3",
                    "required": True,
                }
            ),
            "seat_limit": forms.NumberInput(
                attrs={
                    "class": "form-input",
                    "min": "1",
                    "max": str(MAX_SEAT_LIMIT),
                    "required": True,
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-input",
                    "rows": 4,
                    "minlength": "20",
                    "placeholder": "Prerequisites, hands-on topics covered, and learning outcomes...",
                    "required": True,
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        today_iso = timezone.localdate().isoformat()
        if not self.instance.pk:
            self.fields["session_date"].widget.attrs["min"] = today_iso

    def clean_title(self) -> str:
        return self.cleaned_data["title"].strip()

    def clean_speaker_name(self) -> str:
        return self.cleaned_data["speaker_name"].strip()

    def clean_speaker_email(self) -> str:
        return self.cleaned_data["speaker_email"].strip().lower()

    def clean_venue(self) -> str:
        return self.cleaned_data["venue"].strip()

    def clean_description(self) -> str:
        return self.cleaned_data["description"].strip()

    def clean_session_date(self):
        session_date = self.cleaned_data["session_date"]
        # Enforce future/today date for new workshops or when changing date on an update
        if not self.instance.pk or session_date != self.instance.session_date:
            validate_upcoming_session_date(session_date)
        return session_date

    def clean(self):
        cleaned = super().clean()
        title = cleaned.get("title")
        session_date = cleaned.get("session_date")
        start_time = cleaned.get("start_time")
        duration = cleaned.get("duration_minutes")

        if start_time and duration:
            try:
                validate_academic_hours(start_time, duration)
            except ValidationError as exc:
                self.add_error("duration_minutes", exc)

        if title and session_date:
            dup_qs = Workshop.objects.filter(
                title__iexact=title, session_date=session_date
            )
            if self.instance.pk:
                dup_qs = dup_qs.exclude(pk=self.instance.pk)
            if dup_qs.exists():
                raise ValidationError(
                    "A workshop with this title is already scheduled on the selected date."
                )

        return cleaned


class WorkshopProposalForm(forms.ModelForm):
    """Participant proposal submission form with strict client and server validation."""

    class Meta:
        model = WorkshopProposal
        fields = [
            "title",
            "category",
            "proposer_name",
            "proposer_email",
            "proposed_speaker",
            "preferred_date",
            "duration_minutes",
            "expected_seats",
            "abstract",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Proposed session title",
                    "minlength": "5",
                    "required": True,
                }
            ),
            "category": forms.Select(attrs={"class": "form-input", "required": True}),
            "proposer_name": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Your full name",
                    "minlength": "2",
                    "required": True,
                }
            ),
            "proposer_email": forms.EmailInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "you@university.edu",
                    "required": True,
                }
            ),
            "proposed_speaker": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Proposed speaker or instructor",
                    "minlength": "2",
                    "required": True,
                }
            ),
            "preferred_date": forms.DateInput(
                attrs={
                    "class": "form-input",
                    "type": "date",
                    "required": True,
                }
            ),
            "duration_minutes": forms.NumberInput(
                attrs={
                    "class": "form-input",
                    "min": str(MIN_DURATION_MINUTES),
                    "max": str(MAX_DURATION_MINUTES),
                    "step": "15",
                    "required": True,
                }
            ),
            "expected_seats": forms.NumberInput(
                attrs={
                    "class": "form-input",
                    "min": "1",
                    "max": str(MAX_SEAT_LIMIT),
                    "required": True,
                }
            ),
            "abstract": forms.Textarea(
                attrs={
                    "class": "form-input",
                    "rows": 4,
                    "minlength": "30",
                    "placeholder": "Describe the technical scope, target audience, and required lab setup...",
                    "required": True,
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["preferred_date"].widget.attrs["min"] = (
            timezone.localdate().isoformat()
        )

    def clean_preferred_date(self):
        preferred_date = self.cleaned_data["preferred_date"]
        validate_upcoming_session_date(preferred_date)
        return preferred_date

    def clean_proposer_email(self) -> str:
        return self.cleaned_data["proposer_email"].strip().lower()
