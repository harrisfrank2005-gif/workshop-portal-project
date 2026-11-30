"""Forms for user registration, authentication, and profile image management."""

from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import UserProfile
from .validators import validate_profile_image


def _image_widget_attrs() -> dict[str, str]:
    max_bytes = getattr(settings, "MAX_PROFILE_IMAGE_BYTES", 2 * 1024 * 1024)
    return {
        "class": "form-input file-input",
        "accept": ".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp",
        "data-max-bytes": str(max_bytes),
        "data-allowed-exts": ".jpg,.jpeg,.png,.webp",
    }


class SignupForm(UserCreationForm):
    """Participant/coordinator signup form with profile photo upload."""

    first_name = forms.CharField(
        max_length=80,
        required=True,
        widget=forms.TextInput(
            attrs={"class": "form-input", "placeholder": "e.g. Aisha", "required": True}
        ),
    )
    last_name = forms.CharField(
        max_length=80,
        required=True,
        widget=forms.TextInput(
            attrs={"class": "form-input", "placeholder": "e.g. Verma", "required": True}
        ),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(
            attrs={
                "class": "form-input",
                "placeholder": "aisha.verma@university.edu",
                "required": True,
            }
        ),
    )
    department_role = forms.ChoiceField(
        choices=UserProfile.ROLE_CHOICES,
        initial=UserProfile.ROLE_PARTICIPANT,
        widget=forms.Select(attrs={"class": "form-input"}),
    )
    affiliation = forms.CharField(
        max_length=150,
        required=False,
        initial="Postgraduate Computer Science Department",
        widget=forms.TextInput(
            attrs={
                "class": "form-input",
                "placeholder": "Department or Lab Affiliation",
            }
        ),
    )
    profile_image = forms.FileField(
        required=False,
        validators=[validate_profile_image],
        help_text="Optional profile photo (JPG, PNG, or WEBP; max 2 MB).",
        widget=forms.FileInput(attrs=_image_widget_attrs()),
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "password1",
            "password2",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-input", "placeholder": "Choose a unique username", "required": True}
        )
        self.fields["password1"].widget.attrs.update(
            {"class": "form-input", "placeholder": "Create a strong password", "required": True}
        )
        self.fields["password2"].widget.attrs.update(
            {"class": "form-input", "placeholder": "Repeat password", "required": True}
        )

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit: bool = True) -> User:
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        if commit:
            user.save()
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.department_role = self.cleaned_data["department_role"]
            profile.affiliation = (
                self.cleaned_data.get("affiliation", "").strip()
                or "Postgraduate Computer Science Department"
            )
            uploaded_image = self.cleaned_data.get("profile_image")
            if uploaded_image:
                profile.profile_image = uploaded_image
            profile.save()
        return user


class PortalAuthenticationForm(AuthenticationForm):
    """Styled login form."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-input", "placeholder": "Enter username", "required": True}
        )
        self.fields["password"].widget.attrs.update(
            {"class": "form-input", "placeholder": "Enter password", "required": True}
        )


class ProfileUpdateForm(forms.ModelForm):
    """Form for viewing and updating user info and replacing profile photo."""

    first_name = forms.CharField(
        max_length=80,
        required=True,
        widget=forms.TextInput(attrs={"class": "form-input", "required": True}),
    )
    last_name = forms.CharField(
        max_length=80,
        required=True,
        widget=forms.TextInput(attrs={"class": "form-input", "required": True}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"class": "form-input", "required": True}),
    )
    profile_image = forms.FileField(
        required=False,
        validators=[validate_profile_image],
        help_text="Upload a new JPG, PNG, or WEBP photo (max 2 MB) to replace your current image.",
        widget=forms.FileInput(attrs=_image_widget_attrs()),
    )
    remove_image = forms.BooleanField(
        required=False,
        label="Remove current profile photo",
        widget=forms.CheckboxInput(attrs={"class": "form-checkbox"}),
    )

    class Meta:
        model = UserProfile
        fields = ("department_role", "affiliation", "bio", "profile_image")
        widgets = {
            "department_role": forms.Select(attrs={"class": "form-input"}),
            "affiliation": forms.TextInput(
                attrs={"class": "form-input", "placeholder": "Department or Research Group"}
            ),
            "bio": forms.Textarea(
                attrs={
                    "class": "form-input",
                    "rows": 3,
                    "placeholder": "Research interests or workshop topics...",
                    "maxlength": "400",
                }
            ),
        }

    def __init__(self, *args, user: User, **kwargs):
        self.user = user
        instance = kwargs.get("instance")
        self._previous_image_name = (
            instance.profile_image.name
            if instance and instance.profile_image
            else None
        )
        super().__init__(*args, **kwargs)
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name
        self.fields["email"].initial = user.email

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("Another user is already registered with this email.")
        return email

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("profile_image") and cleaned.get("remove_image"):
            raise forms.ValidationError(
                "Please either upload a replacement photo or select 'Remove current profile photo', not both."
            )
        return cleaned

    def save(self, commit: bool = True) -> UserProfile:
        old_image_name = self._previous_image_name
        new_image = self.cleaned_data.get("profile_image")
        remove_image = self.cleaned_data.get("remove_image")

        profile = super().save(commit=False)
        self.user.first_name = self.cleaned_data["first_name"].strip()
        self.user.last_name = self.cleaned_data["last_name"].strip()
        self.user.email = self.cleaned_data["email"]

        if remove_image:
            profile.profile_image = None
        elif new_image:
            profile.profile_image = new_image

        if commit:
            self.user.save()
            profile.save()
            if (remove_image or new_image) and old_image_name:
                if not profile.profile_image or profile.profile_image.name != old_image_name:
                    profile.remove_stored_image(old_image_name)

        return profile
