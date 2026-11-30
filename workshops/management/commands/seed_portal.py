"""Seed realistic Postgraduate CS Department workshops, proposals, and demo users."""

from datetime import time, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import UserProfile
from workshops.models import Workshop, WorkshopProposal


class Command(BaseCommand):
    help = "Populate sample workshops, proposals, and demo user accounts idempotently."

    def handle(self, *args, **options):
        today = timezone.localdate()

        coordinator, coord_created = User.objects.get_or_create(
            username="coordinator",
            defaults={
                "first_name": "Dr. Meera",
                "last_name": "Nair",
                "email": "coordinator@cs.university.edu",
                "is_staff": True,
            },
        )
        if coord_created:
            coordinator.set_password("PortalCoord2026!")
            coordinator.save()
        coord_profile, _ = UserProfile.objects.get_or_create(user=coordinator)
        coord_profile.department_role = UserProfile.ROLE_COORDINATOR
        coord_profile.affiliation = "Postgraduate Computer Science Department"
        coord_profile.bio = "Faculty coordinator for postgraduate workshops and colloquia."
        coord_profile.save()

        participant, part_created = User.objects.get_or_create(
            username="arjun_pg",
            defaults={
                "first_name": "Arjun",
                "last_name": "Menon",
                "email": "arjun.menon@cs.university.edu",
            },
        )
        if part_created:
            participant.set_password("PortalUser2026!")
            participant.save()
        part_profile, _ = UserProfile.objects.get_or_create(user=participant)
        part_profile.department_role = UserProfile.ROLE_SCHOLAR
        part_profile.affiliation = "Systems & ML Lab"
        part_profile.save()

        workshop_specs = [
            {
                "title": "Distributed Consensus & Raft Implementation Lab",
                "category": Workshop.CATEGORY_WORKSHOP,
                "speaker_name": "Dr. Kavita Rao",
                "speaker_email": "kavita.rao@cs.university.edu",
                "speaker_affiliation": "Distributed Systems Group",
                "offset_days": 3,
                "start_time": time(14, 0),
                "duration_minutes": 120,
                "venue": "Turing Systems Lab (CS-204)",
                "seat_limit": 35,
                "registered_seats": 29,
                "description": (
                    "Hands-on implementation of leader election, log replication, and fault-injection "
                    "testing in Python/Go. Bring a laptop with Docker or Python 3.12+ installed."
                ),
            },
            {
                "title": "Zero-Knowledge Proofs in Modern Cryptography",
                "category": Workshop.CATEGORY_COLLOQUIUM,
                "speaker_name": "Prof. Siddharth Kulkarni",
                "speaker_email": "s.kulkarni@iisc-example.edu",
                "speaker_affiliation": "Applied Cryptography Lab",
                "offset_days": 6,
                "start_time": time(16, 0),
                "duration_minutes": 90,
                "venue": "Ramanujan Auditorium",
                "seat_limit": 80,
                "registered_seats": 46,
                "description": (
                    "Research colloquium surveying zk-SNARKs, STARKs, polynomial commitment schemes, "
                    "and verifiable computation trade-offs in privacy-preserving protocols."
                ),
            },
            {
                "title": "CUDA Kernel Optimization & GPU Memory Coalescing",
                "category": Workshop.CATEGORY_WORKSHOP,
                "speaker_name": "Ananya Deshmukh",
                "speaker_email": "ananya.d@gpu-research.org",
                "speaker_affiliation": "High-Performance Computing Lab",
                "offset_days": 9,
                "start_time": time(10, 30),
                "duration_minutes": 150,
                "venue": "GPU Cluster Studio (CS-108)",
                "seat_limit": 24,
                "registered_seats": 24,
                "description": (
                    "Deep dive into shared memory bank conflicts, warp divergence, and roofline profiling "
                    "using Nsight Compute on matrix multiplication kernels."
                ),
            },
            {
                "title": "Formal Verification of Concurrent Rust Programs",
                "category": Workshop.CATEGORY_SEMINAR,
                "speaker_name": "Dr. Henrik Lindqvist",
                "speaker_email": "hlindqvist@formal-systems.edu",
                "speaker_affiliation": "Programming Languages Seminar",
                "offset_days": 12,
                "start_time": time(15, 0),
                "duration_minutes": 75,
                "venue": "Lovelace Seminar Room",
                "seat_limit": 45,
                "registered_seats": 18,
                "description": (
                    "Using separation logic and model checking tools (Kani and Prusti) to verify memory "
                    "safety and deadlock freedom in lock-free data structures."
                ),
            },
            {
                "title": "Retrieval-Augmented Generation & Hybrid Vector Indexing",
                "category": Workshop.CATEGORY_WORKSHOP,
                "speaker_name": "Rohan Chatterjee",
                "speaker_email": "rohan.c@nlp-lab.edu",
                "speaker_affiliation": "Information Retrieval Lab",
                "offset_days": 15,
                "start_time": time(14, 0),
                "duration_minutes": 120,
                "venue": "AI & Data Science Lab (CS-301)",
                "seat_limit": 40,
                "registered_seats": 33,
                "description": (
                    "Build an end-to-end hybrid BM25 + HNSW dense retrieval pipeline with evaluation "
                    "metrics (MRR, nDCG, faithfulness) for domain-specific scientific corpora."
                ),
            },
            {
                "title": "eBPF Observability & Linux Kernel Tracing",
                "category": Workshop.CATEGORY_WORKSHOP,
                "speaker_name": "Vikramaditya Sen",
                "speaker_email": "v.sen@kernel-ops.io",
                "speaker_affiliation": "Systems Engineering Group",
                "offset_days": 19,
                "start_time": time(11, 0),
                "duration_minutes": 120,
                "venue": "Turing Systems Lab (CS-204)",
                "seat_limit": 30,
                "registered_seats": 12,
                "description": (
                    "Write custom kprobes, tracepoints, and XDP packet filters to diagnose tail latency "
                    "and network bottlenecks in Linux production kernels."
                ),
            },
            {
                "title": "Mechanistic Interpretability of Transformer Circuits",
                "category": Workshop.CATEGORY_COLLOQUIUM,
                "speaker_name": "Dr. Priya Subramanian",
                "speaker_email": "priya.sub@ml-institute.edu",
                "speaker_affiliation": "Foundation Models Colloquium",
                "offset_days": 23,
                "start_time": time(16, 30),
                "duration_minutes": 90,
                "venue": "Ramanujan Auditorium",
                "seat_limit": 90,
                "registered_seats": 54,
                "description": (
                    "Investigating induction heads, sparse autoencoders, and feature superposition in "
                    "small language models with live activation patching demonstrations."
                ),
            },
            {
                "title": "Compiler Passes with MLIR & LLVM IR",
                "category": Workshop.CATEGORY_WORKSHOP,
                "speaker_name": "Nikhil Joshi",
                "speaker_email": "nikhil.joshi@compilers.edu",
                "speaker_affiliation": "Compilers & Architecture Lab",
                "offset_days": 27,
                "start_time": time(14, 0),
                "duration_minutes": 150,
                "venue": "CS Research Lab 2",
                "seat_limit": 28,
                "registered_seats": 19,
                "description": (
                    "Hands-on tutorial on defining custom MLIR dialects, lowering tensor operations, "
                    "and running loop tiling optimizations targeting LLVM."
                ),
            },
            {
                "title": "Byzantine Fault Tolerance in Permissioned Ledgers",
                "category": Workshop.CATEGORY_SEMINAR,
                "speaker_name": "Prof. Elena Georgiou",
                "speaker_email": "e.georgiou@dist-sec.edu",
                "speaker_affiliation": "Security & Consensus Series",
                "offset_days": 31,
                "start_time": time(15, 30),
                "duration_minutes": 60,
                "venue": "Lovelace Seminar Room",
                "seat_limit": 50,
                "registered_seats": 21,
                "description": (
                    "Comparing HotStuff, Tendermint, and PBFT message complexities under partial "
                    "synchrony and adversarial network partitions."
                ),
            },
            {
                "title": "PostgreSQL Internals: MVCC, Vacuum & Query Planners",
                "category": Workshop.CATEGORY_WORKSHOP,
                "speaker_name": "Deepak Verma",
                "speaker_email": "deepak.v@db-internals.org",
                "speaker_affiliation": "Database Systems Group",
                "offset_days": 36,
                "start_time": time(10, 0),
                "duration_minutes": 120,
                "venue": "AI & Data Science Lab (CS-301)",
                "seat_limit": 40,
                "registered_seats": 15,
                "description": (
                    "Practical walkthrough of tuple visibility, WAL checkpoints, index-only scans, and "
                    "reading EXPLAIN (ANALYZE, BUFFERS) plans."
                ),
            },
            {
                "title": "Postgraduate Research Methodology & Reproducible Artifacts",
                "category": Workshop.CATEGORY_SEMINAR,
                "speaker_name": "Dr. Meera Nair",
                "speaker_email": "coordinator@cs.university.edu",
                "speaker_affiliation": "Postgraduate CS Department",
                "offset_days": 0,
                "start_time": time(17, 0),
                "duration_minutes": 60,
                "venue": "CS Seminar Hall A",
                "seat_limit": 60,
                "registered_seats": 48,
                "description": (
                    "Departmental orientation on artifact evaluation standards, deterministic experiment "
                    "tracking, and reproducible benchmarking pipelines."
                ),
            },
            {
                "title": "Static Taint Analysis for Web Applications",
                "category": Workshop.CATEGORY_COLLOQUIUM,
                "speaker_name": "Dr. Farhan Ahmed",
                "speaker_email": "farhan.a@appsec-lab.edu",
                "speaker_affiliation": "Software Security Lab",
                "offset_days": -7,
                "start_time": time(15, 0),
                "duration_minutes": 90,
                "venue": "Lovelace Seminar Room",
                "seat_limit": 45,
                "registered_seats": 41,
                "description": (
                    "Past colloquium covering inter-procedural dataflow graphs, sanitizer modeling, "
                    "and precision improvements in Python and TypeScript static analyzers."
                ),
            },
        ]

        created_count = 0
        for spec in workshop_specs:
            session_date = today + timedelta(days=spec["offset_days"])
            _, created = Workshop.objects.get_or_create(
                title=spec["title"],
                session_date=session_date,
                defaults={
                    "category": spec["category"],
                    "speaker_name": spec["speaker_name"],
                    "speaker_email": spec["speaker_email"],
                    "speaker_affiliation": spec["speaker_affiliation"],
                    "start_time": spec["start_time"],
                    "duration_minutes": spec["duration_minutes"],
                    "venue": spec["venue"],
                    "seat_limit": spec["seat_limit"],
                    "registered_seats": spec["registered_seats"],
                    "description": spec["description"],
                    "created_by": coordinator,
                },
            )
            if created:
                created_count += 1

        proposals_data = [
            {
                "title": "Differential Privacy for Federated Learning",
                "category": Workshop.CATEGORY_WORKSHOP,
                "proposer_name": "Arjun Menon",
                "proposer_email": "arjun.menon@cs.university.edu",
                "proposed_speaker": "Dr. Sneha Kapoor",
                "preferred_date": today + timedelta(days=42),
                "duration_minutes": 120,
                "expected_seats": 35,
                "abstract": (
                    "Hands-on workshop implementing DP-SGD with Opacus in PyTorch and analyzing "
                    "privacy-utility curves across non-IID federated datasets."
                ),
                "status": WorkshopProposal.STATUS_PENDING,
                "submitted_by": participant,
            },
            {
                "title": "WebAssembly Component Model in Edge Runtimes",
                "category": Workshop.CATEGORY_SEMINAR,
                "proposer_name": "Maya Krishnan",
                "proposer_email": "maya.k@cs.university.edu",
                "proposed_speaker": "Maya Krishnan",
                "preferred_date": today + timedelta(days=48),
                "duration_minutes": 75,
                "expected_seats": 40,
                "abstract": (
                    "Exploring WIT interfaces, capability-based sandboxing, and cold-start benchmarks "
                    "for WebAssembly workloads vs microVMs."
                ),
                "status": WorkshopProposal.STATUS_APPROVED,
                "submitted_by": None,
            },
            {
                "title": "Quantum Error Correction Surface Codes Primer",
                "category": Workshop.CATEGORY_COLLOQUIUM,
                "proposer_name": "Raghavendra Rao",
                "proposer_email": "raghav@cs.university.edu",
                "proposed_speaker": "Prof. K. Venkat",
                "preferred_date": today + timedelta(days=55),
                "duration_minutes": 90,
                "expected_seats": 60,
                "abstract": (
                    "Introduction to stabilizer formalism, syndrome extraction circuits, and decoding "
                    "algorithms for fault-tolerant quantum architectures."
                ),
                "status": WorkshopProposal.STATUS_PENDING,
                "submitted_by": None,
            },
        ]

        prop_created = 0
        for pdata in proposals_data:
            _, created = WorkshopProposal.objects.get_or_create(
                title=pdata["title"],
                proposer_email=pdata["proposer_email"],
                defaults=pdata,
            )
            if created:
                prop_created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {created_count} workshops added, {prop_created} proposals added."
            )
        )
