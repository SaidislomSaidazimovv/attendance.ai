"""Webcam + MediaPipe diagnostikasi — webcam kadrida yuz topiladimi?

Kadrni saqlaydi va YuNet hamda MediaPipe ikkalasi bilan yuz qidiradi.
"""
import os
import sys
import time

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import detector
import liveness
from camera import open_camera, grab_frame


def main():
    try:
        cap = open_camera(config.CAMERA_INDEX)
    except RuntimeError as e:
        print(f"XATO: {e}")
        return 1

    frame = None
    for _ in range(20):
        ok, fr = grab_frame(cap)
        if ok and fr is not None:
            frame = fr
        time.sleep(0.05)
    cap.release()

    if frame is None:
        print("XATO: kadr olinmadi.")
        return 1

    h, w = frame.shape[:2]
    out = os.path.join(config.OUTPUT_DIR, "webcam_now.jpg")
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    cv2.imwrite(out, frame)
    print(f"Kadr olindi: {w}x{h}  -> {out}\n")

    yunet = detector.detect_faces(frame)
    print(f"YuNet detektori    : {len(yunet)} ta yuz")

    lm = liveness.get_landmarks(frame)
    if lm is not None:
        ear = liveness.eye_aspect_ratio(lm, w, h)
        print(f"MediaPipe FaceMesh : {len(lm)} ta nuqta, EAR={ear:.3f}")
    else:
        print("MediaPipe FaceMesh : yuz topilmadi")

    return 0


if __name__ == "__main__":
    sys.exit(main())
