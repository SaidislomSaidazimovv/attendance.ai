"""Skaner ekrani testi — holatga qarab ranglar va sarlavha bandi.

Lena (tanildi) -> yashil ramka. Messi (Notanish) -> qizil ramka.
Annotatsiyalangan rasmlar output papkasiga saqlanadi (vizual tekshirish uchun).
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
    messi = os.path.join(TEST_IMAGES_DIR, "messi.jpg")
    if not (os.path.exists(lena) and os.path.exists(messi)):
        print("XATO: test rasmlari yo'q.")
        return 1

    # Setup — Lena ni ro'yxatga olamiz (shifrlangan)
    crypto_store.save_face("Lena", cv2.imread(lena))
    attendance.delete_child("Lena")
    recognizer.load_known_faces()

    print("=== Skaner ekrani testi ===\n")
    results = []

    # 1) Lena -> tanildi (yashil ramka kutiladi)
    _, _, labels1 = pipeline.process_frame(cv2.imread(lena),
                                           save_name="scanner_lena.jpg")
    ok1 = any("Lena" in l for l in labels1)
    print(f"[1] Lena : labels={labels1}  -> {'OK (yashil)' if ok1 else 'XATO'}")
    results.append(ok1)

    # 2) Messi -> Notanish (qizil ramka kutiladi)
    _, _, labels2 = pipeline.process_frame(cv2.imread(messi),
                                           save_name="scanner_messi.jpg")
    ok2 = any("Notanish" in l for l in labels2)
    print(f"[2] Messi: labels={labels2}  -> {'OK (qizil)' if ok2 else 'XATO'}")
    results.append(ok2)

    # 3) Skaner sarlavha bandi
    overlay = pipeline.draw_scanner_overlay(cv2.imread(lena))
    overlay_path = os.path.join(config.OUTPUT_DIR, "scanner_overlay.jpg")
    cv2.imwrite(overlay_path, overlay)
    ok3 = os.path.exists(overlay_path)
    print(f"[3] Sarlavha bandi -> {overlay_path}  {'OK' if ok3 else 'XATO'}")
    results.append(ok3)

    # Cleanup
    crypto_store.remove_face("Lena")
    attendance.delete_child("Lena")

    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
