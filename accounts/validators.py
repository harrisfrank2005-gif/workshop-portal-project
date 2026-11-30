"""Custom validators for user profile media uploads."""

from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError


ALLOWED_PILLOW_FORMATS = {"JPEG", "PNG", "WEBP"}


def validate_profile_image(uploaded_file) -> None:
    """Validate uploaded profile image extension, size, and actual image binary."""
    if not uploaded_file:
        return

    filename = getattr(uploaded_file, "name", "")
    ext = Path(filename).suffix.lower()
    allowed_exts = getattr(
        settings, "ALLOWED_PROFILE_IMAGE_EXTENSIONS", {".jpg", ".jpeg", ".png", ".webp"}
    )
    if ext not in allowed_exts:
        allowed_display = ", ".join(sorted(e.lstrip(".").upper() for e in allowed_exts))
        raise ValidationError(
            f"Unsupported image extension '{ext or 'none'}'. Allowed formats: {allowed_display}."
        )

    max_bytes = getattr(settings, "MAX_PROFILE_IMAGE_BYTES", 2 * 1024 * 1024)
    max_mb = getattr(settings, "MAX_PROFILE_IMAGE_SIZE_MB", 2)
    file_size = getattr(uploaded_file, "size", None)
    if file_size is not None and file_size > max_bytes:
        raise ValidationError(
            f"Profile image exceeds the maximum allowed size of {max_mb} MB."
        )

    # Verify image contents using Pillow to prevent spoofed file extensions
    try:
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(0)
        with Image.open(uploaded_file) as img:
            img_format = (img.format or "").upper()
            img.verify()
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(0)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError(
            "Uploaded file is not a valid image or is corrupted."
        ) from exc

    if img_format not in ALLOWED_PILLOW_FORMATS:
        raise ValidationError(
            f"Unsupported image encoding '{img_format or 'unknown'}'. Please upload JPG, PNG, or WEBP."
        )
