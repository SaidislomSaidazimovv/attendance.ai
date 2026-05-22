"""Liveness integratsiyasi testi — passiv anti-spoofing quvurga ulanganmi.

1. HAQIQIY yo'l: Lena rasmi -> tanildi + haqiqiy -> davomatga yoziladi.
2. SOXTA yo'l  : liveness 'soxta' desa -> tanildi, lekin davomatga
                 YOZILMAYDI va "SOXTA" deb belgilanadi.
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
import liveness
import main as pipeline

TEST_IMAGES_DIR = os.path.join(config.BASE_DIR, "test_images")


def main():
    lena = os.path.join(TEST_IMAGES_DIR, "lena.jpg")
    if not os.path.exists(lena):
        print("XATO: lena.jpg yo'q.")
        return 1

    # Setup — known_faces ga faqat Lena (shifrlangan)
    crypto_store.save_face("Lena", cv2.imread(lena))
    n = recognizer.load_known_faces()
    print(f"[Baza] {n} ta tanish yuz.\n")

    results = []

    # --- Test 1: HAQIQIY yo'l (real liveness) ---
    print("--- Test 1: HAQIQIY yuz (liveness o'tadi) ---")
    attendance.delete_child("Lena")
    _, _, labels1 = pipeline.process_frame(cv2.imread(lena))
    ok1 = (any("Lena" in l and "SOXTA" not in l for l in labels1)
           and attendance.today_count("Lena") == 1)
    print(f"   labels={labels1}  Lena yozuvlari={attendance.today_count('Lena')}")
    print(f"   natija: {'OK' if ok1 else 'XATO'}\n")
    results.append(ok1)

    # --- Test 2: SOXTA yo'l (liveness'ni majburan 'soxta' qilamiz) ---
    print("--- Test 2: SOXTA yuz (liveness rad etadi) ---")
    attendance.delete_child("Lena")
    orig = liveness.check_passive
    liveness.check_passive = lambda img: (False, 0.10)   # majburan "soxta"
    try:
        _, _, labels2 = pipeline.process_frame(cv2.imread(lena))
    finally:
        liveness.check_passive = orig
    ok2 = (any("SOXTA" in l for l in labels2)
           and attendance.today_count("Lena") == 0)
    print(f"   labels={labels2}  Lena yozuvlari={attendance.today_count('Lena')}")
    print(f"   natija: {'OK' if ok2 else 'XATO'}\n")
    results.append(ok2)

    # Cleanup
    crypto_store.remove_face("Lena")
    attendance.delete_child("Lena")

    passed = sum(results)
    print(f"NATIJA: {passed}/2 test o'tdi.")
    return 0 if passed == 2 else 1


if __name__ == "__main__":
    sys.exit(main())
