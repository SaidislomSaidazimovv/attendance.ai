"""Passiv anti-spoofing (liveness) testi.

DeepFace CNN modeli kadrni "haqiqiy / soxta" deb baholaydi.
Statik rasmlar va (mavjud bo'lsa) jonli webcam kadrida sinaladi.

Test model haqiqatan ishlayotganini (0.000 emas, real score qaytarishini)
tasdiqlaydi. Haqiqiy/soxta aniqligini demoda jonli yuz + unga tutilgan
rasm bilan tekshiriladi.
"""
import os
import sys
import time

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import liveness

TEST_IMAGES_DIR = os.path.join(config.BASE_DIR, "test_images")


def main():
    print("=== Passiv anti-spoofing testi ===\n")
    results = []   # (label, is_real, score)

    # 1) Statik rasmlar
    for name in ("lena.jpg", "messi.jpg"):
        path = os.path.join(TEST_IMAGES_DIR, name)
        if not os.path.exists(path):
            continue
        is_real, score = liveness.check_passive(cv2.imread(path))
        results.append((name, is_real, score))
        verdict = "HAQIQIY" if is_real else "SOXTA"
        print(f"  {name:14s}: is_real={is_real}  ({verdict})  score={score:.3f}")

    # 2) Jonli webcam kadri (mavjud bo'lsa)
    print()
    try:
        from camera import open_camera, grab_frame
        cap = open_camera(config.CAMERA_INDEX)
        frame = None
        for _ in range(10):
            ok, fr = grab_frame(cap)
            if ok and fr is not None:
                frame = fr
            time.sleep(0.05)
        cap.release()
        if frame is not None:
            is_real, score = liveness.check_passive(frame)
            results.append(("webcam", is_real, score))
            verdict = "HAQIQIY" if is_real else "SOXTA"
            print(f"  webcam (jonli) : is_real={is_real}  ({verdict})  score={score:.3f}")
    except Exception as e:
        print(f"  webcam: o'tkazib yuborildi ({e})")

    print()
    if not results:
        print("NATIJA: XATO - hech narsa tekshirilmadi.")
        return 1

    model_working = any(s > 0.0 for _, _, s in results)
    if model_working:
        print(f"NATIJA: OK - passiv liveness modeli ishlayapti "
              f"({len(results)} ta kadr, real score qaytaryapti).")
        return 0
    print("NATIJA: XATO - model hamon 0.000 qaytaryapti.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
