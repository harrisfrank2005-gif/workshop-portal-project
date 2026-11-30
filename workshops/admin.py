from django.contrib import admin

from .models import SeatRegistration, Workshop, WorkshopProposal


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "speaker_name",
        "session_date",
        "venue",
        "registered_seats",
        "seat_limit",
    )
    list_filter = ("category", "session_date")
    search_fields = ("title", "speaker_name", "venue", "description")
    date_hierarchy = "session_date"


@admin.register(WorkshopProposal)
class WorkshopProposalAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "proposer_name",
        "proposed_speaker",
        "preferred_date",
        "status",
    )
    list_filter = ("status", "category")
    search_fields = ("title", "proposer_name", "proposer_email", "proposed_speaker")


@admin.register(SeatRegistration)
class SeatRegistrationAdmin(admin.ModelAdmin):
    list_display = ("workshop", "participant", "reserved_at")
    search_fields = ("workshop__title", "participant__username")
