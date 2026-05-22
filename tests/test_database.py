"""Ma'lumotlar bazasi testi — modellar va asosiy amallar (CRUD).

Murabbiy, Guruh, Sportchi, Davomat yaratish, bog'lanishni o'qish va
cascade o'chirishni tekshiradi. Test yozuvlari oxirida tozalanadi.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import database

TEST_ISM = "TEST_SPORTCHI_DBCHECK"
TEST_GURUH = "TEST_GURUH_DBCHECK"
TEST_MURABBIY = "TEST_MURABBIY_DBCHECK"


def _tozalash(s):
    for sp in s.query(database.Sportchi).filter_by(ism=TEST_ISM).all():
        s.delete(sp)
    for g in s.query(database.Guruh).filter_by(nom=TEST_GURUH).all():
        s.delete(g)
    for m in s.query(database.Murabbiy).filter_by(ism=TEST_MURABBIY).all():
        s.delete(m)
    s.commit()


def main():
    print("=== Ma'lumotlar bazasi testi ===\n")
    database.init_db()
    print(f"[1] Baza tayyor: {config.DATABASE_URL}")

    s = database.get_session()
    results = []
    _tozalash(s)

    # Murabbiy + Guruh + Sportchi qo'shish
    murabbiy = database.Murabbiy(ism=TEST_MURABBIY, telefon="+998900000000")
    s.add(murabbiy)
    s.commit()
    guruh = database.Guruh(nom=TEST_GURUH, sport_turi="Futbol",
                           murabbiy_id=murabbiy.id)
    s.add(guruh)
    s.commit()
    sportchi = database.Sportchi(ism=TEST_ISM, guruh_id=guruh.id,
                                 ota_ona_telefoni="+998900000001")
    s.add(sportchi)
    s.commit()
    print(f"[2] Murabbiy/Guruh/Sportchi qo'shildi: sportchi id={sportchi.id}")
    results.append(sportchi.id is not None and guruh.id is not None)

    # Davomat qo'shish (KIRDI + CHIQDI)
    s.add_all([
        database.Davomat(sportchi_id=sportchi.id, holat="KIRDI"),
        database.Davomat(sportchi_id=sportchi.id, holat="CHIQDI"),
    ])
    s.commit()
    print("[3] 2 ta davomat yozuvi qo'shildi (KIRDI, CHIQDI)")

    # Bog'lanishlarni o'qib tekshirish
    sp2 = s.query(database.Sportchi).filter_by(ism=TEST_ISM).first()
    n_dav = len(sp2.davomatlar)
    guruh_nom = sp2.guruh.nom if sp2.guruh else None
    murabbiy_nom = sp2.guruh.murabbiy.ism if sp2.guruh.murabbiy else None
    print(f"[4] O'qildi: {sp2.ism}, guruh={guruh_nom}, "
          f"murabbiy={murabbiy_nom}, davomatlar={n_dav}")
    results.append(n_dav == 2 and guruh_nom == TEST_GURUH
                   and murabbiy_nom == TEST_MURABBIY)

    # Cascade o'chirish (Sportchi o'chsa, davomatlari ham o'chadi)
    s.delete(sp2)
    s.commit()
    qoldi_sp = s.query(database.Sportchi).filter_by(ism=TEST_ISM).count()
    qoldi_dav = (s.query(database.Davomat)
                 .filter_by(sportchi_id=sportchi.id).count())
    print(f"[5] Tozalandi: qolgan sportchi={qoldi_sp}, "
          f"qolgan davomat={qoldi_dav}")
    results.append(qoldi_sp == 0 and qoldi_dav == 0)

    _tozalash(s)
    s.close()
    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
