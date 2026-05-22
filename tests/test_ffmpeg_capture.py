"""ffmpeg orqali HP kameradan TO'G'RIDAN-TO'G'RI kadr olishni sinash.

Agar bu ishlasa — OBS umuman kerak bo'lmaydi.
DIQQAT: OBS to'liq yopiq bo'lishi kerak (HP kamerani bo'shatish uchun).
"""
import glob
import os
import subprocess
import sys

import imageio_ffmpeg

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config

CAMERA_NAME = "HP TrueVision HD Camera"


def main():
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    # eski test fayllarini tozalash
    for f in glob.glob(os.path.join(config.OUTPUT_DIR, "ff_test_*.jpg")):
        os.remove(f)

    out_pattern = os.path.join(config.OUTPUT_DIR, "ff_test_%02d.jpg")
    cmd = [
        ffmpeg, "-hide_banner",
        "-f", "dshow",
        "-i", f"video={CAMERA_NAME}",
        "-frames:v", "12",
        "-y", out_pattern,
    ]
    print(f"[Test] ffmpeg bilan '{CAMERA_NAME}' dan kadr olinyapti...\n")
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=40,
        )
    except subprocess.TimeoutExpired:
        print("XATO: ffmpeg javob bermadi (timeout).")
        return 1

    # ffmpeg log (rezolyutsiya, xatolar shu yerda)
    print("--- ffmpeg log (oxiri) ---")
    print(result.stderr[-1800:])
    print("--------------------------\n")

    saved = sorted(glob.glob(os.path.join(config.OUTPUT_DIR, "ff_test_*.jpg")))
    if saved:
        last = saved[-1]
        size = os.path.getsize(last)
        print(f"NATIJA: OK - {len(saved)} ta kadr olindi. Oxirgi: {last} ({size} bayt)")
        print("        ffmpeg HP kamerasini TO'G'RIDAN-TO'G'RI ocha oldi — OBS KERAK EMAS!")
        return 0
    print("NATIJA: XATO - kadr olinmadi (yuqoridagi ffmpeg log'iga qarang).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
