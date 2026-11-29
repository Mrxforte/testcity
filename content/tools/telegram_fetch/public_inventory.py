#!/usr/bin/env python3
"""Inventory a **public** Telegram channel without logging in.

`t.me/s/<channel>` prints the last ~20 posts as HTML; the same page paginates
with `?before=<post_id>`. This tool walks those pages and records every post:
id, date, text, and the attached documents/photos/videos with their sizes.

It cannot download the files themselves — Telegram serves documents only through
an authorized session (`download_channel.py`). What it gives you is the full
list, so the downloader run is verifiable instead of blind.

    python public_inventory.py https://t.me/Matematika_DTM_Kanali
    python public_inventory.py Matematika_DTM_Kanali --max-pages 200 --out inventory
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
SIZE = re.compile(r"([\d.,]+)\s*(B|KB|MB|GB)", re.IGNORECASE)
MULTIPLIER = {"B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3}
TEST_WORDS = (
    "test", "savol", "variant", "dtm", "bmba", "sertifikat", "imtihon", "javob",
    "chpt", "nazorat", "sinov", "attestatsiya", "milliy",
)


def byte_size(text: str) -> int:
    match = SIZE.search(text or "")
    if not match:
        return 0
    value = float(match.group(1).replace(",", ".").replace(" ", ""))
    return int(value * MULTIPLIER[match.group(2).upper()])


def channel_from(raw: str) -> str:
    text = (raw or "").strip().rstrip("/")
    if text.startswith("@"):
        return text[1:]
    parts = [part for part in text.split("/") if part]
    if "t.me" in parts:
        parts = parts[parts.index("t.me") + 1:]
    if parts and parts[0] == "s" and len(parts) > 1:
        parts = parts[1:]
    if not parts:
        raise SystemExit(f"kanal aniqlanmadi: {raw!r}")
    return parts[0].lstrip("+")


def parse_post(wrap) -> dict | None:
    # `data-post="channel/3655"` sits on the inner message div, not on the wrap.
    message = wrap.select_one("[data-post]") or wrap
    post = message.get("data-post") or ""
    if "/" not in post:
        return None
    _channel, _, post_id = post.partition("/")
    body = wrap.find("div", class_="tgme_widget_message_text")
    text = " ".join(body.get_text(" ", strip=True).split()) if body else ""
    when = wrap.find("time")
    files: list[dict] = []
    for entry in wrap.select("a.tgme_widget_message_document_wrap"):
        title = entry.find("div", class_="tgme_widget_message_document_title")
        extra = entry.find("div", class_="tgme_widget_message_document_extra")
        name = title.get_text(" ", strip=True) if title else ""
        files.append({"kind": "document", "name": name,
                      "size": extra.get_text(" ", strip=True) if extra else "",
                      "bytes": byte_size(extra.get_text(" ", strip=True) if extra else ""),
                      "href": entry.get("href") or ""})
    photos = wrap.select("a.tgme_widget_message_photo_wrap")
    for photo in photos:
        files.append({"kind": "photo", "name": "", "size": "",
                      "bytes": 0, "href": f"https://t.me/{post}"})
    if wrap.select_one("a.tgme_widget_message_video_player"):
        files.append({"kind": "video", "name": "", "size": "", "bytes": 0,
                      "href": f"https://t.me/{post}"})
    if not text and not files:
        return None
    return {
        "post_id": int(post_id),
        "url": f"https://t.me/{post}",
        "date": when.get("datetime") if when else "",
        "text": text,
        "files": files,
    }


def fetch_page(session: requests.Session, channel: str, before: int | None) -> BeautifulSoup | None:
    url = f"https://t.me/s/{channel}"
    if before:
        url += f"?before={before}"
    response = session.get(url, headers={"User-Agent": UA}, timeout=30)
    if response.status_code != 200:
        raise SystemExit(f"{url}: HTTP {response.status_code}")
    soup = BeautifulSoup(response.text, "html.parser")
    if not soup.select("div.tgme_widget_message_wrap"):
        return None
    return soup


def collect(channel: str, max_pages: int, pause: float) -> list[dict]:
    session = requests.Session()
    posts: dict[int, dict] = {}
    before: int | None = None
    for page in range(max_pages):
        soup = fetch_page(session, channel, before)
        if soup is None:
            break
        found = 0
        for wrap in soup.select("div.tgme_widget_message_wrap"):
            post = parse_post(wrap)
            if post is None or post["post_id"] in posts:
                continue
            posts[post["post_id"]] = post
            found += 1
        print(f"  sahifa {page + 1}: +{found} post (jami {len(posts)})", flush=True)
        if not found:
            break
        before = min(posts)
        time.sleep(pause)
    return [posts[key] for key in sorted(posts)]


def main() -> int:
    parser = argparse.ArgumentParser(description="Public Telegram kanal inventari (loginsiz)")
    parser.add_argument("channel", help="Kanal havolasi yoki username")
    parser.add_argument("--out", default="inventory", help="Natija papkasi")
    parser.add_argument("--max-pages", type=int, default=50)
    parser.add_argument("--pause", type=float, default=0.6)
    args = parser.parse_args()

    channel = channel_from(args.channel)
    print(f"Kanal: @{channel}", flush=True)
    posts = collect(channel, args.max_pages, args.pause)
    documents = [entry for post in posts for entry in post["files"] if entry["kind"] == "document"]

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{channel}.posts.json").write_text(
        json.dumps(posts, ensure_ascii=False, indent=1), encoding="utf-8")
    with (out / f"{channel}.documents.ndjson").open("w", encoding="utf-8") as handle:
        for entry in documents:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    test_like = [entry for entry in documents
                 if any(word in entry["name"].lower() for word in TEST_WORDS)]
    summary = {
        "channel": channel,
        "posts": len(posts),
        "documents": len(documents),
        "test_named_documents": len(test_like),
        "total_bytes": sum(entry["bytes"] for entry in documents),
        "extensions": {},
        "first_post": posts[0]["date"] if posts else "",
        "last_post": posts[-1]["date"] if posts else "",
    }
    for entry in documents:
        suffix = Path(entry["name"]).suffix.lower() or "(yo'q)"
        summary["extensions"][suffix] = summary["extensions"].get(suffix, 0) + 1
    (out / f"{channel}.summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
