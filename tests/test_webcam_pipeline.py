"""Webcam + to'liq quvur (pipeline) testi — bloklanmaydi.

Webcam'dan jonli kadr oladi va main.process_frame bilan qayta ishlaydi
(yuz aniqlash + tanish), natijani output papkasiga saqlaydi.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import recognizer
import main as skeleton
from camera import open_camera, grab_frame


def main():
    print("[1] Tanish yuzlar yuklanyapti...")
    n = recognizer.load_known_faces()
    print(f"    {n} ta tanish yuz.\n")

    print("[2] Webcam ochilyapti...")
    try:
        cap = open_camera(config.CAMERA_INDEX)
    except RuntimeError as e:
        print(f"XATO: {e}")
        return 1

    print("[3] Jonli kadr olinyapti...")
    frame = None
    for _ in range(10):
        ok, fr = grab_frame(cap)
        if ok and fr is not None:
            frame = fr
        time.sleep(0.05)
    cap.release()
    if frame is None:
        print("XATO: kadr olinmadi.")
        return 1

    print("[4] Quvur ishlayapti (aniqlash + tanish)...\n")
    _, faces, labels = skeleton.process_frame(frame, save_name="webcam_pipeline.jpg")

    print(f"\n[Natija] {len(faces)} ta yuz topildi: {labels}")
    if len(faces) > 0:
        print("NATIJA: OK - webcam quvuri uchma-uch ishlayapti.")
        return 0
    print("NATIJA: kadr olindi, lekin yuz topilmadi (kamera oldida hech kim yo'qmi?).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
