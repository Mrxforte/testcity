"""Archive integrity checks for the non-destructive TarixUstoz importer."""
import hashlib
import lzma
import tempfile
from pathlib import Path

from django.core.management.base import CommandError
from django.test import SimpleTestCase

from api.management.commands.sync_tarixustoz_banks import verify_archive


class TarixUstozArchiveTests(SimpleTestCase):
    def test_valid_archive(self):
        payload = b'{"external_id":"x1"}\n{"external_id":"x2"}\n'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bank.ndjson.xz"
            path.write_bytes(lzma.compress(payload))
            manifest = {
                "archive_bytes": path.stat().st_size,
                "raw_sha256": hashlib.sha256(payload).hexdigest(),
                "count": 2,
            }
            self.assertEqual(verify_archive(path, manifest), 2)

    def test_wrong_hash_fails_before_any_database_write(self):
        payload = b'{"external_id":"x1"}\n'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bank.ndjson.xz"
            path.write_bytes(lzma.compress(payload))
            with self.assertRaises(CommandError):
                verify_archive(path, {
                    "archive_bytes": path.stat().st_size,
                    "raw_sha256": "0" * 64,
                    "count": 1,
                })

    def test_wrong_count_fails(self):
        payload = b'{"external_id":"x1"}\n'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bank.ndjson.xz"
            path.write_bytes(lzma.compress(payload))
            with self.assertRaises(CommandError):
                verify_archive(path, {
                    "archive_bytes": path.stat().st_size,
                    "raw_sha256": hashlib.sha256(payload).hexdigest(),
                    "count": 2,
                })
