"""Demo ma'lumotlarini bazaga to'ldiradi — sport maktabi namunasi.

Murabbiylar, guruhlar, sportchilar va ~5 haftalik davomat tarixini yaratadi.
Tarix turli naqshlarda — at-risk va AI Insights demosi uchun:
  barqaror   — muntazam keladi (past xavf)
  pasaygan   — davomati tushgan (xavfli)
  ketgan     — 3 haftadan beri yo'q (kritik)
  yangi_past — yangi, kam keladi (xavfli)
  umuman     — hali kelmagan (xavfli)

Foydalanish:  python tests/seed_demo.py
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import database
from database import Murabbiy, Guruh, Sportchi, Davomat

# guruh nomi -> (sport turi, jadval, murabbiy ismi)
GURUHLAR = {
    "Futbol kichik": ("Futbol", "Du, Cho, Ju 16:00", "Rustam Sobirov"),
    "Futbol katta":  ("Futbol", "Se, Pa, Sha 17:00", "Rustam Sobirov"),
    "Gimnastika":    ("Gimnastika", "Du, Cho, Ju 15:00", "Dilnoza Karimova"),
    "Suzish":        ("Suzish", "Se, Pa 18:00", "Botir Aliyev"),
}

# (ism, guruh, naqsh)
SPORTCHILAR = [
    ("Aziz Karimov",     "Futbol kichik", "barqaror"),
    ("Jasur Tursunov",   "Futbol kichik", "barqaror"),
    ("Sardor Aliyev",    "Futbol kichik", "pasaygan"),
    ("Bekzod Olimov",    "Futbol kichik", "ketgan"),
    ("Diyor Saidov",     "Futbol katta",  "barqaror"),
    ("Akmal Yusupov",    "Futbol katta",  "pasaygan"),
    ("Sanjar Rashidov",  "Futbol katta",  "ketgan"),
    ("Laylo Ahmedova",   "Gimnastika",    "barqaror"),
    ("Madina Qodirova",  "Gimnastika",    "barqaror"),
    ("Nigora Hamidova",  "Gimnastika",    "yangi_past"),
    ("Kamola Nazarova",  "Gimnastika",    "umuman"),
    ("Otabek Vohidov",   "Suzish",        "barqaror"),
    ("Shahzod Karimov",  "Suzish",        "pasaygan"),
    ("Ulugbek Tojiyev",  "Suzish",        "barqaror"),
]

# naqsh -> qaysi kunlar oldin KIRDI qilgan
NAQSHLAR = {
    "barqaror":   [0, 2, 4, 6, 8, 9, 11, 13, 15, 16, 18, 20, 22, 24, 25, 27],
    "pasaygan":   [9, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34],
    "ketgan":     [22, 24, 26, 28, 30, 32, 34],
    "yangi_past": [9],
    "umuman":     [],
}

# naqsh -> ro'yxatdan o'tgan (necha kun oldin)
YOSH = {"barqaror": 80, "pasaygan": 80, "ketgan": 80,
        "yangi_past": 12, "umuman": 16}


def main():
    s = database.get_session()

    # Eski demo yozuvlarini tozalaymiz
    for sp in s.query(Sportchi).all():
        s.delete(sp)
    for g in s.query(Guruh).all():
        s.delete(g)
    for m in s.query(Murabbiy).all():
        s.delete(m)
    s.commit()

    # Murabbiylar
    murabbiy_obj = {}
    for nom in {v[2] for v in GURUHLAR.values()}:
        m = Murabbiy(ism=nom, telefon="+998901112233")
        s.add(m)
        s.commit()
        murabbiy_obj[nom] = m

    # Guruhlar
    guruh_obj = {}
    for nom, (sport, jadval, murabbiy) in GURUHLAR.items():
        g = Guruh(nom=nom, sport_turi=sport, jadval=jadval,
                  murabbiy_id=murabbiy_obj[murabbiy].id)
        s.add(g)
        s.commit()
        guruh_obj[nom] = g

    # Sportchilar + davomat tarixi
    now = datetime.datetime.now()
    bugun = now.date()
    jami_dav = 0
    for i, (ism, guruh, naqsh) in enumerate(SPORTCHILAR):
        yaratilgan = now - datetime.timedelta(days=YOSH[naqsh])
        sp = Sportchi(ism=ism, guruh_id=guruh_obj[guruh].id,
                      ota_ona_telefoni="+998901234567",
                      yaratilgan=yaratilgan, faol=True)
        s.add(sp)
        s.commit()
        for d in NAQSHLAR[naqsh]:
            sana = bugun - datetime.timedelta(days=d)
            vaqt = datetime.datetime.combine(
                sana, datetime.time(16, (i * 7) % 60))
            s.add(Davomat(sportchi_id=sp.id, holat="KIRDI", vaqt=vaqt))
            jami_dav += 1
        s.commit()
    s.close()

    print(f"Demo tayyor: {len(SPORTCHILAR)} sportchi, "
          f"{len(GURUHLAR)} guruh, {len(murabbiy_obj)} murabbiy, "
          f"{jami_dav} davomat yozuvi.")


if __name__ == "__main__":
    main()
