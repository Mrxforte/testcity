"""Contract tests for uncached external exam providers; never use the network."""
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from data.external_exams import HTTPClient, SourceError, fetch_source


class FakeHTTP:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def json(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.response


class ExternalProviderTests(SimpleTestCase):
    def test_squad_normalizes_rows(self):
        fake = FakeHTTP({"num_rows_total": 99, "rows": [
            {"row": {"id": "a", "context": "Some reading passage", "question": "Why?"}}
        ]})
        result = fetch_source("squad", http=fake)
        self.assertEqual(result["results"][0]["id"], "a")
        self.assertEqual(fake.calls[0][1]["params"]["dataset"], "rajpurkar/squad")

    def test_word_atlas_filters_and_limits(self):
        fake = FakeHTTP([{"word": "apple", "cefr": "A1"},
                         {"word": "elaborate", "cefr": "C1"}])
        result = fetch_source("word_atlas", http=fake, level="A1", limit=1)
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["results"][0]["word"], "apple")

    def test_openvlt_is_not_misrepresented_as_question_api(self):
        result = fetch_source("openvlt", http=FakeHTTP({
            "full_name": "englishcentral/ovlt", "html_url": "https://github.com/englishcentral/ovlt"
        }))
        self.assertEqual(result["results"], [])
        self.assertEqual(result["kind"], "software_repository")

    def test_archives_and_gated_downloads_not_misrepresented(self):
        self.assertEqual(fetch_source("librispeech")["kind"], "audio_archive")
        self.assertTrue(fetch_source("common_voice")["requires_credentials"])

    def test_validate_input(self):
        for provider, params in [
            ("unknown", {}), ("squad", {"limit": 0}),
            ("squad", {"offset": -1}), ("word_atlas", {"level": "Z9"}),
        ]:
            with self.subTest(provider=provider, params=params):
                with self.assertRaises(SourceError):
                    fetch_source(provider, **params)

    def test_word_atlas_fails_closed_on_unknown_schema(self):
        with self.assertRaises(SourceError):
            fetch_source("word_atlas", http=FakeHTTP({"unexpected": {}}))

    def test_squad_rejects_upstream_schema_change(self):
        with self.assertRaises(SourceError):
            fetch_source("squad", http=FakeHTTP({"bad": []}))


class ExternalProviderHTTPTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="source_tester", password="not-a-real-secret"
        )

    def setUp(self):
        self.client = APIClient()

    def test_requires_auth(self):
        response = self.client.get("/api/v2/external-exams/providers/")
        self.assertIn(response.status_code, (401, 403))

    def test_authenticated_provider_list(self):
        self.client.force_authenticate(self.user)
        response = self.client.get("/api/v2/external-exams/providers/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["providers"]), 5)

    def test_bad_limit(self):
        self.client.force_authenticate(self.user)
        response = self.client.get("/api/v2/external-exams/sources/squad/?limit=abc")
        self.assertEqual(response.status_code, 400)

    @patch("presentation.http.external_exam_views.fetch_source")
    def test_route_dispatches(self, fetch):
        self.client.force_authenticate(self.user)
        fetch.return_value = {"provider": "squad", "results": []}
        response = self.client.get("/api/v2/external-exams/sources/squad/?limit=3")
        self.assertEqual(response.status_code, 200)
        fetch.assert_called_once_with("squad", limit=3, offset=0, level="")
