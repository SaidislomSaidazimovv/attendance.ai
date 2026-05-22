"""Real-time skaner xizmati — kamerani fonda uzluksiz qayta ishlaydi.

Skaner web sahifasi (dashboard) shu xizmatdan video oqimi va holat oladi.

Ikki oqim (thread) bilan ishlaydi — video silliq, "real-time" bo'lishi uchun:
  - CAPTURE oqimi: kameradan kadr o'qiydi, yuz aniqlaydi, FAOL liveness
    (ko'z pirpiratish) ni har kadrda hisoblaydi, kadrni annotatsiyalaydi.
    Tez ishlaydi — video to'xtamaydi.
  - WORKER oqimi: og'ir vazifalar — yuzni tanish (DeepFace) va passiv
    anti-spoofing. Capture oqimini bloklamaydi.

Davomat faqat shu shartlar bajarilganda qayd etiladi:
  1. yuz ro'yxatdagi bola bilan mos keldi (tanish);
  2. passiv anti-spoofing "jonli" dedi (rasm/ekran emas);
  3. odam kamera oldida KO'ZINI PIRPIRATDI (faol liveness) — bu fotosurat
     yoki bosib chiqarilgan rasm bajara olmaydigan harakat.

Kamera bir vaqtda faqat bitta egaga tegishli — skaner ishlaganda
enrollment ham shu xizmatdan kadr oladi (latest_raw()).
"""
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


# --- Holat kodlari (React paneliga ham shu yuboriladi) ---
ST_OFF = "OFF"
ST_BOSHLANMOQDA = "BOSHLANMOQDA"
ST_KUTILMOQDA = "KUTILMOQDA"
ST_ANIQLANMOQDA = "ANIQLANMOQDA"
ST_NOTANISH = "NOTANISH"
ST_SOXTA = "SOXTA"
ST_PIRPIRAT = "PIRPIRAT"
ST_QAYD = "QAYD_ETILDI"
ST_XATO = "XATO"

# --- Sozlamalar ---
_FACE_MISSING_LIMIT = 12     # shuncha kadr yuz ko'rinmasa — sessiya tugaydi
_RECOG_INTERVAL = 1.0        # tanish so'rovlari orasidagi minimal vaqt (s)
_DONE_HOLD = 5.0             # qayd etilgach, shuncha soniya "tayyor" turadi

_GRAY = (110, 110, 110)      # BGR — neytral holat rangi


def _jpeg(frame, quality=80):
    """Kadrni JPEG baytlariga aylantiradi (MJPEG oqimi uchun)."""
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buf.tobytes() if ok else None


def placeholder_jpeg(text="Skaner o'chiq"):
    """Skaner o'chiq bo'lganda ko'rsatiladigan oddiy JPEG kadr."""
    img = np.full((360, 640, 3), 245, dtype=np.uint8)
    cv2.putText(img, text, (60, 190), cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                (130, 130, 130), 2, cv2.LINE_AA)
    return _jpeg(img)


class ScannerService:
    """Kamerani fonda boshqaradigan yagona skaner xizmati (singleton)."""

    def __init__(self):
        self._running = False
        self._lock = threading.Lock()
        self._cap = None
        self._cap_thread = None
        self._wrk_thread = None

        self._latest_jpeg = None     # annotatsiyalangan kadr (MJPEG uchun)
        self._latest_raw = None      # xom kadr (enrollment qayta ishlatadi)
        self._status = {"holat": ST_OFF, "ism": None,
                        "xabar": "Skaner o'chiq", "kirdi_chiqdi": None}

        # worker (tanish ishchisi) bilan aloqa kanali
        self._job = None             # tanishni kutayotgan kadr
        self._job_evt = threading.Event()
        self._result = None          # (ism, sim, is_real, score)

    # ===================== ommaviy interfeys =====================

    def is_running(self):
        return self._running

    def latest_jpeg(self):
        """Eng so'nggi annotatsiyalangan kadr (JPEG baytlari) yoki None."""
        with self._lock:
            return self._latest_jpeg

    def latest_raw(self):
        """Eng so'nggi xom kadr nusxasi (enrollment uchun) yoki None."""
        with self._lock:
            return None if self._latest_raw is None else self._latest_raw.copy()

    def status(self):
        """Joriy skaner holati (dict) — React paneli shuni ko'rsatadi."""
        with self._lock:
            s = dict(self._status)
        s["ishlayapti"] = self._running
        return s

    def start(self):
        """Skanerni ishga tushiradi (kamera capture oqimida ochiladi)."""
        if self._running:
            return
        self._running = True
        self._job_evt.clear()
        self._result = None
        self._set_status(ST_BOSHLANMOQDA, None, "Kamera ochilmoqda...", None)
        self._wrk_thread = threading.Thread(target=self._worker_loop,
                                            daemon=True)
        self._cap_thread = threading.Thread(target=self._capture_loop,
                                            daemon=True)
        self._wrk_thread.start()
        self._cap_thread.start()

    def stop(self):
        """Skanerni to'xtatadi va kamerani bo'shatadi (sinxron)."""
        if not self._running:
            return
        self._running = False
        self._job_evt.set()              # workerni uyg'otamiz
        t = self._cap_thread
        if t is not None:
            t.join(timeout=6)            # kamera bo'shashini kutamiz
        with self._lock:
            self._latest_jpeg = None
            self._latest_raw = None
            self._status = {"holat": ST_OFF, "ism": None,
                            "xabar": "Skaner o'chiq", "kirdi_chiqdi": None}

    # ===================== ichki yordamchilar =====================

    def _set_status(self, holat, ism, xabar, kirdi_chiqdi):
        with self._lock:
            self._status = {"holat": holat, "ism": ism, "xabar": xabar,
                            "kirdi_chiqdi": kirdi_chiqdi}

    def _store(self, frame):
        jpeg = _jpeg(frame)
        if jpeg is not None:
            with self._lock:
                self._latest_jpeg = jpeg

    def _overlay(self, frame, faces, labels, colors, banner, banner_color):
        """Kadrga ramka, yorliq, tepa-past banner qo'shadi."""
        out = detector.draw_boxes(frame, faces, labels=labels, colors=colors)
        h, w = out.shape[:2]
        # tepa banner — muassasa nomi + soat
        cv2.rectangle(out, (0, 0), (w, 36), (45, 45, 45), -1)
        cv2.putText(out, f"{config.MUASSASA_NOMI} - Kirish nuqtasi", (12, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1,
                    cv2.LINE_AA)
        clock = time.strftime("%H:%M:%S")
        cv2.putText(out, clock, (w - 104, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                    (255, 255, 255), 1, cv2.LINE_AA)
        # past banner — holat xabari
        cv2.rectangle(out, (0, h - 46), (w, h), banner_color, -1)
        cv2.putText(out, banner, (14, h - 15), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (255, 255, 255), 2, cv2.LINE_AA)
        return out

    # ===================== WORKER oqimi =====================

    def _worker_loop(self):
        """Og'ir vazifa: yuzni tanish + passiv anti-spoofing."""
        while self._running:
            if not self._job_evt.wait(timeout=0.5):
                continue
            self._job_evt.clear()
            with self._lock:
                job = self._job
                self._job = None
            if job is None or not self._running:
                continue
            frame, (x, y, w, h) = job
            try:
                crop = frame[y:y + h, x:x + w]
                name, sim = recognizer.recognize(crop)
                is_real, score = True, 1.0
                if name != "Notanish" and config.LIVENESS_ENABLED:
                    is_real, score = liveness.check_passive(frame)
                with self._lock:
                    self._result = (name, sim, is_real, score)
            except Exception as e:
                print(f"[scanner] worker xato: {e}")
                with self._lock:
                    self._result = ("Notanish", 0.0, True, 1.0)

    # ===================== CAPTURE oqimi =====================

    def _reset_session(self):
        """Sessiya holatini boshlang'ich qiymatlarga qaytaradi."""
        return {"name": None, "sim": 0.0, "logged": False, "holat": None,
                "base_blinks": 0, "state": None, "done_at": 0.0}

    def _capture_loop(self):
        """Kameradan kadr o'qiydi, qayta ishlaydi, annotatsiyalaydi."""
        from camera import open_camera
        try:
            recognizer.load_known_faces()
            self._cap = open_camera(config.CAMERA_INDEX)
        except Exception as e:
            self._set_status(ST_XATO, None, f"Kamera ochilmadi: {e}", None)
            self._running = False
            return

        blink = None
        missing = 0
        last_req = 0.0
        ses = self._reset_session()

        try:
            while self._running:
                ok, frame = self._cap.read()
                if not ok or frame is None:
                    time.sleep(0.03)
                    continue
                h, w = frame.shape[:2]
                with self._lock:
                    self._latest_raw = frame

                faces = detector.detect_faces(frame)

                # --- yuz yo'q ---
                if not faces:
                    missing += 1
                    if missing > _FACE_MISSING_LIMIT:
                        ses = self._reset_session()
                        blink = None
                    self._set_status(ST_KUTILMOQDA, None,
                                     "Yuzingizni kameraga ko'rsating", None)
                    self._store(self._overlay(
                        frame, [], [], [],
                        "Yuzingizni kameraga ko'rsating", _GRAY))
                    continue

                missing = 0
                box = max(faces, key=lambda f: f[2] * f[3])

                # --- FAOL liveness: FAQAT tanilgandan keyin, yuz cropida ---
                # MediaPipe har kadrda butun kadrda ishlasa video sekinlashadi.
                # Shuning uchun landmark faqat odam tanilganda va yuz bo'lagida
                # hisoblanadi.
                blinks = blink.blink_count if blink is not None else 0
                if ses["name"] is not None and not ses["logged"]:
                    bx, by, bw, bh = box
                    pad = int(0.20 * max(bw, bh))
                    x0, y0 = max(0, bx - pad), max(0, by - pad)
                    x1, y1 = min(w, bx + bw + pad), min(h, by + bh + pad)
                    fcrop = frame[y0:y1, x0:x1]
                    try:
                        lm = liveness.get_landmarks(fcrop)
                    except Exception:
                        lm = None
                    if lm is not None:
                        if blink is None:
                            blink = liveness.BlinkDetector()
                        ch, cw = fcrop.shape[:2]
                        ear = liveness.eye_aspect_ratio(lm, cw, ch)
                        blinks = blink.update(ear)

                # --- qayd etilgan: biroz "tayyor" ushlab turamiz ---
                if ses["logged"]:
                    if time.time() - ses["done_at"] > _DONE_HOLD:
                        ses = self._reset_session()
                        blink = None
                    else:
                        col = (detector.COLOR_GREEN if ses["holat"] == "KIRDI"
                               else detector.COLOR_BLUE)
                        self._store(self._overlay(
                            frame, [box], [f"{ses['name']} - {ses['holat']}"],
                            [col], f"{ses['name']}  {ses['holat']} qayd etildi",
                            col))
                        continue

                # --- worker natijasini yig'amiz ---
                with self._lock:
                    result = self._result
                    self._result = None
                if result is not None:
                    rname, rsim, rreal, _score = result
                    if rname == "Notanish":
                        ses["name"], ses["state"] = None, "unknown"
                    elif not rreal:
                        ses["name"], ses["state"] = None, "spoof"
                    else:
                        ses["name"], ses["sim"], ses["state"] = rname, rsim, None
                        ses["base_blinks"] = blinks

                # --- hali tanilmagan: tanish so'rovi yuboramiz ---
                if ses["name"] is None:
                    now = time.time()
                    if now - last_req > _RECOG_INTERVAL:
                        last_req = now
                        with self._lock:
                            self._job = (frame.copy(), box)
                        self._job_evt.set()

                # --- holatga qarab javob ---
                if ses["state"] == "spoof":
                    self._set_status(ST_SOXTA, None,
                                     "Soxta urinish — jonli yuz kerak", None)
                    self._store(self._overlay(
                        frame, [box], ["SOXTA"], [detector.COLOR_RED],
                        "Soxta urinish aniqlandi", detector.COLOR_RED))
                elif ses["state"] == "unknown":
                    self._set_status(ST_NOTANISH, None,
                                     "Notanish yuz — avval ro'yxatdan o'ting",
                                     None)
                    self._store(self._overlay(
                        frame, [box], ["Notanish"], [detector.COLOR_RED],
                        "Notanish yuz", detector.COLOR_RED))
                elif ses["name"] is None:
                    self._set_status(ST_ANIQLANMOQDA, None,
                                     "Aniqlanmoqda...", None)
                    self._store(self._overlay(
                        frame, [box], ["..."], [detector.COLOR_BLUE],
                        "Aniqlanmoqda...", detector.COLOR_BLUE))
                elif blinks - ses["base_blinks"] >= 1:
                    # tanilgan + ko'z pirpiratildi -> davomat qaydi
                    logged, holat = attendance.log_event(ses["name"])
                    ses["logged"] = True
                    ses["done_at"] = time.time()
                    if logged:
                        ses["holat"] = holat
                        try:
                            notifier.notify_event(
                                ses["name"], holat,
                                chat_id=attendance.get_chat_id(ses["name"]))
                        except Exception as e:
                            print(f"[scanner] xabar xatosi: {e}")
                        col = (detector.COLOR_GREEN if holat == "KIRDI"
                               else detector.COLOR_BLUE)
                        self._set_status(ST_QAYD, ses["name"],
                                         f"{ses['name']} — {holat} qayd etildi",
                                         holat)
                        self._store(self._overlay(
                            frame, [box], [f"{ses['name']} - {holat}"], [col],
                            f"{ses['name']}  {holat} qayd etildi", col))
                    else:
                        # cooldown — yaqinda allaqachon qayd etilgan
                        ses["holat"] = "QAYD ETILGAN"
                        self._set_status(ST_QAYD, ses["name"],
                                         f"{ses['name']} — yaqinda qayd etilgan",
                                         None)
                        self._store(self._overlay(
                            frame, [box], [ses["name"]],
                            [detector.COLOR_GREEN],
                            f"{ses['name']}  yaqinda qayd etilgan",
                            detector.COLOR_GREEN))
                else:
                    # tanilgan, ko'z pirpiratishni kutamiz
                    self._set_status(
                        ST_PIRPIRAT, ses["name"],
                        "Tasdiqlash uchun ko'zingizni pirpirating", None)
                    self._store(self._overlay(
                        frame, [box], [ses["name"]], [detector.COLOR_BLUE],
                        "Tasdiqlash: ko'zingizni pirpirating",
                        detector.COLOR_BLUE))
        finally:
            if self._cap is not None:
                try:
                    self._cap.release()
                except Exception:
                    pass
                self._cap = None


# Butun dastur uchun yagona skaner xizmati
service = ScannerService()
