"""Demo ma'lumotlari — dashboard'ni ko'rsatish uchun namuna bolalar va davomat.

Foydalanish:
  python seed_demo.py          # namuna ma'lumot qo'shadi
  python seed_demo.py clear    # namuna ma'lumotni o'chiradi
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import database
from database import Bola
import attendance

# (ism, guruh)
DEMO = [
    ("Aziz Karimov", "Quyosh guruhi"),
    ("Laylo Yusupova", "Oy guruhi"),
    ("Madina Olimova", "Oy guruhi"),
    ("Jasur Toshev", "Quyosh guruhi"),
    ("Sardor Aliyev", "Yulduz guruhi"),
]


def clear():
    for ism, _ in DEMO:
        attendance.delete_child(ism)
    print(f"{len(DEMO)} ta namuna yozuv o'chirildi.")


def seed():
    clear()   # avval eski namunani tozalaymiz

    # Bolalarni qo'shamiz
    s = database.get_session()
    for ism, guruh in DEMO:
        s.add(Bola(ism=ism, guruh=guruh))
    s.commit()
    s.close()

    # Davomat hodisalari (cooldown'ni vaqtincha 0 qilamiz)
    saved = config.EVENT_COOLDOWN_SECONDS
    config.EVENT_COOLDOWN_SECONDS = 0
    attendance.log_event("Aziz Karimov")     # KIRDI
    attendance.log_event("Laylo Yusupova")   # KIRDI
    attendance.log_event("Madina Olimova")   # KIRDI
    attendance.log_event("Aziz Karimov")     # CHIQDI (toggle)
    config.EVENT_COOLDOWN_SECONDS = saved

    print(f"Namuna qo'shildi: {len(DEMO)} bola, 3 tasi keldi (Aziz chiqib ham ketdi).")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "clear":
        clear()
    else:
        seed()
