"""Live, uncached external educational source adapters.

Only allowlisted upstream URLs are contacted. Source-specific legal/format constraints
are surfaced explicitly instead of presenting audio corpora as IELTS test banks.
"""
from __future__ import annotations

import os
import random
from typing import Any

import requests


class SourceError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


class HTTPClient:
    """Bounded HTTP reader, injected into adapters for deterministic tests."""

    def __init__(self, session=None):
        self.session = session or requests.Session()

    def json(self, url: str, *, params=None, headers=None, max_bytes=12_000_000) -> Any:
        try:
            with self.session.get(
                url, params=params, headers=headers, timeout=(4, 20),
                stream=True, allow_redirects=False,
            ) as response:
                response.raise_for_status()
                data = bytearray()
                for chunk in response.iter_content(65536):
                    data.extend(chunk)
                    if len(data) > max_bytes:
                        raise SourceError("Upstream response exceeds safe limit", 502)
                return requests.models.complexjson.loads(data.decode("utf-8"))
        except SourceError:
            raise
        except (requests.RequestException, UnicodeError, ValueError) as exc:
            raise SourceError("External provider unavailable or invalid JSON") from exc


class WordAtlas:
    name = "word_atlas"
    # JSON file is distributed under CC BY 4.0; code is separately MIT.
    url = "https://raw.githubusercontent.com/designfuchen/word-atlas/main/data/word-atlas.json"

    def __init__(self, http: HTTPClient):
        self.http = http

    def fetch(self, *, limit: int, level: str = "", offset: int = 0) -> dict:
        raw = self.http.json(self.url, max_bytes=40_000_000)
        if isinstance(raw, list):
            rows = raw
        elif isinstance(raw, dict):
            rows = next((raw[k] for k in ("words", "entries", "data") if isinstance(raw.get(k), list)), None)
        else:
            rows = None
        if rows is None:
            raise SourceError("Word Atlas upstream schema changed")
        if level:
            rows = [r for r in rows if isinstance(r, dict) and str(
                r.get("cefr") or r.get("cefr_level") or r.get("level") or ""
            ).upper() == level.upper()]
        return {"provider": self.name, "license": "CC-BY-4.0", "attribution": self.url,
                "kind": "vocabulary", "total": len(rows), "results": rows[offset:offset + limit]}


class Squad:
    name = "squad"
    url = "https://datasets-server.huggingface.co/rows"

    def __init__(self, http: HTTPClient):
        self.http = http

    def fetch(self, *, limit: int, offset: int = 0, level: str = "") -> dict:
        payload = self.http.json(self.url, params={
            "dataset": "rajpurkar/squad", "config": "plain_text",
            "split": "train", "offset": offset, "length": limit,
        })
        if not isinstance(payload, dict) or not isinstance(payload.get("rows"), list):
            raise SourceError("SQuAD upstream schema changed")
        rows = [item["row"] for item in payload["rows"] if isinstance(item, dict) and isinstance(item.get("row"), dict)]
        return {"provider": self.name, "license": "CC-BY-SA-4.0",
                "attribution": "https://huggingface.co/datasets/rajpurkar/squad",
                "kind": "reading_qa", "total": payload.get("num_rows_total"),
                "results": rows}


class OpenVLT:
    name = "openvlt"
    url = "https://api.github.com/repos/englishcentral/ovlt"

    def __init__(self, http: HTTPClient):
        self.http = http

    def fetch(self, **kwargs) -> dict:
        metadata = self.http.json(self.url)
        if not isinstance(metadata, dict) or metadata.get("full_name", "").lower() != "englishcentral/ovlt":
            raise SourceError("OpenVLT repository metadata invalid")
        return {"provider": self.name, "kind": "software_repository",
                "license": "MIT", "results": [],
                "source": metadata.get("html_url", "https://github.com/englishcentral/ovlt"),
                "note": "OpenVLT is assessment software, not a public question REST API."}


class LibriSpeech:
    name = "librispeech"
    url = "https://www.openslr.org/resources/12/"

    def __init__(self, http: HTTPClient):
        self.http = http

    def fetch(self, **kwargs) -> dict:
        # OpenSLR provides downloadable archives, not an online item/clip API.
        return {"provider": self.name, "kind": "audio_archive", "license": "CC-BY-4.0",
                "source": "https://www.openslr.org/12/", "results": [],
                "archives": [self.url + filename for filename in (
                    "dev-clean.tar.gz", "dev-other.tar.gz", "test-clean.tar.gz", "test-other.tar.gz"
                )], "note": "Archives require controlled download and extraction; no live question endpoint."}


class CommonVoice:
    name = "common_voice"
    url = "https://datacollective.mozillafoundation.org/api/datasets/"

    def __init__(self, http: HTTPClient):
        self.http = http

    def fetch(self, **kwargs) -> dict:
        # Dataset access requires an MDC account, accepted conditions and a token.
        return {"provider": self.name, "kind": "gated_audio_dataset",
                "source": "https://datacollective.mozillafoundation.org/",
                "results": [], "requires_credentials": True,
                "note": "Common Voice 23+ datasets are distributed exclusively via Mozilla Data Collective; no anonymous clip API."}


ADAPTERS = {
    "word_atlas": WordAtlas,
    "squad": Squad,
    "openvlt": OpenVLT,
    "librispeech": LibriSpeech,
    "common_voice": CommonVoice,
}


def fetch_source(provider: str, *, limit: int = 10, offset: int = 0,
                 level: str = "", http: HTTPClient | None = None) -> dict:
    if provider not in ADAPTERS:
        raise SourceError("Unknown provider", 404)
    if not isinstance(limit, int) or not 1 <= limit <= 50:
        raise SourceError("limit must be between 1 and 50", 400)
    if not isinstance(offset, int) or not 0 <= offset <= 100_000:
        raise SourceError("offset must be between 0 and 100000", 400)
    if level and level.upper() not in {"A1", "A2", "B1", "B2", "C1", "C2"}:
        raise SourceError("Invalid CEFR level", 400)
    return ADAPTERS[provider](http or HTTPClient()).fetch(limit=limit, offset=offset, level=level)
