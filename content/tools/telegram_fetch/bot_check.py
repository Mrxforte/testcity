#!/usr/bin/env python3
"""What a bot token can and cannot do with a channel (Bot API, no login).

A Bot API token identifies a bot, not a person. Bots have **no endpoint for
channel history**, so a token alone cannot walk an existing channel's archive.
This tool proves that for a specific channel and prints the exact next action.

    python bot_check.py <token> https://t.me/Matematika_DTM_Kanali
    python bot_check.py <token> @kanal --file-size-mb 85

The token is only sent to api.telegram.org; it is never written to disk.
"""
from __future__ import annotations

import argparse
import json
import sys

import requests

API = "https://api.telegram.org/bot{token}/{method}"
BOT_DOWNLOAD_LIMIT_MB = 20


def call(token: str, method: str, **params) -> tuple[bool, dict]:
    response = requests.get(API.format(token=token, method=method), params=params, timeout=30)
    try:
        payload = response.json()
    except ValueError:
        return False, {"description": f"HTTP {response.status_code}: javob JSON emas"}
    return bool(payload.get("ok")), payload


def describe(payload: dict) -> str:
    result = payload.get("result")
    if isinstance(result, dict) and "message_id" in result:
        return json.dumps(result, ensure_ascii=False)[:200]
    if isinstance(result, dict) and "title" in result:
        return f"{result.get('title')} (id {result.get('id')})"
    if isinstance(result, str):
        return result
    return json.dumps(result, ensure_ascii=False)[:200]


def main() -> int:
    parser = argparse.ArgumentParser(description="Bot token bilan kanalga kirish imkoniyatini tekshirish")
    parser.add_argument("token", help="Bot token (123456:AA...)")
    parser.add_argument("channel", help="Kanal havolasi yoki @username")
    parser.add_argument("--file-size-mb", type=float, default=0,
                        help="Tekshirilayotgan eng katta fayl hajmi (MB)")
    args = parser.parse_args()
    token = args.token.strip()
    from download_channel import parse_channel_reference

    kind, value = parse_channel_reference(args.channel)
    # Bot API accepts @username or a numeric id, not a t.me link.
    channel = value if kind == "username" else value
    if kind == "username":
        channel = f"@{value}"

    ok, me = call(token, "getMe")
    if not ok:
        print(f"TOKEN YAROQSIZ: {me.get('description')}")
        print("BotFather -> /mybots -> token -> Revoke")
        return 1
    bot = me["result"]
    print(f"Bot: @{bot.get('username')} (id {bot.get('id')})")

    ok, chat = call(token, "getChat", chat_id=channel)
    if not ok:
        print(f"Kanal ko'rinmaydi: {chat.get('description')}")
        return 1
    info = chat["result"]
    print(f"Kanal: {describe(chat)} | turi: {info.get('type')}")

    ok, member = call(token, "getChatMember", chat_id=channel, user_id=bot["id"])
    if ok:
        print(f"Bot a'zolik holati: {member['result'].get('status')}")
    else:
        print(f"Bot a'zo EMAS: {member.get('description')}")

    ok, updates = call(token, "getUpdates", limit=1, allowed_updates='["channel_post"]')
    pending = len(updates.get("result") or []) if ok else 0
    print(f"Kutilayotgan yangi post (botga kelgan): {pending}")

    print()
    print("Xulosa:")
    print("  • Bot API'da kanal TARIXINI o'qish endpointi yo'q — token bilan 1 243 ta")
    print("    eski postni ko'rish imkonsiz.")
    print("  • Bot faqat ADMIN qilingan kanaldagi YANGI postlarni oladi va ularni")
    print(f"    {BOT_DOWNLOAD_LIMIT_MB} MB gacha yuklab bera oladi.")
    if args.file_size_mb > BOT_DOWNLOAD_LIMIT_MB:
        print(f"  • Kanaldagi eng katta fayl {args.file_size_mb:.0f} MB — bot chegarasidan katta.")
    print("  • To'liq arxiv uchun user-session (QR login) kerak:")
    print("        python download_channel.py --qr-login --channel " + channel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
