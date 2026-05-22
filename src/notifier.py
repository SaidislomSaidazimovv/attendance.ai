"""Telegram orqali ota-onaga xabar yuborish.

Telegram Bot API to'g'ridan-to'g'ri HTTP orqali ishlatiladi (requests).

Manzillash:
  - Har bir bolaning ota-onasi alohida Telegram chat_id ga ega bo'lishi
    mumkin (Bola.telegram_chat_id) — xabar aynan o'sha ota-onaga boradi.
  - Bolaga chat_id berilmagan bo'lsa, umumiy zaxira config.TELEGRAM_CHAT_ID
    ishlatiladi (demo uchun qulay).

Token sozlanmagan bo'lsa — xabar konsolga chiqariladi (zaxira rejim):
shunday qilib dastur baribir ishlaydi, demo va ishlab chiqish buzilmaydi.
"""
import datetime

import requests

import config

_TIMEOUT = 10


def has_token():
    """Telegram bot tokeni sozlanganmi?"""
    return bool(config.TELEGRAM_BOT_TOKEN)


def is_configured():
    """Telegram to'liq ishlashga tayyormi (token + umumiy chat ID)?"""
    return has_token() and bool(config.TELEGRAM_CHAT_ID)


def _api_url(method):
    return f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/{method}"


def _resolve_chat(chat_id):
    """Beriladigan chat_id ni aniqlaydi: berilgani yoki umumiy zaxira."""
    return (chat_id or "").strip() or config.TELEGRAM_CHAT_ID


def send_message(text, chat_id=None):
    """Matnli xabar yuboradi. Muvaffaqiyatli bo'lsa True qaytaradi.

    chat_id — aniq manzil; berilmasa umumiy config.TELEGRAM_CHAT_ID.
    Token yoki chat ID yo'q bo'lsa — konsolga chiqaradi (zaxira rejim).
    """
    target = _resolve_chat(chat_id)
    if not has_token() or not target:
        print(f"[Telegram zaxira rejim] Xabar:\n{text}\n")
        return False
    try:
        resp = requests.post(
            _api_url("sendMessage"),
            data={"chat_id": target, "text": text},
            timeout=_TIMEOUT,
        )
        ok = resp.status_code == 200 and resp.json().get("ok", False)
        if not ok:
            print(f"[Telegram XATO] {resp.status_code}: {resp.text}")
        return ok
    except Exception as e:
        print(f"[Telegram XATO] {e}")
        return False


def send_photo(image_path, caption="", chat_id=None):
    """Rasm va izoh yuboradi. Muvaffaqiyatli bo'lsa True qaytaradi.

    Token yoki chat ID yo'q bo'lsa — konsolga chiqaradi (zaxira rejim).
    """
    target = _resolve_chat(chat_id)
    if not has_token() or not target:
        print(f"[Telegram zaxira rejim] Rasm: {image_path}\nIzoh: {caption}\n")
        return False
    try:
        with open(image_path, "rb") as f:
            resp = requests.post(
                _api_url("sendPhoto"),
                data={"chat_id": target, "caption": caption},
                files={"photo": f},
                timeout=_TIMEOUT,
            )
        ok = resp.status_code == 200 and resp.json().get("ok", False)
        if not ok:
            print(f"[Telegram XATO] {resp.status_code}: {resp.text}")
        return ok
    except Exception as e:
        print(f"[Telegram XATO] {e}")
        return False


def notify_event(name, holat, chat_id=""):
    """Ota-onaga KIRDI yoki CHIQDI xabarini yuboradi.

    name    — bola ismi.
    holat   — "KIRDI" yoki "CHIQDI".
    chat_id — ota-onaning Telegram chat_id si (bo'sh bo'lsa umumiy zaxira).
    """
    now = datetime.datetime.now().strftime("%H:%M")
    if holat == "KIRDI":
        msg = (f"✅ Farzandingiz keldi\n"
               f"👶 {name}\n"
               f"🏫 {config.MUASSASA_NOMI}\n"
               f"🕐 Bugun, {now}")
    else:
        msg = (f"🔵 Farzandingiz chiqdi\n"
               f"👶 {name}\n"
               f"🏫 {config.MUASSASA_NOMI}\n"
               f"🕐 Bugun, {now}")
    return send_message(msg, chat_id=chat_id)
