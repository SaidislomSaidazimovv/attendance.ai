"""Yuz aniqlash — kadrda yuzlarni topadi.

OpenCV YuNet (FaceDetectorYN) DNN modeli ishlatiladi — Haar cascade'dan
ancha aniq: kichik, qiya va burchakli yuzlarni ham topadi. Model yengil
(~340 KB) va og'ir kutubxona (tensorflow) talab qilmaydi. Model birinchi
marta avtomatik yuklab olinadi.

Tashqi interfeys: detect_faces(frame) -> [(x, y, w, h), ...]
                  draw_boxes(frame, faces) -> annotatsiyalangan kadr
"""
import os
import urllib.request

import cv2

import config

_MODEL_URL = ("https://github.com/opencv/opencv_zoo/raw/main/models/"
              "face_detection_yunet/face_detection_yunet_2023mar.onnx")
_MODEL_PATH = os.path.join(config.MODELS_DIR,
                           "face_detection_yunet_2023mar.onnx")

# Dizayn tizimi ranglari (UI-REJA.md 5-qism), OpenCV BGR tartibida
COLOR_GREEN = (74, 163, 22)    # #16A34A — tanildi (KIRDI)
COLOR_RED = (38, 38, 220)      # #DC2626 — ogohlantirish (notanish/soxta)
COLOR_BLUE = (235, 99, 37)     # #2563EB — chiqdi (CHIQDI)

_detector = None


def _ensure_model():
    """Model fayli yo'q bo'lsa, yuklab oladi."""
    if not os.path.exists(_MODEL_PATH):
        os.makedirs(config.MODELS_DIR, exist_ok=True)
        print("YuNet yuz aniqlash modeli yuklab olinmoqda...")
        urllib.request.urlretrieve(_MODEL_URL, _MODEL_PATH)
        size = os.path.getsize(_MODEL_PATH)
        print(f"Model saqlandi: {_MODEL_PATH} ({size} bayt)")
    return _MODEL_PATH


def _get_detector():
    """YuNet detektorini bir marta yaratadi (keyin qayta ishlatiladi)."""
    global _detector
    if _detector is None:
        path = _ensure_model()
        # argumentlar: model, config, input_size, score_threshold,
        #              nms_threshold, top_k
        _detector = cv2.FaceDetectorYN.create(path, "", (320, 320), 0.6, 0.3, 5000)
    return _detector


def detect_faces(frame):
    """Kadrda yuzlarni topadi.

    Qaytaradi: [(x, y, w, h), ...] — har bir yuzning to'rtburchagi.
    """
    det = _get_detector()
    h, w = frame.shape[:2]
    det.setInputSize((w, h))
    _, faces = det.detect(frame)
    if faces is None:
        return []
    result = []
    for f in faces:
        x, y = max(0, int(f[0])), max(0, int(f[1]))
        fw, fh = int(f[2]), int(f[3])
        result.append((x, y, fw, fh))
    return result


def draw_boxes(frame, faces, color=COLOR_GREEN, labels=None, colors=None):
    """Yuzlar atrofiga ramka chizadi va yangi kadr qaytaradi.

    labels — ixtiyoriy: har bir yuz uchun matn ro'yxati.
    colors — ixtiyoriy: har bir yuz uchun alohida rang ro'yxati
             (holatga qarab: yashil = tanildi, qizil = notanish/soxta).
    """
    out = frame.copy()
    for i, (x, y, w, h) in enumerate(faces):
        c = colors[i] if (colors and i < len(colors)) else color
        cv2.rectangle(out, (x, y), (x + w, y + h), c, 2)
        if labels and i < len(labels):
            cv2.putText(out, str(labels[i]), (x, max(y - 8, 14)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, c, 2)
    return out
