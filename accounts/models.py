"""User profile model and lifecycle signals for account media management."""

import os
from uuid import uuid4

from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from .validators import validate_profile_image


def profile_image_upload_path(instance: "UserProfile", filename: str) -> str:
    """Generate a unique, collision-free upload path for profile images."""
    ext = os.path.splitext(filename)[1].lower() or ".png"
    return f"profile_images/user_{instance.user_id}_{uuid4().hex[:10]}{ext}"


class UserProfile(models.Model):
    """Extended profile storing department role, affiliation, and profile photo."""

    ROLE_PARTICIPANT = "participant"
    ROLE_SCHOLAR = "scholar"
    ROLE_FACULTY = "faculty"
    ROLE_COORDINATOR = "coordinator"

    ROLE_CHOICES = [
        (ROLE_PARTICIPANT, "Prospective Participant"),
        (ROLE_SCHOLAR, "Postgraduate / PhD Scholar"),
        (ROLE_FACULTY, "Faculty Member"),
        (ROLE_COORDINATOR, "Department Coordinator"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    department_role = models.CharField(
        max_length=24,
        choices=ROLE_CHOICES,
        default=ROLE_PARTICIPANT,
    )
    affiliation = models.CharField(
        max_length=150,
        blank=True,
        default="Postgraduate Computer Science Department",
    )
    bio = models.TextField(max_length=400, blank=True)
    profile_image = models.ImageField(
        upload_to=profile_image_upload_path,
        blank=True,
        null=True,
        validators=[validate_profile_image],
        help_text="Allowed formats: JPG, PNG, WEBP (max 2 MB).",
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.user.username} ({self.get_department_role_display()})"

    @property
    def display_name(self) -> str:
        full_name = self.user.get_full_name().strip()
        return full_name or self.user.username

    @property
    def initials(self) -> str:
        parts = [p[0].upper() for p in self.display_name.split() if p]
        return "".join(parts[:2]) or self.user.username[:2].upper()

    def remove_stored_image(self, image_name: str | None) -> None:
        """Delete an old profile image file from storage if it exists."""
        if image_name and self.profile_image.storage.exists(image_name):
            self.profile_image.storage.delete(image_name)


@receiver(post_save, sender=User)
def ensure_user_profile(sender, instance: User, created: bool, **kwargs) -> None:
    """Guarantee every User has an associated UserProfile."""
    if created:
        UserProfile.objects.get_or_create(user=instance)
