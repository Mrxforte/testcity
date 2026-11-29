"""Real upstream smoke tests. Opt-in: run with network access.

Usage: python -m scripts.smoke_external_exams
No Django database or credentials required. This tests LIVE sources only.
"""
from __future__ import annotations

import json
import sys
import time

from data.external_exams import SourceError, fetch_source


def main() -> int:
    cases = [
        ("word_atlas", {"level": "B2", "limit": 1}),
        ("squad", {"limit": 1}),
        ("openvlt", {}),
        ("librispeech", {}),
        ("common_voice", {}),
    ]
    failures = []
    for name, kwargs in cases:
        start = time.monotonic()
        try:
            result = fetch_source(name, **kwargs)
            if result.get("provider") != name:
                raise AssertionError("Wrong provider marker")
            if name in {"word_atlas", "squad"}:
                rows = result.get("results")
                if not isinstance(rows, list) or not rows:
                    raise AssertionError("No upstream question/vocabulary rows")
                if name == "squad":
                    if not all(k in rows[0] for k in ("context", "question", "answers")):
                        raise AssertionError("SQuAD schema missing keys")
                elif not ("w" in rows[0] and rows[0].get("cefr") == "B2"):
                    raise AssertionError("Word Atlas schema/level mismatch")
            if name == "openvlt" and result.get("kind") != "software_repository":
                raise AssertionError("OpenVLT is not a question API")
            if name == "common_voice" and not result.get("requires_credentials"):
                raise AssertionError("Common Voice gate is not represented")
            if name == "librispeech" and not result.get("archives"):
                raise AssertionError("LibriSpeech archives missing")
            print(json.dumps({"source": name, "status": "PASS",
                              "kind": result.get("kind"),
                              "rows": len(result.get("results", [])),
                              "elapsed_ms": round((time.monotonic() - start) * 1000)}))
        except (SourceError, AssertionError, Exception) as exc:
            failures.append(name)
            print(json.dumps({"source": name, "status": "FAIL",
                              "error": str(exc), "elapsed_ms": round((time.monotonic() - start) * 1000)}))
    print(f"RESULT {len(cases)-len(failures)}/{len(cases)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
