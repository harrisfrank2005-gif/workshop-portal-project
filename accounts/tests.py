"""Automated tests for authentication, signup, and profile image validation."""

import io
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image


def _make_test_image(name: str = "avatar.png", fmt: str = "PNG", size=(40, 40)) -> SimpleUploadedFile:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(30, 90, 200))
    img.save(buf, format=fmt)
    buf.seek(0)
    content_type = {
        "PNG": "image/png",
        "JPEG": "image/jpeg",
        "WEBP": "image/webp",
    }[fmt]
    return SimpleUploadedFile(name, buf.read(), content_type=content_type)


class AccountsFlowTests(TestCase):
    def setUp(self):
        self.temp_media = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_signup_with_valid_profile_image(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            img = _make_test_image("me.png", "PNG")
            resp = self.client.post(
                reverse("accounts:signup"),
                data={
                    "username": "priya_cs",
                    "first_name": "Priya",
                    "last_name": "Sharma",
                    "email": "priya@university.edu",
                    "department_role": "scholar",
                    "affiliation": "AI Lab",
                    "profile_image": img,
                    "password1": "StrongPass2026!",
                    "password2": "StrongPass2026!",
                },
            )
            self.assertRedirects(resp, reverse("workshops:list"))
            user = User.objects.get(username="priya_cs")
            self.assertTrue(bool(user.profile.profile_image))
            self.assertTrue(user.profile.profile_image.name.endswith(".png"))

    def test_signup_rejects_invalid_extension_and_spoofed_file(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            bad_ext = SimpleUploadedFile("notes.txt", b"hello", content_type="text/plain")
            resp = self.client.post(
                reverse("accounts:signup"),
                data={
                    "username": "bad_ext_user",
                    "first_name": "Test",
                    "last_name": "User",
                    "email": "bad1@university.edu",
                    "department_role": "participant",
                    "profile_image": bad_ext,
                    "password1": "StrongPass2026!",
                    "password2": "StrongPass2026!",
                },
            )
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(User.objects.filter(username="bad_ext_user").exists())
            self.assertContains(resp, "Unsupported image extension")

            spoofed_png = SimpleUploadedFile("fake.png", b"not-an-image", content_type="image/png")
            resp2 = self.client.post(
                reverse("accounts:signup"),
                data={
                    "username": "spoof_user",
                    "first_name": "Test",
                    "last_name": "User",
                    "email": "bad2@university.edu",
                    "department_role": "participant",
                    "profile_image": spoofed_png,
                    "password1": "StrongPass2026!",
                    "password2": "StrongPass2026!",
                },
            )
            self.assertEqual(resp2.status_code, 200)
            self.assertFalse(User.objects.filter(username="spoof_user").exists())
            self.assertContains(resp2, "not a valid image")

    @override_settings(MAX_PROFILE_IMAGE_BYTES=50, MAX_PROFILE_IMAGE_SIZE_MB=0)
    def test_profile_image_rejects_oversized_file(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            big_img = _make_test_image("big.webp", "WEBP", size=(120, 120))
            resp = self.client.post(
                reverse("accounts:signup"),
                data={
                    "username": "oversized_user",
                    "first_name": "Big",
                    "last_name": "Image",
                    "email": "big@university.edu",
                    "department_role": "participant",
                    "profile_image": big_img,
                    "password1": "StrongPass2026!",
                    "password2": "StrongPass2026!",
                },
            )
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, "exceeds the maximum allowed size")

    def test_profile_view_replace_image_and_logout(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            user = User.objects.create_user(
                username="tester",
                email="tester@university.edu",
                password="StrongPass2026!",
                first_name="Sam",
                last_name="Lee",
            )
            self.client.force_login(user)

            img1 = _make_test_image("first.jpg", "JPEG")
            resp = self.client.post(
                reverse("accounts:profile"),
                data={
                    "first_name": "Sam",
                    "last_name": "Lee",
                    "email": "tester@university.edu",
                    "department_role": "faculty",
                    "affiliation": "CS Dept",
                    "bio": "Systems research",
                    "profile_image": img1,
                },
            )
            self.assertRedirects(resp, reverse("accounts:profile"))
            user.refresh_from_db()
            first_name = user.profile.profile_image.name
            self.assertTrue(user.profile.profile_image.storage.exists(first_name))

            img2 = _make_test_image("second.webp", "WEBP")
            self.client.post(
                reverse("accounts:profile"),
                data={
                    "first_name": "Sam",
                    "last_name": "Lee",
                    "email": "tester@university.edu",
                    "department_role": "faculty",
                    "affiliation": "CS Dept",
                    "bio": "Systems research",
                    "profile_image": img2,
                },
            )
            user.refresh_from_db()
            second_name = user.profile.profile_image.name
            self.assertNotEqual(first_name, second_name)
            self.assertFalse(user.profile.profile_image.storage.exists(first_name))
            self.assertTrue(user.profile.profile_image.storage.exists(second_name))

            logout_resp = self.client.post(reverse("accounts:logout"))
            self.assertRedirects(logout_resp, reverse("workshops:list"))
