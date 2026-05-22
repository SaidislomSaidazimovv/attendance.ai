"""AI davomat tizimi — asosiy quvur (pipeline) va skaner ekrani.

Kadr (webcam yoki rasm) -> yuz aniqlash -> yuz tanish -> LIVENESS (anti-spoofing)
-> davomat qaydi -> Telegram xabar. Skaner ekranida holatga qarab rangli ramka:
yashil = tanildi, qizil = notanish yoki soxta.

Foydalanish:
  python main.py                 # webcam'dan jonli skaner (kamerali kompyuterda)
  python main.py rasm.jpg        # bitta rasmni qayta ishlaydi (test/demo)
"""
import datetime
import os
import sys

import cv2

import config
import detector
import recognizer
import liveness
import notifier
import attendance


def _notify_event(name, holat):
    """Ota-onaga KIRDI yoki CHIQDI xabarini yuboradi (shaxsiy chat_id ga)."""
    notifier.notify_event(name, holat, chat_id=attendance.get_chat_id(name))


def process_frame(frame, save_name=None):
    """Bitta kadrni qayta ishlaydi: aniqlash -> tanish -> liveness -> qayd.

    Qaytaradi: (annotatsiyalangan_kadr, faces, labels).
    """
    faces = detector.detect_faces(frame)

    # Liveness — passiv anti-spoofing (kadr uchun bir marta hisoblanadi)
    is_real, live_score = True, 1.0
    if config.LIVENESS_ENABLED and faces:
        is_real, live_score = liveness.check_passive(frame)

    labels, colors = [], []
    for (x, y, w, h) in faces:
        crop = frame[y:y + h, x:x + w]
        if crop.size == 0:
            labels.append("?")
            colors.append(detector.COLOR_RED)
            continue

        name, sim = recognizer.recognize(crop)

        # Notanish — qizil ramka
        if name == "Notanish":
            labels.append(f"Notanish ({sim:.2f})")
            colors.append(detector.COLOR_RED)
            print(f"  -> Notanish yuz (o'xshashlik={sim:.2f}).")
            continue

        # Tanildi, lekin liveness "soxta" desa — qizil ramka, qayd ETILMAYDI
        if config.LIVENESS_ENABLED and not is_real:
            labels.append(f"SOXTA ({live_score:.2f})")
            colors.append(detector.COLOR_RED)
            print(f"  -> {name}: SOXTA aniqlandi (liveness={live_score:.2f}) "
                  f"— davomat qayd etilmadi.")
            continue

        # Haqiqiy va tanildi — holatga qarab KIRDI yoki CHIQDI qayd qilamiz
        logged, holat = attendance.log_event(name)
        if logged:
            _notify_event(name, holat)
            labels.append(f"{name} ({holat})")
            colors.append(detector.COLOR_GREEN if holat == "KIRDI"
                          else detector.COLOR_BLUE)
            print(f"  -> {name}: {holat} qayd etildi, xabar yuborildi.")
        else:
            # Cooldown ichida — tanilgan, lekin yangi yozuv yo'q
            labels.append(f"{name} ({sim:.2f})")
            colors.append(detector.COLOR_GREEN)
            print(f"  -> {name}: yaqinda qayd etilgan (cooldown).")

    annotated = detector.draw_boxes(frame, faces, labels=labels, colors=colors)
    if save_name:
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        out_path = os.path.join(config.OUTPUT_DIR, save_name)
        cv2.imwrite(out_path, annotated)
        print(f"  natija saqlandi: {out_path}")
    return annotated, faces, labels


def draw_scanner_overlay(frame):
    """Skaner ekraniga sarlavha bandini qo'shadi (muassasa nomi + soat)."""
    out = frame.copy()
    h, w = out.shape[:2]
    cv2.rectangle(out, (0, 0), (w, 38), (45, 45, 45), -1)
    title = f"{config.MUASSASA_NOMI} - Kirish nuqtasi"
    cv2.putText(out, title, (12, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (255, 255, 255), 1, cv2.LINE_AA)
    clock = datetime.datetime.now().strftime("%H:%M:%S")
    cv2.putText(out, clock, (w - 100, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (255, 255, 255), 1, cv2.LINE_AA)
    return out


def run_image(path):
    """Bitta rasmni qayta ishlaydi (kamerasiz test/demo uchun)."""
    img = cv2.imread(path)
    if img is None:
        print(f"XATO: rasm o'qilmadi: {path}")
        return 1
    print(f"[Rasm] {path} qayta ishlanyapti...")
    process_frame(img, save_name="skeleton_natija.jpg")
    return 0


def run_webcam():
    """Webcam'dan jonli ishlaydi — skaner ekrani."""
    from camera import open_camera, grab_frame
    try:
        cap = open_camera(config.CAMERA_INDEX)
    except RuntimeError as e:
        print(f"XATO: {e}")
        print("Maslahat: kamerasiz sinash uchun:  python main.py rasm.jpg")
        return 1
    print("[Skaner] Ishga tushdi. Chiqish uchun 'q' tugmasini bosing.")
    while True:
        ok, frame = grab_frame(cap)
        if not ok:
            break
        annotated, _, _ = process_frame(frame)
        annotated = draw_scanner_overlay(annotated)
        cv2.imshow("AI Davomat - Skaner", annotated)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cap.release()
    cv2.destroyAllWindows()
    return 0


def main():
    print("=== AI Davomat Nazorat Tizimi ===\n")
    print("[1] Tanish yuzlar yuklanyapti...")
    n = recognizer.load_known_faces()
    print(f"    {n} ta tanish yuz yuklandi.")
    print(f"[2] Liveness (anti-spoofing): "
          f"{'YOQILGAN' if config.LIVENESS_ENABLED else 'o`chiq'}\n")
    if n == 0:
        print("Ogohlantirish: known_faces papkasi bo'sh — hech kim tanilmaydi.")
        print("Yuz qo'shish uchun known_faces/ ga 'Ism.jpg' joylang.\n")

    if len(sys.argv) > 1:
        return run_image(sys.argv[1])
    return run_webcam()


if __name__ == "__main__":
    sys.exit(main())
