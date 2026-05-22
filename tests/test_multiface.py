"""Ko'p yuz testi — bir kadrda bir necha yuzni qayta ishlash.

lena + messi rasmlari yonma-yon qo'yiladi (2 yuzli kadr) va quvur ikkala
yuzni ham aniqlab, alohida belgilashi tekshiriladi.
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
import attendance
import main as pipeline

TEST_IMAGES_DIR = os.path.join(config.BASE_DIR, "test_images")


def _resize_h(img, h):
    """Rasmni balandligi h bo'ladigan qilib o'lchamini o'zgartiradi."""
    scale = h / img.shape[0]
    return cv2.resize(img, (int(img.shape[1] * scale), h))


def main():
    lena = os.path.join(TEST_IMAGES_DIR, "lena.jpg")
    messi = os.path.join(TEST_IMAGES_DIR, "messi.jpg")
    if not (os.path.exists(lena) and os.path.exists(messi)):
        print("XATO: test rasmlari yo'q.")
        return 1

    # 2 yuzli kadr yasaymiz (lena + messi yonma-yon)
    combined = cv2.hconcat([
        _resize_h(cv2.imread(lena), 400),
        _resize_h(cv2.imread(messi), 400),
    ])

    # Lena ni ro'yxatga olamiz (shifrlangan; Messi notanish bo'lib qoladi)
    crypto_store.save_face("Lena", cv2.imread(lena))
    attendance.delete_child("Lena")
    recognizer.load_known_faces()

    saved_liveness = config.LIVENESS_ENABLED
    config.LIVENESS_ENABLED = False   # bu test faqat ko'p yuzga qaratilgan

    print("=== Ko'p yuz testi ===\n")
    results = []

    # 1) Detektor 2 ta yuzni topadimi
    faces = detector.detect_faces(combined)
    print(f"[1] aniqlangan yuzlar soni: {len(faces)}  (kutilgan: 2)")
    results.append(len(faces) == 2)

    # 2) Quvur ikkala yuzni alohida belgilaydimi
    _, faces2, labels = pipeline.process_frame(combined, save_name="multiface.jpg")
    has_lena = any("Lena" in l for l in labels)
    has_notanish = any("Notanish" in l for l in labels)
    print(f"[2] labels: {labels}")
    print(f"    Lena topildi: {has_lena},  Notanish topildi: {has_notanish}")
    results.append(len(faces2) == 2 and has_lena and has_notanish)

    # Tozalash
    config.LIVENESS_ENABLED = saved_liveness
    crypto_store.remove_face("Lena")
    attendance.delete_child("Lena")

    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
