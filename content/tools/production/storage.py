"""Tiny, atomic file primitives: JSON, JSONL, XZ shards, sha256, disk space.

Every writer here is "all or nothing": data goes to a temporary file in the same
directory and is moved into place with `os.replace`, so an interrupted run leaves
either the old file or the new one — never a truncated bank.
"""
from __future__ import annotations

import hashlib
import json
import lzma
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Iterable, Iterator


class StorageError(RuntimeError):
    """Raised when a write would break an invariant (e.g. overwrite a shard)."""


def read_json(path: Path, default: Any = None) -> Any:
    path = Path(path)
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise StorageError(f"{path}: buzuq JSON ({exc.msg})") from exc


def read_jsonl(path: Path) -> Iterator[dict]:
    path = Path(path)
    if not path.exists():
        return
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                raise StorageError(f"{path}:{number}: buzuq JSON ({exc.msg})") from exc
            if isinstance(payload, dict):
                yield payload


def _atomic_writer(path: Path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix=path.name, suffix=".tmp", delete=False)
    return handle


def write_json_atomic(path: Path, payload: Any) -> Path:
    handle = _atomic_writer(path)
    try:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    finally:
        handle.close()
    os.replace(handle.name, Path(path))
    return Path(path)


def write_jsonl_atomic(path: Path, rows: Iterable[dict]) -> int:
    handle = _atomic_writer(path)
    written = 0
    try:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            written += 1
        handle.flush()
        os.fsync(handle.fileno())
    finally:
        handle.close()
    os.replace(handle.name, Path(path))
    return written


def write_xz_shard(path: Path, rows: Iterable[dict]) -> int:
    """Compressed shard, written once. An existing shard is never touched."""
    path = Path(path)
    if path.exists():
        raise StorageError(f"{path}: shard allaqachon mavjud — qayta yozilmaydi")
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile("wb", dir=path.parent, prefix=path.name,
                                         suffix=".tmp", delete=False)
    written = 0
    try:
        with lzma.open(handle, "wt", encoding="utf-8", preset=6) as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                written += 1
        handle.flush()
        os.fsync(handle.fileno())
    finally:
        handle.close()
    os.replace(handle.name, path)
    return written


def read_xz_shard(path: Path) -> Iterator[dict]:
    with lzma.open(Path(path), "rt", encoding="utf-8") as stream:
        for line in stream:
            line = line.strip()
            if line:
                yield json.loads(line)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def count_lines(path: Path) -> int:
    path = Path(path)
    if not path.exists():
        return 0
    with path.open(encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def disk_free_mb(path: Path) -> float:
    usage = shutil.disk_usage(str(Path(path).resolve()))
    return round(usage.free / (1024 * 1024), 1)


__all__ = [
    "StorageError",
    "count_lines",
    "disk_free_mb",
    "read_json",
    "read_jsonl",
    "read_xz_shard",
    "sha256_file",
    "write_json_atomic",
    "write_jsonl_atomic",
    "write_xz_shard",
]
