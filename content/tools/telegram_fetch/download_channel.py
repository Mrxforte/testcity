#!/usr/bin/env python3
"""Download channel files via a Telegram *user* account (Telethon 1.x).

Works with channels you are authorized to access; does not bypass restrictions.
Downloads documents by default. --all-media includes photos/audio/video.
"""
from __future__ import annotations

import argparse
import asyncio
import getpass
import logging
import os
import re
import sqlite3
import sys
from pathlib import Path

try:
    from telethon import TelegramClient, errors
except ImportError:
    sys.exit("Telethon topilmadi. Avval: python -m pip install -r requirements.txt")

DEFAULT_CHANNEL = "dtm_test_barcha_fanlardan"
EXT_CATEGORIES = {
    ".pdf": "PDF", ".doc": "Word", ".docx": "Word", ".rtf": "Word", ".odt": "Word",
    ".xls": "Excel", ".xlsx": "Excel", ".csv": "Excel", ".ods": "Excel",
    ".ppt": "PowerPoint", ".pptx": "PowerPoint", ".odp": "PowerPoint",
    ".zip": "Archives", ".rar": "Archives", ".7z": "Archives", ".tar": "Archives", ".gz": "Archives",
    ".txt": "Text", ".json": "Text", ".epub": "Ebooks", ".djvu": "Ebooks",
    ".jpg": "Images", ".jpeg": "Images", ".png": "Images", ".webp": "Images", ".gif": "Images",
    ".mp4": "Videos", ".mkv": "Videos", ".mov": "Videos", ".avi": "Videos",
    ".mp3": "Audio", ".ogg": "Audio", ".m4a": "Audio", ".wav": "Audio", ".opus": "Audio",
}
INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def sanitize(value: str, default: str = "file") -> str:
    value = INVALID.sub("_", value).strip(" .")
    return (value[:145].rstrip(" .") or default)


def category_for(message) -> str:
    if message.photo:
        return "Images"
    if message.video:
        return "Videos"
    if message.voice or message.audio:
        return "Audio"
    ext = Path(message.file.name or "").suffix.lower() if message.file else ""
    return EXT_CATEGORIES.get(ext, "Other")


def init_db(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS completed (
        channel TEXT NOT NULL, message_id INTEGER NOT NULL, file_path TEXT NOT NULL,
        byte_size INTEGER NOT NULL, PRIMARY KEY(channel, message_id))""")
    db.commit()
    return db


def already_downloaded(db: sqlite3.Connection, channel: str, mid: int) -> bool:
    row = db.execute("SELECT file_path, byte_size FROM completed WHERE channel=? AND message_id=?", (channel, mid)).fetchone()
    if not row:
        return False
    path = Path(row[0])
    return path.is_file() and path.stat().st_size == row[1]


def parse_channel_reference(raw: str) -> tuple[str, str]:
    """Classify what the user pasted: username, numeric channel id, or invite hash.

    Accepted: `@kanal`, `kanal`, `https://t.me/kanal`, `https://t.me/s/kanal`,
    `https://t.me/c/1234567890/45` (internal id) and `https://t.me/+AbCdEf` (invite).
    """
    text = (raw or "").strip()
    if text.startswith("@"):
        return "username", text[1:]
    text = text.split("?", 1)[0].rstrip("/")
    if "t.me/" not in text and "/" not in text:
        return "username", text
    parts = [part for part in text.split("/") if part]
    if "t.me" in parts:
        parts = parts[parts.index("t.me") + 1:]
    if parts and parts[0] == "s" and len(parts) > 1:
        parts = parts[1:]
    if parts and parts[0] == "c" and len(parts) >= 2 and parts[1].isdigit():
        return "id", f"-100{parts[1]}"
    if parts and parts[0].startswith("+") and len(parts[0]) > 1:
        return "invite", parts[0][1:]
    if not parts:
        raise ValueError(f"kanal havolasi tushunarsiz: {raw!r}")
    return "username", parts[0].lstrip("@")


async def resolve_entity(client, raw: str):
    """Turn a pasted link into a Telegram entity without joining anything."""
    kind, value = parse_channel_reference(raw)
    if kind == "id":
        return await client.get_entity(int(value))
    if kind == "invite":
        from telethon.tl.functions.messages import CheckChatInviteRequest

        preview = await client(CheckChatInviteRequest(value))
        chat = getattr(preview, "chat", None)
        if chat is None:
            raise ValueError("taklif havolasi: avval kanalga qo'shiling (skript o'zi qo'shilmaydi)")
        return chat
    return await client.get_entity(value)


def get_credentials(cli_id: str = "", cli_hash: str = "") -> tuple[int, str]:
    """Credentials from the command line, else the environment, else a prompt."""
    api_id = (cli_id or os.getenv("TG_API_ID", "")).strip()
    api_hash = (cli_hash or os.getenv("TG_API_HASH", "")).strip()
    missing = ("TG_API_ID yo'q — my.telegram.org > API development tools dan API_ID/"
               "API_HASH oling va TG_API_ID / TG_API_HASH muhit o'zgaruvchilariga "
               "qo'ying, yoki START_WINDOWS.bat ni ishlating.")
    try:
        if not api_id:
            api_id = input("Telegram API ID (my.telegram.org): ").strip()
        if not api_hash:
            api_hash = getpass.getpass("Telegram API HASH (ko‘rinmaydi): ").strip()
    except (EOFError, KeyboardInterrupt):
        sys.exit(missing)
    try:
        return int(api_id), api_hash
    except ValueError as exc:
        raise ValueError("TG_API_ID faqat raqam bo‘lishi kerak") from exc


def write_qr(url: str, path: Path) -> None:
    """Save the login QR as PNG when `qrcode` is installed; always save the link."""
    path.with_suffix(".txt").write_text(url + "\n", encoding="utf-8")
    try:
        import qrcode  # optional
    except ImportError:
        return
    image = qrcode.make(url)
    image.save(path)


async def login_with_qr(client, logger: logging.Logger, qr_path: Path) -> None:
    """Approve the login from the phone instead of typing an SMS code."""
    qr = await client.qr_login()
    while True:
        logger.info("QR kod tayyor: %s", qr_path)
        logger.info("Telegram > Settings > Devices > Link Desktop Device orqali skanerlang")
        write_qr(qr.url, qr_path)
        try:
            await qr.wait(timeout=120)
            logger.info("Login tasdiqlandi")
            return
        except asyncio.TimeoutError:
            logger.info("QR muddati tugadi, yangilanmoqda…")
            await qr.recreate()
        except errors.SessionPasswordNeededError:
            await client.sign_in(password=getpass.getpass("Telegram 2FA paroli: "))
            logger.info("Login tasdiqlandi (2FA)")
            return


async def download_one(client, message, target: Path, retries: int, logger: logging.Logger) -> bool:
    temp = target.with_name(target.stem + ".partial" + target.suffix)
    for attempt in range(retries):
        try:
            temp.unlink(missing_ok=True)
            result = await client.download_media(message, file=str(temp))
            # Telethon may adjust the filename extension; respect its returned path.
            downloaded = Path(result) if isinstance(result, str) else temp
            if downloaded != temp and downloaded.is_file():
                downloaded.replace(temp)
            if result is None or not temp.is_file() or temp.stat().st_size == 0:
                raise RuntimeError("Telegram bo‘sh fayl qaytardi")
            size = getattr(message.file, "size", None)
            if size and temp.stat().st_size != size:
                raise RuntimeError(f"Hajm mos kelmadi: {temp.stat().st_size} != {size}")
            temp.replace(target)
            return True
        except errors.FloodWaitError as exc:
            wait = int(exc.seconds) + 3
            logger.warning("FloodWait: %s soniya kutish kerak", wait)
            await asyncio.sleep(wait)
        except (OSError, RuntimeError, errors.RPCError) as exc:
            logger.warning("Xato ID=%s, urinish %d/%d: %s", message.id, attempt + 1, retries, exc)
            await asyncio.sleep(min(5 * (attempt + 1), 30))
    temp.unlink(missing_ok=True)
    return False


async def run(args) -> None:
    root = Path(args.output).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("telegram_downloader")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    for handler in (logging.StreamHandler(sys.stdout), logging.FileHandler(root / "download.log", encoding="utf-8")):
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    db = init_db(root / "download_state.sqlite3")
    api_id, api_hash = get_credentials(args.api_id, args.api_hash)
    session = root / "telegram_user_session"
    logger.info("Havola: %s | papka: %s", args.channel, root)
    logger.info("Rejim: %s", "hamma media" if args.all_media else "faqat hujjat/fayllar")
    stats = {"scanned": 0, "files": 0, "downloaded": 0, "skipped": 0, "failed": 0}
    client = TelegramClient(str(session), api_id, api_hash, flood_sleep_threshold=60)
    await client.connect()
    try:
        if not await client.is_user_authorized():
            if args.qr_login:
                await login_with_qr(client, logger, root / "login_qr.png")
            elif sys.stdin.isatty():
                await client.start()
            else:
                raise ValueError("login kerak: interaktiv terminal bo'lmagani uchun "
                                 "--qr-login bilan ishga tushiring yoki START_WINDOWS.bat ni bosing")
        entity = await resolve_entity(client, args.channel)
        channel = str(getattr(entity, "username", "") or getattr(entity, "id", ""))
        logger.info("Kanal aniqlandi: %s | id: %s", channel, getattr(entity, "id", "?"))
        # Default is newest to oldest. Each file has stable, unique message-ID prefix.
        async for message in client.iter_messages(entity, limit=args.limit, wait_time=1):
            stats["scanned"] += 1
            if not message.file:
                continue
            if not args.all_media and not message.document:
                continue
            stats["files"] += 1
            if already_downloaded(db, channel, message.id):
                stats["skipped"] += 1
                continue
            cat = category_for(message)
            folder = root / cat
            folder.mkdir(parents=True, exist_ok=True)
            original = message.file.name or f"{cat.lower()}_{message.id}{message.file.ext or '.bin'}"
            original = sanitize(original)
            name = f"{message.id:09d}_{original}"
            dest = folder / name
            # Avoid deleting a valid file after a DB reset; validate expected size.
            expected = message.file.size
            if dest.is_file() and dest.stat().st_size > 0 and (not expected or dest.stat().st_size == expected):
                db.execute("INSERT OR REPLACE INTO completed VALUES (?,?,?,?)", (channel, message.id, str(dest), dest.stat().st_size))
                db.commit()
                stats["skipped"] += 1
                continue
            if args.dry_run:
                logger.info("REJA: %s (%s bayt)", dest, expected or "noma‘lum")
                continue
            logger.info("Yuklanmoqda: %s", name)
            ok = await download_one(client, message, dest, args.retries, logger)
            if ok:
                db.execute("INSERT OR REPLACE INTO completed VALUES (?,?,?,?)", (channel, message.id, str(dest), dest.stat().st_size))
                db.commit()
                stats["downloaded"] += 1
                logger.info("OK: %s (%.2f MB)", name, dest.stat().st_size / 1048576)
            else:
                stats["failed"] += 1
                logger.error("YUKLANMADI: xabar %d", message.id)
            if stats["files"] % 25 == 0:
                logger.info("Natija: %s", stats)
            if args.delay:
                await asyncio.sleep(args.delay)
    finally:
        await client.disconnect()
    db.close()
    logger.info("YAKUNIY HISOBOT: %s", stats)
    if stats["failed"]:
        logger.info("Qayta ishga tushiring: muvaffaqiyatsiz fayllar qayta uriniladi")


def main():
    parser = argparse.ArgumentParser(description="Telegram kanalidagi hamma fayllarni yuklab olish")
    parser.add_argument("--channel", default=DEFAULT_CHANNEL, help="Telegram username yoki t.me/s/... havola")
    parser.add_argument("--output", default="DTM_Barcha_Fanlardan", help="Maqsad papka")
    parser.add_argument("--all-media", action="store_true", help="Rasm, audio va video ham olinsin")
    parser.add_argument("--limit", type=int, default=None, help="Faqat sinash uchun oxirgi N xabar")
    parser.add_argument("--dry-run", action="store_true", help="Yuklamasdan ro‘yxatini chiqarish")
    parser.add_argument("--delay", type=float, default=0.2, help="Har bir fayldan keyin pauza")
    parser.add_argument("--retries", type=int, default=4, help="Xato fayl uchun qayta urinishlar")
    parser.add_argument("--qr-login", action="store_true",
                        help="SMS kod o'rniga QR bilan kirish (login_qr.png)")
    parser.add_argument("--api-id", default="", help="my.telegram.org API_ID (TG_API_ID o'rniga)")
    parser.add_argument("--api-hash", default="", help="my.telegram.org API_HASH (TG_API_HASH o'rniga)")
    args = parser.parse_args()
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit musbat son bo‘lsin")
    try:
        asyncio.run(run(args))
    except (ValueError, errors.RPCError) as exc:
        sys.exit(f"Telegram xatosi: {exc}")
    except EOFError:
        sys.exit("Kiritish tugadi: login uchun terminalda yoki START_WINDOWS.bat orqali ishlating.")
    except KeyboardInterrupt:
        print("\nTo‘xtatildi. Qayta ishga tushirsangiz davom etadi.")


if __name__ == "__main__":
    main()
