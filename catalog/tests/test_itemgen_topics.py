"""Structure-driven topic items: any subject with topics.json gets 4-option tests."""
from __future__ import annotations

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parents[2]
TOOLS = BASE_DIR / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from contentlib import jsonio  # noqa: E402
from itemgen import topics  # noqa: E402
from itemgen.contracts import ItemError, validate_item  # noqa: E402
from itemgen.rng import rng_for  # noqa: E402

GOOD = ("Bugungi darsda biz sonlarni qo'shish va ayirish qoidalarini o'rganamiz, "
        "shuningdek misollarni mustaqil yechamiz.")


def topic(title="Sonlarni qo'shish", text=None):
    return topics.TopicText(subject="matematika", book="5-sinf-matematika-1-qism",
                            title=title, page=16, text=text or f"{title}. {GOOD} " * 3,
                            grade=5)


class TopicTextTests(SimpleTestCase):
    def test_sentences_keep_only_clean_long_sentences(self):
        dirty = topic(text="Файл/Сохрани/ть «___» " + GOOD + " qisqa. " + GOOD)

        found = topics.sentences(dirty)

        self.assertEqual(1, len(found))
        self.assertTrue(all(len(sentence.split()) >= 8 for sentence in found))

    def test_short_topics_are_ignored_when_loading(self):
        with TemporaryDirectory() as tmp:
            book = Path(tmp) / "matematika" / "books" / "5-sinf-matematika"
            jsonio.write_json(book / "source" / "topics.json", [
                {"title": "Qisqa", "text": "kam matn", "book_page": 3},
                {"title": "Sonlarni qo'shish", "text": GOOD * 4, "book_page": 16},
            ])
            loaded = topics._CACHE.pop("matematika", None)
            original = topics.paths.CONTENT
            topics.paths.CONTENT = Path(tmp)
            try:
                self.assertEqual(["Sonlarni qo'shish"],
                                 [entry.title for entry in topics.topics_for("matematika")])
            finally:
                topics.paths.CONTENT = original
                topics._CACHE.pop("matematika", None)
                del loaded


class TopicItemTests(SimpleTestCase):
    def test_item_has_four_options_and_validates_against_its_title(self):
        entry = topic()
        item = topics.build_item(entry, GOOD, ["Kasrlar", "Tenglama", "Foiz"],
                                 rng_for("t", "matematika", "matematika-topics", "", {}))

        validate_item(item, recompute=lambda row: row.tags[0].split("=", 1)[1])
        self.assertEqual(4, len(item.options))
        self.assertEqual("Sonlarni qo'shish", item.answer)
        self.assertEqual(16, item.evidence.page)

    def test_three_distractors_are_required(self):
        with self.assertRaises(ItemError):
            topics.build_item(topic(), GOOD, ["Kasrlar"],
                              rng_for("t", "matematika", "matematika-topics", "", {}))

    def test_evidence_uses_the_page_the_sentence_is_printed_on(self):
        item = topics.build_item(topic(), GOOD, ["Kasrlar", "Tenglama", "Foiz"],
                                 rng_for("t", "matematika", "matematika-topics", "", {}),
                                 page=19)

        self.assertEqual(19, item.evidence.page)
        self.assertIn("19-bet", item.explanation)
