"""Liveness (jonlilik) tekshiruvi — anti-spoofing.

Loyihaning markaziy "wow" funksiyasi: rasm yoki ekran bilan aldashning
oldini oladi. Ikki qatlamli himoya:

  1. PASSIV — DeepFace CNN modeli kadrni "haqiqiy/soxta" deb baholaydi
              (foydalanuvchi aralashuvisiz, har kadrda).
  2. FAOL   — MediaPipe yuz nuqtalari bilan ko'z qisish (EAR) va bosh
              burilishini aniqlaydi. Tizim tasodifiy buyruq beradi
              ("ko'z qising" / "boshingizni buring") — rasm uni bajara olmaydi.
"""
import os
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
from deepface import DeepFace

import config


# ===================== 1-QATLAM: PASSIV =====================

def check_passive(image_bgr):
    """Passiv anti-spoofing: kadr jonli yuzmi yoki soxta (rasm/ekran)?

    DeepFace ning MiniFASNet modeli ishlatiladi.
    Qaytaradi: (is_real: bool, score: float). Yuz topilmasa (False, 0.0).
    """
    try:
        faces = DeepFace.extract_faces(
            image_bgr,
            detector_backend="opencv",
            anti_spoofing=True,
            enforce_detection=False,
        )
    except Exception as e:
        print(f"[liveness] passiv tekshiruv xatosi: {e}")
        return False, 0.0

    if not faces:
        return False, 0.0

    def _area(f):
        a = f.get("facial_area", {})
        return a.get("w", 0) * a.get("h", 0)

    face = max(faces, key=_area)
    is_real = bool(face.get("is_real", False))
    # DeepFace maydon nomi: antispoof_score (0-o'lchamli numpy array)
    score = float(face.get("antispoof_score", 0.0))
    return is_real, score


# ===================== 2-QATLAM: FAOL (MediaPipe Tasks API) =====================

# MediaPipe 0.10.x — yangi Tasks API. FaceLandmarker model fayli talab qiladi.
_LANDMARKER_URL = ("https://storage.googleapis.com/mediapipe-models/"
                   "face_landmarker/face_landmarker/float16/1/face_landmarker.task")
_LANDMARKER_PATH = os.path.join(config.MODELS_DIR, "face_landmarker.task")

# EAR (ko'z qisish) uchun ko'z nuqtalari indekslari — MediaPipe yuz topologiyasi.
# Tartib: [tashqi burchak, yuqori-1, yuqori-2, ichki burchak, past-1, past-2]
_LEFT_EYE = [362, 385, 387, 263, 373, 380]
_RIGHT_EYE = [33, 160, 158, 133, 153, 144]

_landmarker = None


def _ensure_landmarker_model():
    """FaceLandmarker model fayli yo'q bo'lsa, yuklab oladi."""
    if not os.path.exists(_LANDMARKER_PATH):
        os.makedirs(config.MODELS_DIR, exist_ok=True)
        print("MediaPipe FaceLandmarker modeli yuklab olinmoqda...")
        urllib.request.urlretrieve(_LANDMARKER_URL, _LANDMARKER_PATH)
        size = os.path.getsize(_LANDMARKER_PATH)
        print(f"Model saqlandi: {_LANDMARKER_PATH} ({size} bayt)")
    return _LANDMARKER_PATH


def _get_landmarker():
    """FaceLandmarker modelini bir marta yaratadi."""
    global _landmarker
    if _landmarker is None:
        path = _ensure_landmarker_model()
        options = mp_vision.FaceLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=path),
            running_mode=mp_vision.RunningMode.IMAGE,
            num_faces=1,
        )
        _landmarker = mp_vision.FaceLandmarker.create_from_options(options)
    return _landmarker


def get_landmarks(image_bgr):
    """Yuz nuqtalarini (landmarks) topadi.

    Ro'yxat (har biri .x, .y, .z normallashtirilgan) yoki None qaytaradi.
    """
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = _get_landmarker().detect(mp_image)
    if not result.face_landmarks:
        return None
    return result.face_landmarks[0]


def _dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def _ear_one(landmarks, idx, w, h):
    """Bitta ko'z uchun EAR (Eye Aspect Ratio)."""
    p = [(landmarks[i].x * w, landmarks[i].y * h) for i in idx]
    vertical = _dist(p[1], p[5]) + _dist(p[2], p[4])
    horizontal = _dist(p[0], p[3])
    return vertical / (2.0 * horizontal + 1e-8)


def eye_aspect_ratio(landmarks, w, h):
    """Ikki ko'zning o'rtacha EAR qiymati.

    Ko'z ochiq bo'lsa ~0.25-0.40; yumilganda ~0.15 dan past tushadi.
    """
    left = _ear_one(landmarks, _LEFT_EYE, w, h)
    right = _ear_one(landmarks, _RIGHT_EYE, w, h)
    return (left + right) / 2.0


def head_direction(landmarks, w, h):
    """Bosh yo'nalishi: 'markaz', 'chap' yoki 'o'ng'.

    Burun uchining yuz kengligidagi nisbiy o'rni bo'yicha baholanadi.
    """
    nose_x = landmarks[1].x * w
    left_edge = landmarks[234].x * w
    right_edge = landmarks[454].x * w
    span = right_edge - left_edge
    if abs(span) < 1e-6:
        return "markaz"
    ratio = (nose_x - left_edge) / span
    if ratio < 0.42:
        return "chap"
    if ratio > 0.58:
        return "o'ng"
    return "markaz"


class BlinkDetector:
    """Adaptiv ko'z qisish (blink) detektori.

    Har bir odamning EAR qiymati har xil (ko'z shakli, ko'zoynak, masofa)
    — shuning uchun qat'iy chegara ishlamaydi. Bu detektor "ochiq ko'z"
    darajasini (baseline) o'zi o'rganadi va EAR shundan sezilarli (drop_ratio)
    pasaysa — ko'z yumildi deb hisoblaydi.
    """

    def __init__(self, drop_ratio=0.82, consec_frames=2):
        self.drop_ratio = drop_ratio          # baseline * shu = yopilish chegarasi
        self.consec_frames = consec_frames
        self._baseline = None
        self._closed = 0
        self.blink_count = 0

    def update(self, ear):
        """Bitta kadr EAR qiymatini qabul qiladi. Joriy blink sonini qaytaradi."""
        if self._baseline is None:
            self._baseline = ear
        # baseline = ochiq ko'z darajasi: yuqoriga tez, pastga juda sekin moslashadi
        if ear > self._baseline:
            self._baseline += 0.10 * (ear - self._baseline)
        else:
            self._baseline += 0.01 * (ear - self._baseline)

        threshold = self._baseline * self.drop_ratio
        if ear < threshold:
            self._closed += 1
        else:
            if self._closed >= self.consec_frames:
                self.blink_count += 1
            self._closed = 0
        return self.blink_count
