"""Quvurda (pipeline) kirdi/chiqdi toggle testi.

Lena ni ro'yxatga olib, ketma-ket qayta ishlaymiz (cooldown=0):
label KIRDI -> CHIQDI -> KIRDI bo'lib almashishi kerak.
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
import main as pipeline

TEST_IMAGES_DIR = os.path.join(config.BASE_DIR, "test_images")


def main():
    lena = os.path.join(TEST_IMAGES_DIR, "lena.jpg")
    if not os.path.exists(lena):
        print("XATO: lena.jpg yo'q.")
        return 1

    crypto_store.save_face("Lena", cv2.imread(lena))
    attendance.delete_child("Lena")
    recognizer.load_known_faces()

    saved_cooldown = config.EVENT_COOLDOWN_SECONDS
    config.EVENT_COOLDOWN_SECONDS = 0   # toggle'ni darhol ko'rish uchun

    print("=== Quvur kirdi/chiqdi testi ===\n")
    results = []
    expected = ["KIRDI", "CHIQDI", "KIRDI"]
    img = cv2.imread(lena)
    for i, exp in enumerate(expected, 1):
        _, _, labels = pipeline.process_frame(img)
        label = labels[0] if labels else ""
        ok = exp in label
        print(f"[{i}] label='{label}'  kutilgan: {exp}  -> {'OK' if ok else 'XATO'}")
        results.append(ok)

    # Tozalash
    config.EVENT_COOLDOWN_SECONDS = saved_cooldown
    crypto_store.remove_face("Lena")
    attendance.delete_child("Lena")

    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
