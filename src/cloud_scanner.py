"""Brauzer kamerasidan kelgan kadrlarni qayta ishlovchi skaner.

Mahalliy scanner.py serverning o'z kamerasini ishlatadi. Bu modul esa
KADRNI BRAUZER yuboradi — linkni ochgan har kim O'Z web-kamerasi bilan
tizimni sinaydi.

Har bir brauzer yagona `session_id` ga ega. Server har sessiya holatini
saqlaydi (tanilgan ism, faol liveness bosqichi) — shunda liveness bir
nechta kadr bo'ylab ishlaydi.

Faol liveness — IKKI BOSQICH: avval bosh burish, so'ng ko'z pirpiratish.
Har bosqich uchun 5 soniya beriladi — fotosurat na boshini bura oladi,
na ko'zini pirpirata oladi. Bajarilmasa — soxta urinish.
"""
import base64
import random
import threading
import time

import cv2
import numpy as np

import attendance
import config
import detector
import liveness
import notifier
import recognizer

_SESSION_TTL = 120        # soniya — eski sessiyalar tozalanadi
_DONE_HOLD = 7            # qayd etilgach, shuncha soniya "tayyor" turadi
_MISS_LIMIT = 6           # shuncha kadr yuz ko'rinmasa — sessiya yangilanadi
_CHALLENGE_TTL = 5.0      # soniya — har bosqich (burish/pirpirat) shu vaqtda
_SOXTA_HOLD = 3.0         # soxta deb belgilangach, xabar shuncha soniya turadi
_BLINK_DROP = 0.70        # EAR ochiq ko'zdan shu nisbatdan past tushsa — blink

_lock = threading.Lock()
_sessions = {}            # session_id -> holat dict

# Faol liveness buyruqlari: (head_direction qaytaradigan qiymat, foydalanuvchiga
# aytiladigan matn). Kamera odamni "aks" ko'rinishida oladi — foydalanuvchi
# o'ngga bursa, tasvirda yuz chapga siljiydi. Shu sababli matn teskari.
_CHALLENGES = [
    ("chap", "o'ngga"),
    ("o'ng", "chapga"),
]


def decode_image(image_b64):
    """data-URL yoki xom base64 dan BGR tasvir ochadi (xato bo'lsa None)."""
    if not image_b64:
        return None
    if "," in image_b64:
        image_b64 = image_b64.split(",", 1)[1]
    try:
        data = base64.b64decode(image_b64)
        arr = np.frombuffer(data, dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)
    except Exception:
        return None


def _new_session():
    return {"name": None, "sim": 0.0, "logged": False, "holat": None,
            "challenge": None, "challenge_text": "", "challenge_at": 0.0,
            "head_done": False, "blink_done": False, "ear_open": 0.0,
            "miss": 0, "done_at": 0.0, "soxta_at": 0.0, "last": time.time()}


def _cleanup():
    now = time.time()
    for k in [k for k, v in _sessions.items()
              if now - v["last"] > _SESSION_TTL]:
        _sessions.pop(k, None)


def _resp(holat, ism, xabar, kirdi_chiqdi):
    return {"holat": holat, "ism": ism, "xabar": xabar,
            "kirdi_chiqdi": kirdi_chiqdi}


def process(session_id, bgr):
    """Bitta kadrni qayta ishlaydi va holat (dict) qaytaradi."""
    if bgr is None or bgr.size == 0:
        return _resp("XATO", None, "Kadr o'qilmadi", None)

    h, w = bgr.shape[:2]

    with _lock:
        _cleanup()
        ses = _sessions.get(session_id)
        if ses is None:
            ses = _new_session()
            _sessions[session_id] = ses
        ses["last"] = time.time()

    # --- qayd etilgan: biroz "tayyor" ushlab turamiz ---
    if ses["logged"]:
        if time.time() - ses["done_at"] > _DONE_HOLD:
            with _lock:
                _sessions[session_id] = _new_session()
        else:
            return _resp("QAYD_ETILDI", ses["name"],
                         f"{ses['name']} — {ses['holat']} qayd etildi",
                         ses["holat"])

    # --- soxta deb belgilangan: xabarni biroz ushlab, so'ng tozalaymiz ---
    if ses["soxta_at"]:
        if time.time() - ses["soxta_at"] > _SOXTA_HOLD:
            with _lock:
                _sessions[session_id] = _new_session()
        else:
            return _resp("SOXTA", None,
                         "Soxta urinish — qaytadan urinib ko'ring", None)

    faces = detector.detect_faces(bgr)
    if not faces:
        ses["miss"] += 1
        if ses["miss"] > _MISS_LIMIT:
            with _lock:
                _sessions[session_id] = _new_session()
        return _resp("KUTILMOQDA", None,
                     "Yuzingizni kameraga ko'rsating", None)
    ses["miss"] = 0

    x, y, bw, bh = max(faces, key=lambda f: f[2] * f[3])
    crop = bgr[y:y + bh, x:x + bw]
    if crop.size == 0:
        return _resp("KUTILMOQDA", None, "Yuzingizni kameraga ko'rsating",
                     None)

    # --- 1: hali tanilmagan — tanish + passiv anti-spoofing ---
    if ses["name"] is None:
        name, sim = recognizer.recognize(crop)
        if name == "Notanish":
            return _resp("NOTANISH", None,
                         "Notanish yuz — avval ro'yxatdan o'ting", None)
        if config.LIVENESS_ENABLED:
            is_real, _score = liveness.check_passive(bgr)
            if not is_real:
                return _resp("SOXTA", None,
                             "Soxta urinish — jonli yuz kerak", None)
        ses["name"] = name
        ses["sim"] = sim
        direction, text = random.choice(_CHALLENGES)
        ses["challenge"] = direction
        ses["challenge_text"] = text
        ses["challenge_at"] = time.time()
        return _resp("BURING", name,
                     f"Tasdiqlash: boshingizni {text} buring (5s)", None)

    # --- 2: tanilgan — faol liveness (bosh burish + ko'z pirpiratish) ---
    # Har bosqich 5 soniya ichida bajarilishi shart. Bajarilmasa — soxta
    # (fotosurat na boshini bura oladi, na ko'zini pirpirata oladi).
    qolgan = _CHALLENGE_TTL - (time.time() - ses["challenge_at"])
    if qolgan <= 0:
        ses["soxta_at"] = time.time()
        return _resp("SOXTA", None,
                     "Vaqt tugadi — talab bajarilmadi, soxta urinish", None)

    try:
        lm = liveness.get_landmarks(bgr)
    except Exception:
        lm = None

    # --- 2a: bosh burish bosqichi ---
    if not ses["head_done"]:
        direction = (liveness.head_direction(lm, w, h)
                     if lm is not None else "markaz")
        if direction != ses["challenge"]:
            return _resp("BURING", ses["name"],
                         f"Boshingizni {ses['challenge_text']} buring "
                         f"({int(qolgan) + 1}s)", None)
        # bosh burildi — endi ko'z bosqichi, yangi 5 soniya beriladi
        ses["head_done"] = True
        ses["challenge_at"] = time.time()
        return _resp("PIRPIRAT", ses["name"],
                     "Yaxshi! Endi ko'zingizni pirpirating (5s)", None)

    # --- 2b: ko'z pirpiratish bosqichi ---
    if not ses["blink_done"]:
        if lm is not None:
            ear = liveness.eye_aspect_ratio(lm, w, h)
            if ear > ses["ear_open"]:        # ochiq ko'z darajasi (eng katta EAR)
                ses["ear_open"] = ear
            # EAR ochiq darajadan keskin pasaysa — ko'z yumildi
            if ses["ear_open"] > 0.15 and ear < ses["ear_open"] * _BLINK_DROP:
                ses["blink_done"] = True
        if not ses["blink_done"]:
            return _resp("PIRPIRAT", ses["name"],
                         f"Ko'zingizni bir-ikki marta pirpirating "
                         f"({int(qolgan) + 1}s)", None)

    # --- 3: ikkala bosqich o'tdi — davomat qaydi ---
    logged, holat = attendance.log_event(ses["name"])
    ses["logged"] = True
    ses["done_at"] = time.time()
    ses["holat"] = holat if logged else "QAYD ETILGAN"
    if logged:
        try:
            notifier.notify_event(ses["name"], holat,
                                  chat_id=attendance.get_chat_id(ses["name"]))
        except Exception as e:
            print(f"[cloud_scanner] Telegram xatosi: {e}")
    return _resp("QAYD_ETILDI", ses["name"],
                 f"{ses['name']} — {ses['holat']} qayd etildi",
                 holat if logged else None)
