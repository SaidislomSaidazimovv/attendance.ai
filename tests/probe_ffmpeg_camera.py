"""ffmpeg orqali kameralarni ko'rish — DirectShow qurilmalari ro'yxati.

ffmpeg kamerani NOMI bo'yicha ocha oladi (OpenCV faqat indeks bo'yicha).
Bu skript mavjud kameralarning aniq nomlarini chiqaradi.
"""
import subprocess

import imageio_ffmpeg

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
print(f"ffmpeg: {ffmpeg}\n")
print("=== DirectShow qurilmalari ===")

result = subprocess.run(
    [ffmpeg, "-hide_banner", "-f", "dshow", "-list_devices", "true", "-i", "dummy"],
    capture_output=True, text=True, encoding="utf-8", errors="replace",
)
# -list_devices ma'lumotni stderr ga chiqaradi
print(result.stderr)
