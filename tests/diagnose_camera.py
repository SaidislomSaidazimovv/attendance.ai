"""Kamera diagnostikasi — qaysi indeks+backend ishlaydi va qaysi biri
haqiqiy kamera (har bir ishlaydigan kameradan kadr saqlanadi).
"""
import os

os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")

import time

import cv2

OUT = os.path.join(os.path.dirname(__file__), "..", "output")
os.makedirs(OUT, exist_ok=True)

BACKENDS = [("MSMF", cv2.CAP_MSMF), ("DSHOW", cv2.CAP_DSHOW)]

print(f"OpenCV versiyasi: {cv2.__version__}\n")
working = []
for bname, b in BACKENDS:
    for idx in range(4):
        cap = cv2.VideoCapture(idx, b)
        opened = cap.isOpened()
        frame = None
        if opened:
            for _ in range(15):
                ok, fr = cap.read()
                if ok and fr is not None:
                    frame = fr
                    break
                time.sleep(0.1)
        cap.release()
        if frame is not None:
            path = os.path.join(OUT, f"cam_{bname}_{idx}.jpg")
            cv2.imwrite(path, frame)
            print(f"  {bname:6s} index={idx}: ISHLAYDI  {frame.shape[1]}x{frame.shape[0]}  -> {path}")
            working.append((bname, idx))
        else:
            print(f"  {bname:6s} index={idx}: yo'q (opened={opened})")

print(f"\nNATIJA: ishlaydigan kameralar: {working}")
