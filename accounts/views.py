"""Views for user signup, authentication, and profile image management."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import PortalAuthenticationForm, ProfileUpdateForm, SignupForm
from .models import UserProfile


def signup_view(request):
    """Register a new participant/coordinator account with optional profile photo."""
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    if request.method == "POST":
        form = SignupForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"Welcome, {user.profile.display_name}! Your account has been created.",
            )
            return redirect("workshops:list")
        messages.error(request, "Please correct the highlighted errors in your signup form.")
    else:
        form = SignupForm()

    return render(request, "accounts/signup.html", {"form": form})


class PortalLoginView(auth_views.LoginView):
    """Login view using styled PortalAuthenticationForm."""

    template_name = "accounts/login.html"
    authentication_form = PortalAuthenticationForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(
            self.request,
            f"Signed in as {form.get_user().username}.",
        )
        return super().form_valid(form)


class PortalLogoutView(auth_views.LogoutView):
    """POST-only logout view."""

    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST" and request.user.is_authenticated:
            messages.info(request, "You have been signed out safely.")
        return super().dispatch(request, *args, **kwargs)


@login_required
def profile_view(request):
    """View and update user details and profile image."""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = ProfileUpdateForm(
            request.POST,
            request.FILES,
            instance=profile,
            user=request.user,
        )
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile and photo have been updated.")
            return redirect("accounts:profile")
        messages.error(request, "Could not update profile. Please review the form errors.")
    else:
        form = ProfileUpdateForm(instance=profile, user=request.user)

    registrations = request.user.seat_registrations.select_related("workshop").order_by(
        "workshop__session_date"
    )
    proposals = request.user.workshop_proposals.all()

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "profile": profile,
            "registrations": registrations,
            "proposals": proposals,
        },
    )
