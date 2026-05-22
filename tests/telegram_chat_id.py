"""Telegram chat ID ni topish yordamchisi.

Ota-ona botingizga xabar yozgach (masalan /start), bu skript o'sha odamning
chat_id sini ko'rsatadi. Chat ID ni enrollment formasidagi "Ota-ona Telegram
chat ID" maydoniga kiriting — shunda keldi/chiqdi xabarlari aynan o'sha
ota-onaga boradi.

Foydalanish:
  1. .env faylida TELEGRAM_BOT_TOKEN ni to'ldiring.
  2. Ota-ona Telegram'da botni topib, unga ixtiyoriy xabar yozsin.
  3. python tests/telegram_chat_id.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import requests

import config


def main():
    if not config.TELEGRAM_BOT_TOKEN:
        print("XATO: .env faylida TELEGRAM_BOT_TOKEN sozlanmagan.")
        print("Namuna uchun .env.example faylига qarang.")
        return 1

    url = (f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}"
           f"/getUpdates")
    try:
        resp = requests.get(url, timeout=15)
        data = resp.json()
    except Exception as e:
        print(f"XATO: Telegram'ga ulanib bo'lmadi — {e}")
        return 1

    if not data.get("ok"):
        print(f"XATO: Telegram javobi — {data}")
        return 1

    updates = data.get("result", [])
    if not updates:
        print("Hali xabar yo'q.")
        print("Ota-ona botingizga xabar yozsin va skriptni qayta ishlating.")
        return 0

    chatlar = {}
    for u in updates:
        msg = u.get("message") or u.get("edited_message") or {}
        chat = msg.get("chat", {})
        cid = chat.get("id")
        if cid is not None:
            ism = (f"{chat.get('first_name', '')} "
                   f"{chat.get('last_name', '')}").strip()
            chatlar[cid] = ism or chat.get("username", "(nomsiz)")

    print("Topilgan chatlar:\n")
    for cid, ism in chatlar.items():
        print(f"  chat_id = {cid}    ({ism})")
    print("\nShu chat_id ni enrollment formasiga kiriting.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
