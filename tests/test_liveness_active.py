"""Faol liveness (MediaPipe) testi.

1) Statik rasm (lena): yuz nuqtalari, EAR va bosh yo'nalishi hisoblanadimi.
2) Jonli webcam: ~8 soniya kadr olinadi, EAR kuzatiladi, ko'z qisish
   (blink) sanaladi. Foydalanuvchi shu vaqtda bir necha marta ko'z qissin.
"""
import os
import sys
import time

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import liveness


def main():
    print("=== Faol liveness (MediaPipe) testi ===\n")

    # 1) Statik rasm — komponentlar ishlaydimi
    ok_static = False
    lena = os.path.join(config.BASE_DIR, "test_images", "lena.jpg")
    if os.path.exists(lena):
        img = cv2.imread(lena)
        h, w = img.shape[:2]
        lm = liveness.get_landmarks(img)
        if lm is not None:
            ear = liveness.eye_aspect_ratio(lm, w, h)
            direction = liveness.head_direction(lm, w, h)
            print("  [Statik lena.jpg]")
            print(f"    yuz nuqtalari  : {len(lm)} ta")
            print(f"    EAR (ko'z)     : {ear:.3f}  (ochiq ko'z ~0.25-0.40)")
            print(f"    bosh yo'nalishi: {direction}")
            ok_static = 0.10 < ear < 0.60
        else:
            print("  [Statik lena.jpg] yuz nuqtalari topilmadi")

    # 2) Jonli webcam — blink kuzatuvi
    print()
    blink_ok = False
    try:
        from camera import open_camera, grab_frame
        cap = open_camera(config.CAMERA_INDEX)
        detector = liveness.BlinkDetector()
        ears = []
        print("  [Webcam] ~8 soniya kuzatuv — kamerага qarab ko'z qisib turing...")
        t_end = time.time() + 8.0
        frames = 0
        while time.time() < t_end:
            ok, frame = grab_frame(cap)
            if not ok or frame is None:
                continue
            frames += 1
            h, w = frame.shape[:2]
            lm = liveness.get_landmarks(frame)
            if lm is not None:
                ear = liveness.eye_aspect_ratio(lm, w, h)
                ears.append(ear)
                detector.update(ear)
        cap.release()
        if ears:
            lowest = sorted(ears)[:5]
            print(f"    kadrlar         : {frames}, yuz topilgan: {len(ears)}")
            print(f"    EAR min/o'rta/max: {min(ears):.3f} / "
                  f"{sum(ears) / len(ears):.3f} / {max(ears):.3f}")
            print(f"    eng past 5 EAR  : {[round(v, 3) for v in lowest]}")
            print(f"    aniqlangan ko'z qisish: {detector.blink_count} marta")
            blink_ok = detector.blink_count >= 1
        else:
            print("    webcam kadrlarida yuz topilmadi")
    except Exception as e:
        print(f"  [Webcam] o'tkazib yuborildi ({e})")

    print()
    if ok_static and blink_ok:
        print("NATIJA: OK - faol liveness to'liq ishlaydi (EAR + blink aniqlandi).")
        return 0
    if ok_static:
        print("NATIJA: OK - komponentlar ishlaydi (EAR, bosh yo'nalishi).")
        print("        Blink aniqlanmadi — test vaqtida ko'z qisilmagan bo'lishi mumkin.")
        return 0
    print("NATIJA: XATO - faol liveness komponentlari ishlamadi.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
