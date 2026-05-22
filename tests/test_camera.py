"""Webcam smoke-test: kamera ochilib, kadr olinadimi?

GUI'siz, bloklanmaydi — bir necha kadr oladi, snapshot saqlaydi, chiqadi.
"""
import os
import sys
import time

import cv2

# src papkasini import yo'liga qo'shamiz
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
from camera import open_camera, grab_frame


def main():
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    print(f"[1/3] Kamera ochilyapti (index={config.CAMERA_INDEX})...")
    try:
        cap = open_camera(config.CAMERA_INDEX)
    except RuntimeError as e:
        print(f"XATO: {e}")
        return 1

    print("[2/3] Kadrlar olinyapti (kamera qiziydi)...")
    ok, frame = False, None
    for _ in range(10):
        ok, frame = grab_frame(cap)
        time.sleep(0.05)
    cap.release()

    if not ok or frame is None:
        print("XATO: kadr olinmadi (kamera band yoki mavjud emas).")
        return 1

    h, w = frame.shape[:2]
    out_path = os.path.join(config.OUTPUT_DIR, "webcam_test.jpg")
    cv2.imwrite(out_path, frame)
    print("[3/3] Tahlil:")
    print(f"  - Kadr o'lchami : {w}x{h} piksel")
    print(f"  - Kanal soni    : {frame.shape[2] if frame.ndim == 3 else 1}")
    print(f"  - Snapshot      : {out_path}")
    print("NATIJA: OK - webcam ishlayapti.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
