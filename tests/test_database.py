"""Ma'lumotlar bazasi testi — modellar va asosiy amallar (CRUD).

Jadval yaratish, Bola qo'shish, Davomat qo'shish, bog'lanishni o'qish va
cascade o'chirishni tekshiradi. Test yozuvlari oxirida tozalanadi.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import database

TEST_ISM = "TEST_BOLA_DBCHECK"


def main():
    print("=== Ma'lumotlar bazasi testi ===\n")
    database.init_db()
    print(f"[1] Baza tayyor: {config.DATABASE_URL}")

    s = database.get_session()
    results = []

    # Eski test yozuvlarini tozalaymiz
    old = s.query(database.Bola).filter_by(ism=TEST_ISM).first()
    if old:
        s.delete(old)
        s.commit()

    # Bola qo'shish
    bola = database.Bola(ism=TEST_ISM, guruh="Quyosh",
                         ota_ona_telefoni="+998900000000")
    s.add(bola)
    s.commit()
    print(f"[2] Bola qo'shildi: id={bola.id}, ism={bola.ism}")
    results.append(bola.id is not None)

    # Davomat qo'shish (KIRDI + CHIQDI)
    s.add_all([
        database.Davomat(bola_id=bola.id, holat="KIRDI"),
        database.Davomat(bola_id=bola.id, holat="CHIQDI"),
    ])
    s.commit()
    print("[3] 2 ta davomat yozuvi qo'shildi (KIRDI, CHIQDI)")

    # O'qib tekshirish (bog'lanish orqali)
    bola2 = s.query(database.Bola).filter_by(ism=TEST_ISM).first()
    n_dav = len(bola2.davomatlar)
    print(f"[4] O'qildi: {bola2.ism}, guruh={bola2.guruh}, davomatlar={n_dav}")
    results.append(bola2 is not None and n_dav == 2)

    # Cascade o'chirish (Bola o'chsa, davomatlari ham o'chadi)
    s.delete(bola2)
    s.commit()
    qoldi_bola = s.query(database.Bola).filter_by(ism=TEST_ISM).count()
    qoldi_dav = s.query(database.Davomat).filter_by(bola_id=bola.id).count()
    print(f"[5] Tozalandi: qolgan bola={qoldi_bola}, qolgan davomat={qoldi_dav}")
    results.append(qoldi_bola == 0 and qoldi_dav == 0)

    s.close()
    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
