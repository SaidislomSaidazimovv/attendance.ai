"""Telegram notifier testi.

Token sozlanmagan bo'lsa (hozircha shunday) — zaxira rejim tekshiriladi:
xabar konsolga chiqishi va dastur QULAMASLIGI kerak.
config.py ga haqiqiy token qo'shilsa — shu test haqiqiy xabar yuboradi.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import notifier


def main():
    configured = notifier.is_configured()
    print(f"[Holat] Telegram sozlangan: {configured}\n")

    msg = ("✅ Farzandingiz keldi\n"
           "👶 Aziz Karimov\n"
           f"🏫 {config.MUASSASA_NOMI}\n"
           "🕐 Bugun, 14:02")

    print("[Test] send_message chaqirilyapti...")
    result = notifier.send_message(msg)
    print(f"[Natija] send_message -> {result}\n")

    if configured:
        if result:
            print("NATIJA: OK - haqiqiy Telegram xabari yuborildi.")
            return 0
        print("NATIJA: XATO - Telegram sozlangan, lekin xabar yuborilmadi.")
        return 1

    # Token yo'q: zaxira rejim False qaytarishi va qulamasligi kerak
    if result is False:
        print("NATIJA: OK - zaxira rejim ishladi (token yo'q, dastur qulamadi).")
        print("        config.py ga token qo'shilgach haqiqiy xabar ketadi.")
        return 0
    print("NATIJA: XATO - kutilmagan natija.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
