"""Tirik skelet (uchma-uch) testi — ma'lumotlar bazasiga ulangan.

known_faces ga Lena qo'shiladi, so'ng 3 holat tekshiriladi:
 1. Lena rasmi  -> tanildi + davomatga yozildi + xabar
 2. Lena yana   -> "allaqachon qayd etilgan" (takror yozuv yo'q)
 3. Messi rasmi -> Notanish (davomatga yozilmaydi)
"""
import os
import shutil
import sys

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import crypto_store
import recognizer
import attendance
import main as skeleton

TEST_IMAGES_DIR = os.path.join(config.BASE_DIR, "test_images")


def main():
    lena = os.path.join(TEST_IMAGES_DIR, "lena.jpg")
    messi = os.path.join(TEST_IMAGES_DIR, "messi.jpg")
    if not (os.path.exists(lena) and os.path.exists(messi)):
        print("XATO: test rasmlari yo'q. download_test_images.py ni ishga tushiring.")
        return 1

    # Setup — known_faces ga faqat Lena (shifrlangan), baza yozuvlarini tozalash
    crypto_store.save_face("Lena", cv2.imread(lena))
    attendance.delete_child("Lena")
    attendance.delete_child("Messi")

    n = recognizer.load_known_faces()
    print(f"[Baza] {n} ta tanish yuz yuklandi.\n")
    if n == 0:
        crypto_store.remove_face("Lena")
        print("XATO: baza bo'sh.")
        return 1

    results = []

    print("--- Test 1: Lena birinchi marta ---")
    _, _, labels1 = skeleton.process_frame(cv2.imread(lena),
                                           save_name="skeleton_lena.jpg")
    ok1 = (any("Lena" in l for l in labels1)
           and attendance.today_count("Lena") == 1)
    print(f"   natija: {'OK' if ok1 else 'XATO'}\n")
    results.append(ok1)

    print("--- Test 2: Lena ikkinchi marta (takror yozilmasligi kerak) ---")
    skeleton.process_frame(cv2.imread(lena))
    cnt = attendance.today_count("Lena")
    ok2 = cnt == 1
    print(f"   Lena yozuvlari soni: {cnt} (kutilgan: 1)")
    print(f"   natija: {'OK' if ok2 else 'XATO'}\n")
    results.append(ok2)

    print("--- Test 3: Messi (Notanish, yozilmasligi kerak) ---")
    _, _, labels3 = skeleton.process_frame(cv2.imread(messi),
                                           save_name="skeleton_messi.jpg")
    ok3 = (any("Notanish" in l for l in labels3)
           and attendance.today_count("Messi") == 0)
    print(f"   natija: {'OK' if ok3 else 'XATO'}\n")
    results.append(ok3)

    # Cleanup
    crypto_store.remove_face("Lena")
    attendance.delete_child("Lena")

    passed = sum(results)
    print(f"NATIJA: {passed}/3 test o'tdi.")
    return 0 if passed == 3 else 1


if __name__ == "__main__":
    sys.exit(main())
