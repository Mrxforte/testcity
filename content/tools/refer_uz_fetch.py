"""Download the test files from refer.uz's two test sections.

The site is a uCoz catalogue: a category page lists items, each item page carries
one `/load/0-0-0-<id>-20` link that serves the file (doc, docx or zip). This tool
walks the sections, follows the pagination, downloads every file and keeps a
ledger so an interrupted run resumes without re-downloading.

It is polite by default: `robots.txt` is read first and any disallowed path is
skipped, requests are spaced by `--delay` seconds, and the User-Agent says what
the crawler is.

Run it on a machine that can reach the site (the project shell may be firewalled):

    python content/tools/refer_uz_fetch.py --out content/exams/_inbox/refer-uz
    python content/tools/refer_uz_fetch.py --out ... --sections load publ --limit 5

Then: `python content/tools/exam_extract.py content/exams/_inbox/refer-uz --recursive`
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

BASE = "https://refer.uz"
USER_AGENT = ("TestCityBot/1.0 (exam-prep project; contact the site owner before "
              "redistributing downloaded files)")
SECTIONS = {
    # section slug -> category index page that lists the subjects
    "load": "/load/testy_124_testlar/99",
    "publ": "/publ/test/4",
}
ITEM_HREF = re.compile(r"^/load/[a-z0-9_\-]+/[a-z0-9_\-]+/[a-z0-9_\-]+/(\d+)-1-0-(\d+)$")
DOWNLOAD_HREF = re.compile(r"^/load/0-0-0-(\d+)-(\d+)$")
PAGER_HREF = re.compile(r"^(/load/[a-z0-9_\-]+/[a-z0-9_\-]+/\d+)/(\d+)(-(\d+))?$")


class Fetcher:
    def __init__(self, out: Path, delay: float, timeout: int) -> None:
        self.out = out
        self.delay = delay
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.ledger_path = out / "_ledger.json"
        self.ledger: dict = self._load_ledger()
        self.robots = self._load_robots()

    # ---- state ---------------------------------------------------------
    def _load_ledger(self) -> dict:
        try:
            payload = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            payload = {}
        payload.setdefault("items", {})
        return payload

    def save(self) -> None:
        self.out.mkdir(parents=True, exist_ok=True)
        self.ledger["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        self.ledger_path.write_text(json.dumps(self.ledger, ensure_ascii=False, indent=1),
                                    encoding="utf-8")

    def _load_robots(self) -> RobotFileParser:
        parser = RobotFileParser()
        parser.set_url(urljoin(BASE, "/robots.txt"))
        try:
            response = self.session.get(parser.url, timeout=self.timeout)
            parser.parse(response.text.splitlines())
        except requests.RequestException:
            parser.parse([])  # unreachable robots.txt: rely on --delay and paths below
        return parser

    def allowed(self, url: str) -> bool:
        try:
            return self.robots.can_fetch(USER_AGENT, url)
        except Exception:
            return True

    # ---- http ----------------------------------------------------------
    def get(self, path: str) -> requests.Response | None:
        url = urljoin(BASE, path)
        if not self.allowed(url):
            print(f"  robots rad etdi: {path}")
            return None
        for attempt in range(3):
            try:
                response = self.session.get(url, timeout=self.timeout)
                time.sleep(self.delay)
                if response.status_code == 200:
                    return response
                if response.status_code in (429, 503):
                    time.sleep(5 * (attempt + 1))
                    continue
                return None
            except requests.RequestException:
                time.sleep(3 * (attempt + 1))
        return None

    # ---- crawl ---------------------------------------------------------
    def category_pages(self, section: str) -> list[str]:
        """Every subject listing page of a section, pagination included."""
        index = self.get(SECTIONS[section])
        if index is None:
            return []
        soup = BeautifulSoup(index.text, "html.parser")
        listings: list[str] = []
        seen: set[str] = set()
        for link in soup.select("a[href]"):
            href = link["href"]
            if not href.startswith(SECTIONS[section].rsplit("/", 1)[0]):
                continue
            if not re.fullmatch(r"/load/testy_124_testlar/[a-z0-9_\-]+/\d+(-\d+)?", href):
                continue
            base = re.sub(r"-\d+$", "", href)
            if base in seen:
                continue
            seen.add(base)
            listings.append(base)
        return listings

    def items_in(self, listing: str) -> list[str]:
        """Item pages linked from one listing, following its pagination."""
        pages = [listing]
        response = self.get(listing)
        if response is None:
            return []
        soup = BeautifulSoup(response.text, "html.parser")
        for link in soup.select("a[href]"):
            match = PAGER_HREF.match(link["href"])
            if match and match.group(1) == listing:
                pages.append(f"{listing}-{match.group(2)}")
        pages = sorted(set(pages), key=lambda value: int(value.rsplit("-", 1)[-1])
                      if value != listing else 1)
        found: list[str] = []
        seen: set[str] = set()
        for page in pages:
            body = response if page == listing else self.get(page)
            if body is None:
                continue
            for link in BeautifulSoup(body.text, "html.parser").select("a[href]"):
                match = ITEM_HREF.match(link["href"])
                if match and link["href"] not in seen:
                    seen.add(link["href"])
                    found.append(link["href"])
        return found

    def download(self, item_path: str) -> dict | None:
        if item_path in self.ledger["items"]:
            existing = self.ledger["items"][item_path]
            if existing.get("file") and (self.out / existing["file"]).exists():
                return existing
        page = self.get(item_path)
        if page is None:
            return None
        soup = BeautifulSoup(page.text, "html.parser")
        title = soup.title.get_text(strip=True) if soup.title else item_path
        heading = soup.find("h1") or soup.find("h2")
        name = (heading.get_text(" ", strip=True) if heading else title)
        href = None
        for link in soup.select("a[href]"):
            if DOWNLOAD_HREF.match(link["href"]):
                href = link["href"]
                break
        if href is None:
            record = {"item": item_path, "title": name.strip(), "status": "no_download_link"}
            self.ledger["items"][item_path] = record
            return record
        response = self.get(href)
        if response is None:
            record = {"item": item_path, "title": name.strip(), "status": "download_failed"}
            self.ledger["items"][item_path] = record
            return record

        suffix = ".bin"
        disposition = response.headers.get("Content-Disposition", "")
        match = re.search(r"filename\*?=(?:UTF-8''|\")?([^\";]+)", disposition)
        if match:
            suffix = Path(match.group(1).strip()).suffix or suffix
        if suffix == ".bin":
            kind = response.headers.get("Content-Type", "")
            suffix = {".pdf": ".pdf", "wordprocessingml": ".docx", "msword": ".doc",
                      "zip": ".zip", "rtf": ".rtf"}.get(kind, ".bin")
        safe = re.sub(r"[^\w\-. ]+", "_", name.strip())[:110] or item_path.strip("/").replace("/", "_")
        relative = f"files/{safe}{suffix}"
        target = self.out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(response.content)
        record = {"item": item_path, "title": name.strip(), "file": relative,
                  "bytes": len(response.content), "status": "downloaded"}
        self.ledger["items"][item_path] = record
        self.save()
        return record

    def run(self, sections: list[str], limit: int = 0) -> dict:
        self.out.mkdir(parents=True, exist_ok=True)
        total = 0
        for section in sections:
            listings = self.category_pages(section)
            print(f"{section}: {len(listings)} bo'lim sahifasi")
            for listing in listings:
                items = self.items_in(listing)
                print(f"  {listing}: {len(items)} item")
                for item in items:
                    if limit and total >= limit:
                        break
                    record = self.download(item)
                    total += 1
                    if record and record.get("status") == "downloaded":
                        print(f"    OK {record['file']} ({record['bytes']} B)")
            self.save()
        self.save()
        statuses: dict[str, int] = {}
        for record in self.ledger["items"].values():
            statuses[record.get("status", "?")] = statuses.get(record.get("status", "?"), 0) + 1
        return {"items": len(self.ledger["items"]), "statuses": statuses,
                "out": str(self.out)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="refer.uz test bo'limlarini yuklab olish")
    parser.add_argument("--out", required=True, help="Maqsad papka")
    parser.add_argument("--sections", nargs="+", default=list(SECTIONS),
                        choices=list(SECTIONS))
    parser.add_argument("--delay", type=float, default=1.5, help="So'rovlar orasidagi pauza")
    parser.add_argument("--timeout", type=int, default=40)
    parser.add_argument("--limit", type=int, default=0, help="Sinov uchun birinchi N item")
    args = parser.parse_args(argv)

    fetcher = Fetcher(Path(args.out), args.delay, args.timeout)
    report = fetcher.run(args.sections, args.limit)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
