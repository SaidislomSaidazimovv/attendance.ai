"""Kadr manbalari — webcam (ffmpeg yoki OpenCV), video fayl, rasm.

Muammo: zamonaviy noutbuk kameralari (HP TrueVision kabi) OpenCV ning
DSHOW/MSMF backend'lari orqali ochilmaydi. Yechim: ffmpeg kamerani NOMI
bo'yicha ocha oladi va ancha mustahkam ishlaydi.

open_camera() avval ffmpeg orqali HAQIQIY kamerani topadi (virtual
kameralarni — OBS, VTube — chetlab o'tadi). Topilmasa OpenCV ga qaytadi.
Ikkala holatda ham natija .read() va .release() interfeysiga ega bo'ladi,
shuning uchun qolgan kod uchun farqi yo'q.
"""
import os

# OpenCV MSMF backend ba'zi Windows kameralarida ochilmaydi — uni o'chiramiz.
os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")

import re
import subprocess
import sys
import time

import cv2
import numpy as np

try:
    import imageio_ffmpeg
    _FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    _FFMPEG = None

# Virtual kamera nomlari — bularni haqiqiy kamera deb hisoblamaymiz
_VIRTUAL_HINTS = ("obs", "virtual", "vtube", "splitcam", "manycam", "xsplit", "snap")

if sys.platform == "win32":
    _BACKENDS = [cv2.CAP_DSHOW, cv2.CAP_MSMF]
else:
    _BACKENDS = [cv2.CAP_ANY]

_WARMUP_TRIES = 15


# ===================== ffmpeg orqali kamera =====================

class FFmpegCamera:
    """ffmpeg subprocess orqali kameradan BGR kadr oqimini o'qiydi.

    OpenCV ocha olmaydigan zamonaviy kameralar uchun. cv2.VideoCapture
    kabi .read() va .release() interfeysini taqdim etadi.
    """

    def __init__(self, device_name, width, height):
        self.device_name = device_name
        self.width = width
        self.height = height
        self._frame_bytes = width * height * 3
        cmd = [
            _FFMPEG, "-hide_banner", "-loglevel", "error",
            "-f", "dshow", "-i", f"video={device_name}",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-",
        ]
        self._proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )

    def read(self):
        """Bitta kadr o'qiydi. (ok, frame) qaytaradi."""
        if self._proc is None or self._proc.stdout is None:
            return False, None
        raw = self._proc.stdout.read(self._frame_bytes)
        if not raw or len(raw) < self._frame_bytes:
            return False, None
        frame = np.frombuffer(raw, dtype=np.uint8).reshape(
            (self.height, self.width, 3)).copy()
        return True, frame

    def isOpened(self):
        return self._proc is not None and self._proc.poll() is None

    def release(self):
        """ffmpeg jarayonini to'xtatadi."""
        if self._proc is not None:
            try:
                if self._proc.stdout:
                    self._proc.stdout.close()
            except Exception:
                pass
            try:
                self._proc.terminate()
                self._proc.wait(timeout=2)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None


def _list_video_devices():
    """ffmpeg orqali dshow video qurilmalari nomlarini qaytaradi."""
    try:
        r = subprocess.run(
            [_FFMPEG, "-hide_banner", "-f", "dshow",
             "-list_devices", "true", "-i", "dummy"],
            capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=20,
        )
    except Exception:
        return []
    devices = []
    for line in r.stderr.splitlines():
        m = re.search(r'"([^"]+)"\s*\(video\)', line)
        if m:
            devices.append(m.group(1))
    return devices


def _probe_resolution(device_name):
    """Kamera rezolyutsiyasini aniqlaydi. (w, h) yoki None."""
    try:
        r = subprocess.run(
            [_FFMPEG, "-hide_banner", "-f", "dshow",
             "-i", f"video={device_name}", "-frames:v", "1", "-f", "null", "-"],
            capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=30,
        )
    except Exception:
        return None
    m = re.search(r"\b(\d{3,4})x(\d{3,4})\b", r.stderr)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None


def _try_ffmpeg_camera():
    """ffmpeg orqali haqiqiy (virtual emas) kamerani ochishga urinadi."""
    if not _FFMPEG:
        return None
    real = [d for d in _list_video_devices()
            if not any(h in d.lower() for h in _VIRTUAL_HINTS)]
    for name in real:
        res = _probe_resolution(name)
        if res is None:
            continue
        w, h = res
        time.sleep(0.3)   # qurilma to'liq bo'shashi uchun
        cam = FFmpegCamera(name, w, h)
        ok = False
        for _ in range(_WARMUP_TRIES):
            ok, _frame = cam.read()
            if ok:
                break
        if ok:
            print(f"[camera] ffmpeg orqali ochildi: '{name}' ({w}x{h})")
            return cam
        cam.release()
    return None


# ===================== OpenCV orqali kamera (zaxira) =====================

def _try_open_cv(index, backend):
    """OpenCV bilan kamera ochishga urinadi (kadr o'qib tasdiqlaydi)."""
    cap = cv2.VideoCapture(index, backend)
    if cap.isOpened():
        for _ in range(_WARMUP_TRIES):
            ok, frame = cap.read()
            if ok and frame is not None:
                return cap
            time.sleep(0.1)
    cap.release()
    return None


# ===================== Umumiy interfeys =====================

def open_camera(index=None):
    """Webcam'ni ochadi. .read() va .release() ga ega obyekt qaytaradi.

    1) Avval ffmpeg orqali haqiqiy kamera (OBS kabi virtual emas).
    2) Topilmasa — OpenCV VideoCapture (zaxira: tashqi USB kameralar uchun).
    Ishlaydigan kamera topilmasa RuntimeError ko'taradi.
    """
    cam = _try_ffmpeg_camera()
    if cam is not None:
        return cam

    if index is not None:
        for backend in _BACKENDS:
            cap = _try_open_cv(index, backend)
            if cap is not None:
                return cap
    for backend in _BACKENDS:
        for idx in range(5):
            cap = _try_open_cv(idx, backend)
            if cap is not None:
                print(f"[camera] OpenCV orqali ochildi: index={idx}")
                return cap

    raise RuntimeError("Ishlaydigan kamera topilmadi")


def open_video(path):
    """Video faylni ochadi va VideoCapture obyektini qaytaradi."""
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError(f"Video ochilmadi: {path}")
    return cap


def grab_frame(cap):
    """Bitta kadr oladi. (ok, frame) qaytaradi."""
    return cap.read()


def load_image(path):
    """Rasm faylini o'qiydi va kadr (numpy array) qaytaradi."""
    img = cv2.imread(path)
    if img is None:
        raise RuntimeError(f"Rasm o'qilmadi: {path}")
    return img
