"""Webcam'dan enrollment testi — to'liq sikl.

Kameradan ro'yxatga oladi, so'ng yana kameradan kadr olib, o'sha odamni
taniydimi tekshiradi. Foydalanuvchi shu davomda kamera oldida turishi kerak.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import crypto_store
import detector
import enrollment
import recognizer
import attendance
from camera import open_camera, grab_frame

TEST_NAME = "TEST_WEBCAM_PERSON"


def _crop_largest(image):
    faces = detector.detect_faces(image)
    if not faces:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    return image[y:y + h, x:x + w]


def main():
    face_path = crypto_store.face_path(TEST_NAME)   # shifrlangan .enc fayli
    if os.path.exists(face_path):
        os.remove(face_path)
    attendance.delete_child(TEST_NAME)

    print("=== Webcam enrollment testi ===\n")
    results = []

    # 1) Webcam'dan ro'yxatga olish
    print("[1] Webcam'dan ro'yxatga olinyapti — kameraga qarab turing...")
    ok, msg = enrollment.enroll_from_webcam(TEST_NAME, guruh="Test guruhi")
    print(f"    -> {ok}: {msg}")
    results.append(ok is True)
    if not ok:
        return 1

    # 2) Yuz fayli saqlandimi
    file_ok = os.path.exists(face_path)
    print(f"[2] yuz fayli saqlandi  -> {file_ok}")
    results.append(file_ok)

    # 3) Yangi kadr olib, o'sha odamni tanib ko'ramiz
    recognizer.load_known_faces()
    cap = open_camera(config.CAMERA_INDEX)
    frame = None
    for _ in range(15):
        ok2, fr = grab_frame(cap)
        if ok2 and fr is not None:
            frame = fr
        time.sleep(0.03)
    cap.release()

    crop = _crop_largest(frame) if frame is not None else None
    if crop is not None and crop.size > 0:
        name, sim = recognizer.recognize(crop)
        rec_ok = name == TEST_NAME
        print(f"[3] yangi kadrda tanish -> {name} ({sim:.2f})  kutilgan: {TEST_NAME}")
    else:
        rec_ok = False
        print("[3] yangi kadrda yuz topilmadi")
    results.append(rec_ok)

    # Tozalash
    if os.path.exists(face_path):
        os.remove(face_path)
    attendance.delete_child(TEST_NAME)
    recognizer.load_known_faces()

    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
