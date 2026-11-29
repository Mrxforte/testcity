"""Contract tests for the pure, framework-independent ticket domain policy."""
from django.test import SimpleTestCase

from domain.assessment.subject_ticket_policy import (
    NON_HISTORY_SUBJECTS,
    SubjectTicketCriteria,
    VerifiedSubjectQuestionPolicy,
    stable_identity,
    normalized_question,
)


class VerifiedSubjectQuestionPolicyTests(SimpleTestCase):
    def setUp(self):
        self.policy = VerifiedSubjectQuestionPolicy()
        self.criteria = SubjectTicketCriteria(
            subject="matematika", grade=7, book="Algebra-7",
            chapter="Tenglamalar", topic="Chiziqli tenglama", direction="ALGEBRA",
        )
        self.row = {
            "id": 17, "subject": "matematika", "grade": 7,
            "review_status": "VERIFIED",
            "algorithm": "matematika-01", "chapter": "Tenglamalar",
            "topic": "Chiziqli tenglama", "direction_code": "ALGEBRA",
            "evidence": {"book": "Algebra-7", "page": 19, "quote": "2x+3=9"},
            "question": "2x + 3 = 9 tenglamada x nechaga teng?",
            "options": ["1", "2", "3", "4"], "answer_index": 2,
        }

    def test_reviewed_exact_match_is_eligible(self):
        self.assertTrue(self.policy.eligible(self.row, self.criteria))

    def test_candidate_or_conflicting_review_status_fails_closed(self):
        for status in ("CANDIDATE", "REJECTED", "", None):
            row = {**self.row, "review_status": status}
            self.assertFalse(self.policy.eligible(row, self.criteria))
        row = {**self.row, "verification_status": "CANDIDATE"}
        self.assertFalse(self.policy.eligible(row, self.criteria))

    def test_filters_are_exact_and_never_switch_fan(self):
        for field, changed in (
            ("subject", "tarix"), ("grade", 8), ("chapter", "Geometriya"),
            ("topic", "Kvadrat tenglama"), ("direction_code", "GEOMETRY"),
        ):
            row = {**self.row, field: changed}
            self.assertFalse(self.policy.eligible(row, self.criteria))
        self.assertFalse(self.policy.eligible(
            self.row, SubjectTicketCriteria(subject="tarix")
        ))
        self.assertEqual(30, len(NON_HISTORY_SUBJECTS))

    def test_malformed_options_and_index_fail_closed(self):
        for options in ([], ["1", "2", "3"], ["1", "1 ", "2", "3"],
                        ["1", "2", "", "4"]):
            self.assertFalse(self.policy.eligible(
                {**self.row, "options": options}, self.criteria
            ))
        for answer_index in (True, -1, 4, "2", None):
            self.assertFalse(self.policy.eligible(
                {**self.row, "answer_index": answer_index}, self.criteria
            ))

    def test_untrustworthy_source_is_rejected(self):
        for evidence in ({}, None, [], {"book": "Algebra-7", "page": True},
                         {"book": "Algebra-7", "page": 0}):
            self.assertFalse(self.policy.eligible(
                {**self.row, "evidence": evidence}, self.criteria
            ))

    def test_normalized_identity_is_stable(self):
        self.assertEqual(
            normalized_question({"question": "  ABC   xyz  "}),
            normalized_question({"question": "abc xyz"}),
        )
        without_id = {k: v for k, v in self.row.items() if k != "id"}
        self.assertEqual(stable_identity(without_id), stable_identity(without_id))
