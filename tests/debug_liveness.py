"""DeepFace anti_spoofing chiqishini tekshirish — qaysi maydonlar bor va
qiymatlari qanday (score muammosini aniqlash uchun)."""
import os
import sys

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
from deepface import DeepFace

path = os.path.join(config.BASE_DIR, "test_images", "lena.jpg")
img = cv2.imread(path)

faces = DeepFace.extract_faces(
    img, detector_backend="opencv", anti_spoofing=True, enforce_detection=False
)
print(f"{len(faces)} ta yuz topildi\n")
for i, f in enumerate(faces):
    print(f"--- yuz {i} ---")
    for k, v in f.items():
        if hasattr(v, "shape"):
            print(f"  {k}: <array shape={v.shape}>")
        else:
            print(f"  {k}: {v!r}  (turi: {type(v).__name__})")
