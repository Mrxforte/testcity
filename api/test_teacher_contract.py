from django.test import SimpleTestCase
from api.teacher import TeacherInput
from api.adaptive import AssessmentInput

class TeacherContractTests(SimpleTestCase):
    def test_valid_question(self):
        self.assertTrue(TeacherInput(data={"question":"Nyuton qonuni","subject":"Fizika","grade":7}).is_valid())

    def test_invalid_grade(self):
        self.assertFalse(TeacherInput(data={"question":"Test","subject":"Fizika","grade":12}).is_valid())

    def test_invalid_option(self):
        self.assertFalse(AssessmentInput(data={"ticket":"test","answers":{"1":"X"}}).is_valid())
