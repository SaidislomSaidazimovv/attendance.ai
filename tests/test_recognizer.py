"""Yuz tanish testi.

known_faces papkasiga faqat Lena qo'shiladi, so'ng 3 holat tekshiriladi:
 1. Lena rasmi          -> "Lena"      (tanish ishlaydimi)
 2. O'zgartirilgan Lena -> "Lena"      (mustahkamlik: aylantirilgan+yorqin)
 3. Messi rasmi         -> "Notanish"  (ro'yxatda yo'q -> rad etish)
"""
import os
import shutil
import sys

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import crypto_store
import detector
import recognizer

TEST_IMAGES_DIR = os.path.join(config.BASE_DIR, "test_images")


def _largest_crop(path):
    img = cv2.imread(path)
    if img is None:
        return None
    faces = detector.detect_faces(img)
    if not faces:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    return img[y:y + h, x:x + w]


def main():
    lena = os.path.join(TEST_IMAGES_DIR, "lena.jpg")
    messi = os.path.join(TEST_IMAGES_DIR, "messi.jpg")
    if not (os.path.exists(lena) and os.path.exists(messi)):
        print("XATO: test rasmlari yo'q. download_test_images.py ni ishga tushiring.")
        return 1

    # known_faces ga faqat Lena ni qo'shamiz (shifrlangan)
    crypto_store.save_face("Lena", cv2.imread(lena))
    print("[Setup] known_faces ga 'Lena' (shifrlangan) qo'shildi.\n")

    n = recognizer.load_known_faces()
    print(f"[Baza] {n} ta tanish yuz yuklandi.\n")
    if n == 0:
        crypto_store.remove_face("Lena")
        print("XATO: baza bo'sh.")
        return 1

    results = []

    # 1) Lena -> Lena
    name, sim = recognizer.recognize(_largest_crop(lena))
    ok1 = name == "Lena"
    print(f"  Test 1 (Lena rasmi):          {name}  (o'xshashlik={sim:.3f})  -> {'OK' if ok1 else 'XATO'}")
    results.append(ok1)

    # 2) O'zgartirilgan Lena -> Lena
    crop2 = _largest_crop(lena)
    crop2 = cv2.flip(crop2, 1)                                # gorizontal aylantirish
    crop2 = cv2.convertScaleAbs(crop2, alpha=1.2, beta=20)    # yorqinroq
    name2, sim2 = recognizer.recognize(crop2)
    ok2 = name2 == "Lena"
    print(f"  Test 2 (o'zgartirilgan Lena): {name2}  (o'xshashlik={sim2:.3f})  -> {'OK' if ok2 else 'XATO'}")
    results.append(ok2)

    # 3) Messi -> Notanish
    name3, sim3 = recognizer.recognize(_largest_crop(messi))
    ok3 = name3 == "Notanish"
    print(f"  Test 3 (Messi, ro'yxatda yo'q): {name3}  (o'xshashlik={sim3:.3f})  -> {'OK' if ok3 else 'XATO'}")
    results.append(ok3)

    crypto_store.remove_face("Lena")   # tozalash — known_faces bo'sh qoladi

    passed = sum(results)
    print(f"\nNATIJA: {passed}/3 test o'tdi.")
    return 0 if passed == 3 else 1


if __name__ == "__main__":
    sys.exit(main())
