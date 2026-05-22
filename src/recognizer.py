"""Yuz tanish — yuzni ro'yxatdagi odamlar bilan solishtiradi.

DeepFace (ArcFace modeli) yuzni 512 o'lchamli vektorga (embedding)
aylantiradi. recognize() yangi yuz vektorini bazadagi vektorlar bilan
kosinus o'xshashligi bo'yicha solishtiradi va eng yaqinini topadi.
"""
import numpy as np
from deepface import DeepFace

import crypto_store
import config
import detector

_MODEL_NAME = "ArcFace"
_known = []   # [(ism, embedding(np.ndarray)), ...]


def _embed(face_bgr):
    """Yuz tasviridan (BGR) embedding vektorini chiqaradi."""
    reps = DeepFace.represent(
        face_bgr,
        model_name=_MODEL_NAME,
        detector_backend="skip",     # yuz allaqachon kesib olingan
        enforce_detection=False,
    )
    return np.array(reps[0]["embedding"], dtype=np.float32)


def _cosine(a, b):
    """Ikki vektor orasidagi kosinus o'xshashligi (1.0 = bir xil)."""
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))


def _largest_face_crop(image):
    """Rasmdan eng katta yuzni kesib oladi (topilmasa None)."""
    faces = detector.detect_faces(image)
    if not faces:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    return image[y:y + h, x:x + w]


def load_known_faces(folder=None):
    """Shifrlangan yuz fayllaridan tanish yuzlar bazasini quradi.

    Har bir `.enc` fayl AES-256 bilan ochiladi (crypto_store), fayl nomi =
    bola ismi. Yuklangan yuzlar sonini qaytaradi.
    """
    global _known
    _known = []
    for person in crypto_store.list_faces():
        img = crypto_store.load_face(person)
        if img is None:
            print(f"  ogohlantirish: {person} yuz faylini ochib bo'lmadi")
            continue
        crop = _largest_face_crop(img)
        if crop is None:
            print(f"  ogohlantirish: {person} faylida yuz topilmadi")
            continue
        _known.append((person, _embed(crop)))
    return len(_known)


def recognize(face_bgr):
    """Yuz tasvirini taniydi.

    Qaytaradi: (ism, o'xshashlik). Ro'yxatda topilmasa
    ("Notanish", eng_yaqin_o'xshashlik).
    """
    if not _known:
        return "Notanish", 0.0
    emb = _embed(face_bgr)
    best_name, best_sim = "Notanish", -1.0
    for name, kemb in _known:
        sim = _cosine(emb, kemb)
        if sim > best_sim:
            best_sim, best_name = sim, name
    if best_sim >= config.RECOGNITION_SIM_THRESHOLD:
        return best_name, best_sim
    return "Notanish", best_sim
