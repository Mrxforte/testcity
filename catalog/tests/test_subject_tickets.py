"""Strict ticket builder contract: no History, no candidate leaks, no topic mixing."""
from django.test import SimpleTestCase

from application.assessment.subject_tickets import (
    SubjectTicketRequest, build_subject_ticket,
)


def question(number, *, status="VERIFIED", topic="Tenglamalar", subject="matematika",
             grade=5, book="Matematika-5", direction="ALGEBRA", algorithm="math-01"):
    return {
        "id": number,
        "subject": subject,
        "grade": grade,
        "evidence": {"book": book, "page": number + 1, "quote": "Tenglamalar"},
        "topic": topic,
        "chapter": "Algebra",
        "direction_code": direction,
        "algorithm": algorithm,
        "difficulty": ("easy", "medium", "hard")[number % 3],
        "review_status": status,
        "question": f"{number}: tenglamani yeching",
        "options": ["1", "2", "3", "4"],
        "answer_index": 0,
    }


class SubjectTicketTests(SimpleTestCase):
    def test_candidates_and_history_are_never_selected(self):
        rows = [question(1, status="CANDIDATE"), question(2),
                question(3, subject="tarix")]
        ticket = build_subject_ticket(rows, SubjectTicketRequest(
            subject="matematika", kind="topic", topic="Tenglamalar", size=3))
        self.assertEqual([2], [x["id"] for x in ticket.questions])
        self.assertEqual(2, ticket.missing)
        self.assertFalse(ticket.is_complete)

    def test_exact_grade_book_topic_direction_filters(self):
        rows = [question(1), question(2, topic="Tenglamalar sistemasi"),
                question(3, grade=6), question(4, book="Matematika-6"),
                question(5, direction="GEOMETRY"), question(6)]
        request = SubjectTicketRequest(
            subject="matematika", kind="topic", grade=5,
            book="Matematika-5", topic="Tenglamalar", direction="ALGEBRA", size=2)
        ticket = build_subject_ticket(rows, request)
        self.assertTrue(ticket.is_complete)
        self.assertEqual({1, 6}, {x["id"] for x in ticket.questions})

    def test_no_duplicate_ids_or_padding(self):
        rows = [question(1), question(1), question(2)]
        ticket = build_subject_ticket(
            rows, SubjectTicketRequest(subject="matematika", kind="mixed", size=10))
        self.assertEqual(2, ticket.available)
        self.assertEqual(8, ticket.missing)
        self.assertEqual(2, len(ticket.questions))

    def test_same_question_text_different_ids_is_not_repeated(self):
        first = question(1)
        second = question(2)
        second["question"] = "  " + first["question"].upper() + "  "
        ticket = build_subject_ticket(
            [first, second],
            SubjectTicketRequest(subject="matematika", kind="mixed", size=2),
        )
        self.assertEqual(1, ticket.available)
        self.assertEqual(1, ticket.missing)

    def test_deterministic_seed_and_algorithm_diversity(self):
        rows = [question(i, algorithm="math-a" if i < 20 else "math-b")
                for i in range(40)]
        req = SubjectTicketRequest(subject="matematika", kind="mixed", size=10, seed=9)
        first = build_subject_ticket(rows, req)
        second = build_subject_ticket(rows, req)
        self.assertEqual([x["id"] for x in first.questions],
                         [x["id"] for x in second.questions])
        self.assertEqual({"math-a", "math-b"},
                         {x["algorithm"] for x in first.questions})

    def test_non_catalog_subjects_have_isolated_ticket_banks(self):
        rows = [
            question(1, subject="iqtisod", topic="Talab va taklif"),
            question(2, subject="iqtisod", topic="Talab va taklif"),
            question(3, subject="musiqa", topic="Talab va taklif"),
            question(4, subject="tarix", topic="Talab va taklif"),
        ]
        ticket = build_subject_ticket(
            rows, SubjectTicketRequest(
                subject="iqtisod", kind="topic",
                topic="Talab va taklif", size=3),
        )
        self.assertEqual({1, 2}, {item["id"] for item in ticket.questions})
        self.assertEqual(1, ticket.missing)

    def test_history_cannot_be_requested(self):
        with self.assertRaises(ValueError):
            build_subject_ticket([question(1, subject="tarix")],
                SubjectTicketRequest(subject="tarix", kind="mixed"))

    def test_missing_required_filters_fail(self):
        with self.assertRaises(ValueError):
            build_subject_ticket([], SubjectTicketRequest(
                subject="matematika", kind="topic"))
        with self.assertRaises(ValueError):
            build_subject_ticket([], SubjectTicketRequest(
                subject="matematika", kind="book"))
        with self.assertRaises(ValueError):
            build_subject_ticket([], SubjectTicketRequest(
                subject="matematika", kind="direction"))


    def test_conflicting_review_status_must_not_leak_into_verified_ticket(self):
        row = question(50)
        row["verification_status"] = "CANDIDATE"
        result = build_subject_ticket(
            [row], SubjectTicketRequest(subject="matematika", kind="mixed", size=1)
        )
        self.assertEqual(0, result.available)

    def test_malformed_distractors_are_rejected(self):
        duplicate_options = question(51)
        duplicate_options["options"] = ["1", " 1 ", "3", "4"]
        duplicate_options["answer_index"] = 0
        boolean_answer = question(52)
        boolean_answer["answer_index"] = True
        result = build_subject_ticket(
            [duplicate_options, boolean_answer],
            SubjectTicketRequest(subject="matematika", kind="mixed", size=2)
        )
        self.assertEqual(0, result.available)
        self.assertEqual(2, result.missing)

    def test_malformed_evidence_and_text_are_rejected(self):
        missing_page = question(53)
        missing_page["evidence"] = {"book": "Matematika-5", "page": True}
        empty_question = question(54)
        empty_question["question"] = "   "
        result = build_subject_ticket(
            [missing_page, empty_question],
            SubjectTicketRequest(subject="matematika", kind="mixed", size=2)
        )
        self.assertEqual(0, result.available)

    def test_same_logical_question_is_selected_once_even_with_different_ids(self):
        a = question(55)
        b = question(56)
        b["question"] = " ".join(a["question"].upper().split())
        result = build_subject_ticket(
            [a, b], SubjectTicketRequest(subject="matematika", kind="mixed", size=2)
        )
        self.assertEqual(1, result.available)
        self.assertEqual(1, result.missing)
