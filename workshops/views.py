"""Views for workshop catalog, ORM CRUD, seat reservations, pagination, and proposals."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import transaction
from django.db.models import F, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import WorkshopForm, WorkshopProposalForm
from .models import SeatRegistration, Workshop, WorkshopProposal


def _paginate_queryset(request, queryset, per_page: int = 5):
    """Paginate a queryset safely, handling invalid or out-of-range page params."""
    paginator = Paginator(queryset, per_page)
    raw_page = request.GET.get("page")
    page_notice = None

    if raw_page is None or raw_page == "":
        page_obj = paginator.page(1)
    else:
        try:
            page_num = int(raw_page)
            if page_num < 1:
                page_notice = (
                    f"Page '{raw_page}' is out of range. Showing page 1 instead."
                )
                page_obj = paginator.page(1)
            else:
                page_obj = paginator.page(page_num)
        except (ValueError, TypeError, PageNotAnInteger):
            page_notice = (
                f"Invalid page parameter '{raw_page}'. Showing page 1 instead."
            )
            page_obj = paginator.page(1)
        except EmptyPage:
            page_notice = (
                f"Page {raw_page} exceeds available pages ({paginator.num_pages}). "
                f"Showing page {paginator.num_pages}."
            )
            page_obj = paginator.page(paginator.num_pages)

    return paginator, page_obj, page_notice


def workshop_list(request):
    """Display the paginated departmental workshop catalog with search and filters."""
    today = timezone.localdate()
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    timeframe = request.GET.get("timeframe", "all").strip()

    workshops = Workshop.objects.select_related("created_by").all()

    if query:
        workshops = workshops.filter(
            Q(title__icontains=query)
            | Q(speaker_name__icontains=query)
            | Q(venue__icontains=query)
            | Q(description__icontains=query)
        )

    valid_categories = {choice[0] for choice in Workshop.CATEGORY_CHOICES}
    if category in valid_categories:
        workshops = workshops.filter(category=category)
    else:
        category = ""

    if timeframe == "upcoming":
        workshops = workshops.filter(session_date__gte=today)
    elif timeframe == "past":
        workshops = workshops.filter(session_date__lt=today)
    else:
        timeframe = "all"

    paginator, page_obj, page_notice = _paginate_queryset(request, workshops, per_page=5)

    # Preserve filter parameters across pagination links
    query_params = request.GET.copy()
    query_params.pop("page", None)
    filter_querystring = query_params.urlencode()

    all_workshops = Workshop.objects.all()
    upcoming_qs = all_workshops.filter(session_date__gte=today)
    agg = upcoming_qs.aggregate(
        total_capacity=Sum("seat_limit"),
        total_registered=Sum("registered_seats"),
    )
    total_capacity = agg["total_capacity"] or 0
    total_registered = agg["total_registered"] or 0

    stats = {
        "total_workshops": all_workshops.count(),
        "upcoming_count": upcoming_qs.count(),
        "open_seats": max(0, total_capacity - total_registered),
        "pending_proposals": WorkshopProposal.objects.filter(
            status=WorkshopProposal.STATUS_PENDING
        ).count(),
    }

    return render(
        request,
        "workshops/workshop_list.html",
        {
            "page_obj": page_obj,
            "paginator": paginator,
            "page_notice": page_notice,
            "query": query,
            "selected_category": category,
            "selected_timeframe": timeframe,
            "category_choices": Workshop.CATEGORY_CHOICES,
            "filter_querystring": filter_querystring,
            "stats": stats,
        },
    )


def workshop_detail(request, pk: int):
    """Display full details for a single workshop record."""
    workshop = get_object_or_404(
        Workshop.objects.select_related("created_by"), pk=pk
    )
    is_registered = False
    if request.user.is_authenticated:
        is_registered = SeatRegistration.objects.filter(
            workshop=workshop, participant=request.user
        ).exists()

    return render(
        request,
        "workshops/workshop_detail.html",
        {
            "workshop": workshop,
            "is_registered": is_registered,
        },
    )


@login_required
def workshop_create(request):
    """Create a new workshop record via Django ORM."""
    initial = {}
    proposal_id = request.GET.get("from_proposal")
    source_proposal = None
    if proposal_id and proposal_id.isdigit():
        source_proposal = WorkshopProposal.objects.filter(pk=int(proposal_id)).first()
        if source_proposal:
            initial = {
                "title": source_proposal.title,
                "category": source_proposal.category,
                "speaker_name": source_proposal.proposed_speaker,
                "speaker_email": source_proposal.proposer_email,
                "session_date": source_proposal.preferred_date,
                "duration_minutes": source_proposal.duration_minutes,
                "seat_limit": source_proposal.expected_seats,
                "description": source_proposal.abstract,
            }

    if request.method == "POST":
        form = WorkshopForm(request.POST)
        if form.is_valid():
            workshop = form.save(commit=False)
            workshop.created_by = request.user
            workshop.save()
            if source_proposal and source_proposal.status == WorkshopProposal.STATUS_PENDING:
                source_proposal.status = WorkshopProposal.STATUS_APPROVED
                source_proposal.save(update_fields=["status"])
            messages.success(
                request, f"Workshop '{workshop.title}' has been scheduled."
            )
            return redirect("workshops:detail", pk=workshop.pk)
        messages.error(request, "Please correct the validation errors below.")
    else:
        form = WorkshopForm(initial=initial)

    return render(
        request,
        "workshops/workshop_form.html",
        {
            "form": form,
            "form_mode": "create",
            "page_heading": "Schedule New Workshop",
            "submit_label": "Create Workshop",
            "source_proposal": source_proposal,
        },
    )


@login_required
def workshop_update(request, pk: int):
    """Update an existing workshop record via Django ORM."""
    workshop = get_object_or_404(Workshop, pk=pk)

    if request.method == "POST":
        form = WorkshopForm(request.POST, instance=workshop)
        if form.is_valid():
            updated = form.save()
            messages.success(
                request, f"Workshop '{updated.title}' has been updated."
            )
            return redirect("workshops:detail", pk=updated.pk)
        messages.error(request, "Could not save changes. Please review the form errors.")
    else:
        form = WorkshopForm(instance=workshop)

    return render(
        request,
        "workshops/workshop_form.html",
        {
            "form": form,
            "workshop": workshop,
            "form_mode": "update",
            "page_heading": f"Edit Workshop: {workshop.title}",
            "submit_label": "Save Changes",
        },
    )


@login_required
def workshop_delete(request, pk: int):
    """Confirm and delete a workshop record via Django ORM."""
    workshop = get_object_or_404(Workshop, pk=pk)

    if request.method == "POST":
        title = workshop.title
        workshop.delete()
        messages.success(request, f"Workshop '{title}' has been removed.")
        return redirect("workshops:list")

    return render(
        request,
        "workshops/workshop_confirm_delete.html",
        {"workshop": workshop},
    )


@login_required
@require_POST
def toggle_seat_reservation(request, pk: int):
    """Reserve or release a participant seat safely within an atomic transaction."""
    with transaction.atomic():
        workshop = get_object_or_404(Workshop.objects.select_for_update(), pk=pk)
        if workshop.is_past:
            messages.warning(
                request, "Cannot modify seat reservations for a completed session."
            )
            return redirect("workshops:detail", pk=workshop.pk)

        existing = SeatRegistration.objects.filter(
            workshop=workshop, participant=request.user
        ).first()

        if existing:
            existing.delete()
            Workshop.objects.filter(pk=workshop.pk, registered_seats__gt=0).update(
                registered_seats=F("registered_seats") - 1
            )
            messages.info(
                request, f"Your seat reservation for '{workshop.title}' was cancelled."
            )
        else:
            if workshop.registered_seats >= workshop.seat_limit:
                messages.error(
                    request, "This workshop has reached maximum seat capacity."
                )
            else:
                SeatRegistration.objects.create(
                    workshop=workshop, participant=request.user
                )
                Workshop.objects.filter(pk=workshop.pk).update(
                    registered_seats=F("registered_seats") + 1
                )
                messages.success(
                    request, f"Seat confirmed for '{workshop.title}'!"
                )

    return redirect("workshops:detail", pk=pk)


def proposal_list(request):
    """List submitted workshop proposals with pagination."""
    proposals = WorkshopProposal.objects.select_related("submitted_by").all()
    paginator, page_obj, page_notice = _paginate_queryset(request, proposals, per_page=5)

    return render(
        request,
        "workshops/proposal_list.html",
        {
            "page_obj": page_obj,
            "paginator": paginator,
            "page_notice": page_notice,
        },
    )


def proposal_create(request):
    """Allow prospective participants to submit validated workshop proposals."""
    initial = {}
    if request.user.is_authenticated:
        initial = {
            "proposer_name": request.user.get_full_name().strip() or request.user.username,
            "proposer_email": request.user.email,
        }

    if request.method == "POST":
        form = WorkshopProposalForm(request.POST)
        if form.is_valid():
            proposal = form.save(commit=False)
            if request.user.is_authenticated:
                proposal.submitted_by = request.user
            proposal.save()
            messages.success(
                request,
                f"Proposal '{proposal.title}' submitted for coordinator review.",
            )
            return redirect("workshops:proposal_list")
        messages.error(
            request, "Please fix the validation errors in your proposal."
        )
    else:
        form = WorkshopProposalForm(initial=initial)

    return render(
        request,
        "workshops/proposal_form.html",
        {"form": form},
    )


@login_required
@require_POST
def proposal_update_status(request, pk: int, status: str):
    """Update proposal review status (approved or declined)."""
    proposal = get_object_or_404(WorkshopProposal, pk=pk)
    if status not in {WorkshopProposal.STATUS_APPROVED, WorkshopProposal.STATUS_DECLINED}:
        messages.error(request, "Invalid proposal status action.")
        return redirect("workshops:proposal_list")

    proposal.status = status
    proposal.save(update_fields=["status"])
    messages.success(
        request,
        f"Proposal '{proposal.title}' marked as {proposal.get_status_display()}.",
    )
    return redirect("workshops:proposal_list")
