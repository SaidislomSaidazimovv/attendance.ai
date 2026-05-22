"""AES-256 biometrik shifrlash testi (crypto_store).

Tekshiriladi:
  1. encrypt/decrypt   — asl baytlar to'liq tiklanadimi.
  2. save_face/load_face — yuz rasmi shifrlanib, qaytib ochiladimi.
  3. diskda OCHIQ saqlanmaydi — fayl JPEG sarlavhasiga ega emas.
  4. buzilgan fayl ochishda rad etiladi (GCM butunlik kafolati).
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import crypto_store

TEST_NAME = "TEST_CRYPTO_FACE"


def main():
    print("=== AES-256 biometrik shifrlash testi ===\n")
    results = []

    # 1) encrypt / decrypt
    data = b"biometrik-shablon-namuna-1234567890"
    blob = crypto_store.encrypt_bytes(data)
    back = crypto_store.decrypt_bytes(blob)
    ok1 = back == data and blob != data
    print(f"[1] encrypt/decrypt        -> {'OK' if ok1 else 'XATO'}")
    results.append(ok1)

    # 2) save_face / load_face
    img = np.full((120, 120, 3), 128, dtype=np.uint8)
    cv2.circle(img, (60, 60), 30, (255, 255, 255), -1)
    path = crypto_store.save_face(TEST_NAME, img)
    loaded = crypto_store.load_face(TEST_NAME)
    ok2 = loaded is not None and loaded.shape == img.shape
    print(f"[2] save_face/load_face    -> {'OK' if ok2 else 'XATO'}")
    results.append(ok2)

    # 3) diskda shifrlangan — JPEG sehrli baytlari (FF D8) bo'lmasligi kerak
    with open(path, "rb") as f:
        raw = f.read()
    ok3 = raw[:2] != b"\xff\xd8"
    print(f"[3] diskda shifrlangan     -> {'OK' if ok3 else 'XATO'}  "
          f"(fayl hajmi {len(raw)} bayt)")
    results.append(ok3)

    # 4) buzilgan fayl ochilmasligi kerak (GCM autentifikatsiyasi)
    buzilgan = bytearray(raw)
    buzilgan[-1] ^= 0xFF
    ok4 = False
    try:
        crypto_store.decrypt_bytes(bytes(buzilgan))
    except Exception:
        ok4 = True
    print(f"[4] buzilgan fayl rad etildi -> {'OK' if ok4 else 'XATO'}")
    results.append(ok4)

    crypto_store.remove_face(TEST_NAME)

    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
