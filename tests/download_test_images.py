"""Test uchun namuna yuz rasmlarini yuklab oladi.

Webcam bu muhitda mavjud bo'lmagani uchun, yuz aniqlash/tanishni
rasm bilan sinash uchun namuna rasmlar kerak. Manba — OpenCV
omborining barqaror GitHub raw havolalari.
"""
import os
import sys
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config

TEST_IMAGES_DIR = os.path.join(config.BASE_DIR, "test_images")

IMAGES = {
    "lena.jpg": "https://raw.githubusercontent.com/opencv/opencv/master/samples/data/lena.jpg",
    "messi.jpg": "https://raw.githubusercontent.com/opencv/opencv/master/samples/data/messi5.jpg",
}


def main():
    os.makedirs(TEST_IMAGES_DIR, exist_ok=True)
    ok = 0
    for name, url in IMAGES.items():
        dst = os.path.join(TEST_IMAGES_DIR, name)
        if os.path.exists(dst):
            print(f"  mavjud: {name}")
            ok += 1
            continue
        try:
            urllib.request.urlretrieve(url, dst)
            size = os.path.getsize(dst)
            print(f"  yuklandi: {name} ({size} bayt)")
            ok += 1
        except Exception as e:
            print(f"  XATO ({name}): {e}")
    print(f"NATIJA: {ok}/{len(IMAGES)} rasm tayyor -> {TEST_IMAGES_DIR}")
    return 0 if ok > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
