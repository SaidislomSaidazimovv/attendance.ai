"""Bola qo'shish (enrollment) testi.

Rasmdan ro'yxatga olish: yuz fayli saqlanadimi, DB yozuvi yaratiladimi,
keyin recognizer o'sha bolani taniydimi.
"""
import os
import sys

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import crypto_store
import database
import detector
import enrollment
import recognizer
import attendance
from database import Sportchi

TEST_IMAGES_DIR = os.path.join(config.BASE_DIR, "test_images")
TEST_NAME = "TEST_ENROLL_LENA"


def _crop_largest(image):
    faces = detector.detect_faces(image)
    if not faces:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    return image[y:y + h, x:x + w]


def main():
    lena = os.path.join(TEST_IMAGES_DIR, "lena.jpg")
    if not os.path.exists(lena):
        print("XATO: lena.jpg yo'q.")
        return 1

    face_path = crypto_store.face_path(TEST_NAME)   # shifrlangan .enc fayli
    # Tozalash
    if os.path.exists(face_path):
        os.remove(face_path)
    attendance.delete_child(TEST_NAME)

    print("=== Enrollment testi ===\n")
    results = []

    # 1) Rasmdan ro'yxatga olish
    img = cv2.imread(lena)
    ok, msg = enrollment.enroll(TEST_NAME, img, guruh="Quyosh guruhi",
                                ota_ona_telefoni="+998901234567")
    print(f"[1] enroll          -> {ok}: {msg}")
    results.append(ok is True)

    # 2) known_faces fayli yaratildimi
    file_ok = os.path.exists(face_path)
    print(f"[2] yuz fayli        -> {file_ok}  ({face_path})")
    results.append(file_ok)

    # 3) DB yozuvi yaratildimi (guruh ham bog'landimi)
    s = database.get_session()
    sportchi = s.query(Sportchi).filter_by(ism=TEST_NAME).first()
    db_ok = (sportchi is not None and sportchi.guruh is not None
             and sportchi.guruh.nom == "Quyosh guruhi")
    s.close()
    print(f"[3] DB yozuvi        -> {db_ok}")
    results.append(db_ok)

    # 4) recognizer ro'yxatga olingan bolani taniydimi
    recognizer.load_known_faces()
    name, sim = recognizer.recognize(_crop_largest(img))
    rec_ok = name == TEST_NAME
    print(f"[4] tanish           -> {name} ({sim:.2f})  kutilgan: {TEST_NAME}")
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
