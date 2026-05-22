"""Sportchi qo'shish (enrollment) — sportchini tizimga ro'yxatga olish.

Ro'yxatga olish 2 ishni bajaradi:
  1. Sportchining yuz rasmini SHIFRLAB known_faces/ papkasiga saqlaydi
     (AES-256, crypto_store) — recognizer shu fayllardan tanish yuzlar
     bazasini quradi.
  2. Sportchi yozuvini ma'lumotlar bazasiga (Sportchi jadvali) qo'shadi.

Bir xil ismli sportchi ikki marta ro'yxatga olinmaydi (takror tekshiruvi).
"""
import time

import attendance
import config
import crypto_store
import database
import detector
from database import Sportchi, Guruh


def _largest_face_crop(image):
    """Rasmdan eng katta yuzni biroz hoshiya bilan kesib oladi."""
    faces = detector.detect_faces(image)
    if not faces:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    pad = int(0.20 * max(w, h))
    H, W = image.shape[:2]
    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(W, x + w + pad), min(H, y + h + pad)
    return image[y0:y1, x0:x1]


def _get_or_create_guruh(session, nom):
    """Guruh nomini topadi yoki yaratadi. Nom bo'sh bo'lsa None qaytaradi."""
    nom = (nom or "").strip()
    if not nom:
        return None
    guruh = session.query(Guruh).filter_by(nom=nom).first()
    if guruh is None:
        guruh = Guruh(nom=nom)
        session.add(guruh)
        session.commit()
    return guruh


def is_registered(name):
    """Shu ismli sportchi allaqachon ro'yxatda bormi?"""
    s = database.get_session()
    try:
        return (s.query(Sportchi)
                .filter_by(ism=(name or "").strip())
                .first() is not None)
    finally:
        s.close()


def enroll(name, face_image, guruh="", tugilgan_sana="", ota_ona_ismi="",
           ota_ona_telefoni="", telegram_chat_id=""):
    """Sportchini ro'yxatga oladi.

    name       — sportchi ismi (known_faces fayli va bazada kalit sifatida).
    face_image — BGR rasm (webcam kadri yoki yuklangan rasm).
    guruh      — guruh nomi (topiladi yoki yaratiladi).

    Qaytaradi: (muvaffaqiyat: bool, xabar: str).
    """
    name = (name or "").strip()
    if not name:
        return False, "Ism bo'sh bo'lishi mumkin emas"
    if is_registered(name):
        return False, f"'{name}' allaqachon ro'yxatda bor"

    crop = _largest_face_crop(face_image)
    if crop is None or crop.size == 0:
        return False, "Rasmda yuz topilmadi — kameraga qarab qaytadan urining"

    # 1) Yuz rasmini SHIFRLAB known_faces/ ga saqlaymiz (AES-256)
    crypto_store.save_face(name, crop)

    # 2) Bazaga Sportchi yozuvini qo'shamiz
    s = database.get_session()
    try:
        guruh_obj = _get_or_create_guruh(s, guruh)
        sportchi = Sportchi(
            ism=name, tugilgan_sana=tugilgan_sana,
            guruh_id=(guruh_obj.id if guruh_obj else None),
            ota_ona_ismi=ota_ona_ismi, ota_ona_telefoni=ota_ona_telefoni,
            telegram_chat_id=telegram_chat_id, faol=True)
        s.add(sportchi)
        s.commit()
        sportchi_id = sportchi.id
    finally:
        s.close()

    return True, f"'{name}' ro'yxatga olindi (id={sportchi_id})"


def enroll_from_webcam(name, **kwargs):
    """Webcam'dan kadr olib, sportchini ro'yxatga oladi.

    Skaner xizmati ishlab turgan bo'lsa — kamerani qayta ochmasdan, o'sha
    xizmatning eng so'nggi kadridan foydalanadi (kamera bitta egaga tegishli).
    Aks holda kamerani o'zi ochadi.

    Qo'shimcha argumentlar enroll() ga uzatiladi (guruh, telefon, ...).
    """
    name = (name or "").strip()
    if not name:
        return False, "Ism bo'sh bo'lishi mumkin emas"
    if is_registered(name):
        return False, f"'{name}' allaqachon ro'yxatda bor"

    # 1-yo'l: skaner xizmati ishlayotgan bo'lsa, uning kadridan foydalanamiz
    try:
        import scanner
        if scanner.service.is_running():
            frame = scanner.service.latest_raw()
            if frame is not None:
                return enroll(name, frame, **kwargs)
    except Exception:
        pass

    # 2-yo'l: kamerani o'zimiz ochamiz (skaner to'xtagandan keyin bo'shashiga
    # vaqt kerak bo'lishi mumkin — bir marta qayta urinamiz)
    from camera import open_camera, grab_frame
    cap = None
    for urinish in range(2):
        try:
            cap = open_camera(config.CAMERA_INDEX)
            break
        except RuntimeError as e:
            if urinish == 0:
                time.sleep(2.0)   # kamera bo'shashini kutamiz
                continue
            return False, f"Kamera ochilmadi: {e}"

    frame = None
    for _ in range(15):          # kamera "qiziydi"
        ok, fr = grab_frame(cap)
        if ok and fr is not None:
            frame = fr
    cap.release()

    if frame is None:
        return False, "Webcam'dan kadr olinmadi"
    return enroll(name, frame, **kwargs)


def remove_enrollment(name):
    """Sportchini tizimdan to'liq o'chiradi — yuz fayli + baza yozuvi (cascade).

    Topilsa True, topilmasa False qaytaradi.
    """
    name = (name or "").strip()
    crypto_store.remove_face(name)
    return attendance.delete_sportchi(name)
