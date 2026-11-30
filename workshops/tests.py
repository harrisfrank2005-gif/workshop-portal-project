"""Automated tests for Workshop CRUD, ORM validations, proposals, and pagination."""

from datetime import time, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from workshops.models import SeatRegistration, Workshop, WorkshopProposal


class WorkshopPortalTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="coord_test",
            email="coord@university.edu",
            password="StrongPass2026!",
        )
        self.today = timezone.localdate()

    def _sample_workshop_payload(self, offset_days: int = 5, **overrides):
        data = {
            "title": "Compiler Design & SSA Optimization",
            "category": Workshop.CATEGORY_WORKSHOP,
            "speaker_name": "Dr. Anita Bose",
            "speaker_email": "anita.bose@university.edu",
            "speaker_affiliation": "Compilers Lab",
            "session_date": (self.today + timedelta(days=offset_days)).isoformat(),
            "start_time": "14:00",
            "duration_minutes": 90,
            "venue": "CS Lab 101",
            "seat_limit": 30,
            "description": "Hands-on lab building static single assignment IR optimizations.",
        }
        data.update(overrides)
        return data

    def test_crud_requires_auth_and_persists_via_orm(self):
        # Unauthenticated create redirects to login
        unauth_resp = self.client.get(reverse("workshops:create"))
        self.assertEqual(unauth_resp.status_code, 302)

        self.client.force_login(self.user)

        # Create
        create_resp = self.client.post(
            reverse("workshops:create"),
            data=self._sample_workshop_payload(),
        )
        workshop = Workshop.objects.get(title="Compiler Design & SSA Optimization")
        self.assertRedirects(
            create_resp, reverse("workshops:detail", kwargs={"pk": workshop.pk})
        )
        self.assertEqual(workshop.created_by, self.user)

        # Read
        detail_resp = self.client.get(
            reverse("workshops:detail", kwargs={"pk": workshop.pk})
        )
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, "Dr. Anita Bose")

        # Update
        update_resp = self.client.post(
            reverse("workshops:update", kwargs={"pk": workshop.pk}),
            data=self._sample_workshop_payload(
                venue="Turing Auditorium", seat_limit=45
            ),
        )
        self.assertRedirects(
            update_resp, reverse("workshops:detail", kwargs={"pk": workshop.pk})
        )
        workshop.refresh_from_db()
        self.assertEqual(workshop.venue, "Turing Auditorium")
        self.assertEqual(workshop.seat_limit, 45)

        # Delete
        delete_resp = self.client.post(
            reverse("workshops:delete", kwargs={"pk": workshop.pk})
        )
        self.assertRedirects(delete_resp, reverse("workshops:list"))
        self.assertFalse(Workshop.objects.filter(pk=workshop.pk).exists())

    def test_workshop_validation_rules(self):
        self.client.force_login(self.user)

        # Past date rejected
        past_resp = self.client.post(
            reverse("workshops:create"),
            data=self._sample_workshop_payload(offset_days=-2),
        )
        self.assertEqual(past_resp.status_code, 200)
        self.assertContains(past_resp, "Session date cannot be in the past")

        # Zero seats rejected
        zero_seat_resp = self.client.post(
            reverse("workshops:create"),
            data=self._sample_workshop_payload(seat_limit=0),
        )
        self.assertEqual(zero_seat_resp.status_code, 200)
        self.assertContains(zero_seat_resp, "Seat capacity must be at least 1")

        # Logical end time past 22:30 rejected
        late_resp = self.client.post(
            reverse("workshops:create"),
            data=self._sample_workshop_payload(
                start_time="20:30", duration_minutes=180
            ),
        )
        self.assertEqual(late_resp.status_code, 200)
        self.assertContains(late_resp, "22:30")

    def test_seat_reservation_respects_capacity(self):
        workshop = Workshop.objects.create(
            title="Tiny Capacity Seminar",
            category=Workshop.CATEGORY_SEMINAR,
            speaker_name="Prof. Rao",
            speaker_email="rao@university.edu",
            session_date=self.today + timedelta(days=4),
            start_time=time(15, 0),
            duration_minutes=60,
            venue="Room 12",
            seat_limit=1,
            description="Focused seminar on formal verification methods in systems.",
            created_by=self.user,
        )
        other_user = User.objects.create_user(
            username="student2",
            email="student2@university.edu",
            password="StrongPass2026!",
        )

        self.client.force_login(self.user)
        self.client.post(reverse("workshops:toggle_reserve", kwargs={"pk": workshop.pk}))
        workshop.refresh_from_db()
        self.assertEqual(workshop.registered_seats, 1)
        self.assertTrue(
            SeatRegistration.objects.filter(
                workshop=workshop, participant=self.user
            ).exists()
        )

        # Second user cannot exceed seat_limit=1
        self.client.force_login(other_user)
        self.client.post(reverse("workshops:toggle_reserve", kwargs={"pk": workshop.pk}))
        workshop.refresh_from_db()
        self.assertEqual(workshop.registered_seats, 1)
        self.assertFalse(
            SeatRegistration.objects.filter(
                workshop=workshop, participant=other_user
            ).exists()
        )

    def test_pagination_and_out_of_range_handling(self):
        for idx in range(12):
            Workshop.objects.create(
                title=f"Systems Session #{idx + 1}",
                category=Workshop.CATEGORY_WORKSHOP,
                speaker_name=f"Speaker {idx + 1}",
                speaker_email=f"speaker{idx + 1}@university.edu",
                session_date=self.today + timedelta(days=idx + 1),
                start_time=time(14, 0),
                duration_minutes=90,
                venue=f"Lab {idx + 1}",
                seat_limit=30,
                description="Detailed hands-on departmental computer science session.",
                created_by=self.user,
            )

        # Page 1 has 5 items
        p1 = self.client.get(reverse("workshops:list"))
        self.assertEqual(p1.status_code, 200)
        self.assertEqual(len(p1.context["page_obj"]), 5)
        self.assertEqual(p1.context["paginator"].num_pages, 3)

        # Page 3 has 2 items
        p3 = self.client.get(reverse("workshops:list") + "?page=3")
        self.assertEqual(p3.status_code, 200)
        self.assertEqual(len(p3.context["page_obj"]), 2)

        # Out-of-range page gracefully clamps to last page with notice
        p_high = self.client.get(reverse("workshops:list") + "?page=99")
        self.assertEqual(p_high.status_code, 200)
        self.assertEqual(p_high.context["page_obj"].number, 3)
        self.assertIsNotNone(p_high.context["page_notice"])

        # Non-integer page gracefully falls back to page 1 with notice
        p_bad = self.client.get(reverse("workshops:list") + "?page=abc")
        self.assertEqual(p_bad.status_code, 200)
        self.assertEqual(p_bad.context["page_obj"].number, 1)
        self.assertIsNotNone(p_bad.context["page_notice"])

    def test_proposal_submission_and_validation(self):
        invalid_resp = self.client.post(
            reverse("workshops:proposal_create"),
            data={
                "title": "Short",
                "category": Workshop.CATEGORY_COLLOQUIUM,
                "proposer_name": "Neha",
                "proposer_email": "not-an-email",
                "proposed_speaker": "Dr. X",
                "preferred_date": (self.today - timedelta(days=1)).isoformat(),
                "duration_minutes": 10,
                "expected_seats": 0,
                "abstract": "Too short",
            },
        )
        self.assertEqual(invalid_resp.status_code, 200)
        self.assertEqual(WorkshopProposal.objects.count(), 0)

        valid_resp = self.client.post(
            reverse("workshops:proposal_create"),
            data={
                "title": "Graph Neural Networks for Molecular Docking",
                "category": Workshop.CATEGORY_COLLOQUIUM,
                "proposer_name": "Neha Iyer",
                "proposer_email": "neha.iyer@university.edu",
                "proposed_speaker": "Dr. Vikram Patel",
                "preferred_date": (self.today + timedelta(days=14)).isoformat(),
                "duration_minutes": 90,
                "expected_seats": 40,
                "abstract": "An end-to-end walkthrough of equivariant message passing networks and benchmarks.",
            },
        )
        self.assertRedirects(valid_resp, reverse("workshops:proposal_list"))
        self.assertEqual(WorkshopProposal.objects.count(), 1)
