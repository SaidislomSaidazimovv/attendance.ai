"""Biometrik ma'lumotlarni shifrlash — AES-256-GCM (ISO/IEC 24745 ruhida).

Yuz tasvirlari diskda OCHIQ saqlanmaydi. Har bir yuz fayli AES-256-GCM
algoritmi bilan shifrlanadi va `.enc` kengaytmasi bilan saqlanadi. Maxfiy
kalit alohida faylda (secret.key) turadi va u repozitoriyga kiritilmaydi.

ISO/IEC 24745 — biometrik shablonlarni himoyalash xalqaro standarti.
Bu modul standartning ikki asosiy talabini amalga oshiradi:
  - maxfiylik (confidentiality) — yuz fayli kalitsiz ochilmaydi;
  - butunlik (integrity) — GCM rejimi har bir faylga autentifikatsiya
    yorlig'ini qo'shadi, fayl o'zgartirilsa ochish rad etiladi.

AES-256-GCM:
  - kalit  = 256 bit (32 bayt);
  - nonce  = 96 bit (12 bayt), har shifrlashda yangi tasodifiy qiymat;
  - format = [nonce(12)] + [shifrlangan_matn + GCM_yorlig'i].
"""
import os

import cv2
import numpy as np
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import config

# Maxfiy kalit fayli — loyiha ildizida, repozitoriyga kiritilmaydi.
_KEY_PATH = os.path.join(config.BASE_DIR, "secret.key")
_NONCE_LEN = 12   # AES-GCM uchun tavsiya etilgan nonce uzunligi (96 bit)


def _load_or_create_key():
    """Maxfiy kalitni o'qiydi; mavjud bo'lmasa yangi 256-bit kalit yaratadi."""
    if os.path.exists(_KEY_PATH):
        with open(_KEY_PATH, "rb") as f:
            key = f.read()
        if len(key) == 32:
            return key
        print("[crypto] secret.key noto'g'ri uzunlikda — yangi kalit yaratiladi")
    key = AESGCM.generate_key(bit_length=256)
    with open(_KEY_PATH, "wb") as f:
        f.write(key)
    print(f"[crypto] yangi AES-256 kaliti yaratildi: {_KEY_PATH}")
    return key


_KEY = _load_or_create_key()
_AES = AESGCM(_KEY)


def encrypt_bytes(data):
    """Bayt ketma-ketligini shifrlaydi. Natija: nonce + shifrlangan matn."""
    nonce = os.urandom(_NONCE_LEN)
    return nonce + _AES.encrypt(nonce, data, None)


def decrypt_bytes(blob):
    """Shifrlangan blobni ochadi va asl baytlarni qaytaradi."""
    nonce, ciphertext = blob[:_NONCE_LEN], blob[_NONCE_LEN:]
    return _AES.decrypt(nonce, ciphertext, None)


def face_path(name):
    """Bola ismi uchun shifrlangan yuz fayli yo'li."""
    return os.path.join(config.KNOWN_FACES_DIR, f"{name}.enc")


def save_face(name, bgr_image):
    """Yuz tasvirini JPEG ga aylantirib, shifrlab `.enc` faylga saqlaydi."""
    ok, buf = cv2.imencode(".jpg", bgr_image)
    if not ok:
        raise RuntimeError("Yuz tasvirini JPEG ga aylantirib bo'lmadi")
    os.makedirs(config.KNOWN_FACES_DIR, exist_ok=True)
    path = face_path(name)
    with open(path, "wb") as f:
        f.write(encrypt_bytes(buf.tobytes()))
    return path


def load_face_jpeg(name):
    """Shifrlangan yuz faylini ochib, JPEG baytlarini qaytaradi (yo'q bo'lsa None)."""
    path = face_path(name)
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return decrypt_bytes(f.read())


def load_face(name):
    """Shifrlangan yuz faylini ochib, BGR tasvir qaytaradi (yo'q bo'lsa None)."""
    jpeg = load_face_jpeg(name)
    if jpeg is None:
        return None
    arr = np.frombuffer(jpeg, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


def remove_face(name):
    """Shifrlangan yuz faylini o'chiradi. Topilsa True qaytaradi."""
    path = face_path(name)
    if os.path.exists(path):
        os.remove(path)
        return True
    return False


def list_faces():
    """Shifrlangan yuz fayllaridagi ismlar ro'yxati (alifbo tartibida)."""
    folder = config.KNOWN_FACES_DIR
    if not os.path.isdir(folder):
        return []
    return [os.path.splitext(n)[0] for n in sorted(os.listdir(folder))
            if n.lower().endswith(".enc")]


def migrate_plaintext():
    """Eski ochiq .jpg/.jpeg/.png yuz fayllarini shifrlangan `.enc` ga o'tkazadi.

    O'tkazilgan fayllar soni qaytariladi. Demoda eski tartibdan yangisiga
    ma'lumot yo'qotmasdan o'tish uchun ishlatiladi.
    """
    folder = config.KNOWN_FACES_DIR
    if not os.path.isdir(folder):
        return 0
    migrated = 0
    for n in sorted(os.listdir(folder)):
        if not n.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        src = os.path.join(folder, n)
        img = cv2.imread(src)
        if img is None:
            continue
        save_face(os.path.splitext(n)[0], img)
        os.remove(src)
        migrated += 1
        print(f"[crypto] shifrlandi: {n}")
    return migrated
