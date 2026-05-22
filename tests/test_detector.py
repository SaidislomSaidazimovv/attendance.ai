"""Yuz aniqlash testi: test_images papkasidagi har bir rasmda yuz topadi,
ramka chizib output papkasiga saqlaydi va natijani tahlil qiladi.
"""
import os
import sys

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
from detector import detect_faces, draw_boxes

TEST_IMAGES_DIR = os.path.join(config.BASE_DIR, "test_images")


def main():
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    if not os.path.isdir(TEST_IMAGES_DIR):
        print(f"XATO: {TEST_IMAGES_DIR} yo'q. Avval download_test_images.py.")
        return 1

    images = sorted(
        f for f in os.listdir(TEST_IMAGES_DIR)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    )
    if not images:
        print("XATO: test_images papkasida rasm yo'q.")
        return 1

    total_faces = 0
    print(f"[Test] {len(images)} ta rasm tekshirilyapti...\n")
    for name in images:
        path = os.path.join(TEST_IMAGES_DIR, name)
        img = cv2.imread(path)
        if img is None:
            print(f"  {name}: o'qilmadi")
            continue
        faces = detect_faces(img)
        total_faces += len(faces)
        annotated = draw_boxes(img, faces)
        out_path = os.path.join(config.OUTPUT_DIR, f"detected_{name}")
        cv2.imwrite(out_path, annotated)
        h, w = img.shape[:2]
        print(f"  {name} ({w}x{h}px): {len(faces)} ta yuz topildi")
        for i, (x, y, fw, fh) in enumerate(faces):
            print(f"      yuz {i + 1}: x={x} y={y} w={fw} h={fh}")
        print(f"      saqlandi -> {out_path}")

    print(f"\nNATIJA: jami {total_faces} ta yuz, {len(images)} ta rasmda.")
    return 0 if total_faces > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
