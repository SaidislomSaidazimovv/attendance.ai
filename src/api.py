"""FastAPI backend — REST API.

Dashboard, skaner va boshqa interfeyslar shu API orqali ma'lumot oladi.

Ishga tushirish:
  python api.py
yoki:
  uvicorn api:app --host 0.0.0.0 --port 8000
"""
import base64
import datetime
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import attendance
import cloud_scanner
import config
import crypto_store
import database
import enrollment
import recognizer
from database import Sportchi, Guruh
from ai import insights, risk

app = FastAPI(title="AI Sport Davomat Tizimi")

# Dashboard (React) boshqa portda ishlaydi — CORS ruxsat beriladi
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _modellarni_isit():
    """Server ishga tushganda AI modellarni oldindan yuklaydi —
    birinchi check-in muzlamasligi uchun (warm-up)."""
    try:
        import numpy as np
        import detector
        import liveness
        import recognizer
        dummy = np.full((192, 192, 3), 128, dtype=np.uint8)
        detector.detect_faces(dummy)        # YuNet
        recognizer._embed(dummy)            # ArcFace
        liveness.warmup()                   # MiniFASNet + MediaPipe
        recognizer.load_known_faces()
        print("[api] AI modellar isitildi — tizim tayyor")
    except Exception as e:
        print(f"[api] warm-up xatosi: {e}")


class DavomatSorov(BaseModel):
    """Davomat qayd qilish so'rovi (kamera/skaner backendga yuboradi)."""
    ism: str
    holat: str = "KIRDI"


class EnrollSorov(BaseModel):
    """Sportchi ro'yxatga olish so'rovi (enrollment ekranidan keladi).

    `image` — brauzer kamerasidan olingan base64 (data-URL) kadr. MAJBURIY:
    server hech qachon o'z kamerasini ochmaydi (xavfsizlik talabi).
    """
    ism: str
    guruh: str = ""
    tugilgan_sana: str = ""
    ota_ona_telefoni: str = ""
    telegram_chat_id: str = ""
    image: str = ""


class OchirishSorov(BaseModel):
    """Sportchini o'chirish so'rovi."""
    ism: str


class SkanerKadr(BaseModel):
    """Brauzer kamerasidan kelgan bitta kadr (skaner uchun)."""
    session_id: str
    image: str


@app.get("/api/health")
def health():
    """Tizim holati — frontend aloqani shu orqali tekshiradi."""
    return {"tizim": "AI Sport Davomat Tizimi", "holat": "ishlayapti"}


@app.get("/api/sportchilar")
def sportchilar_royxati():
    """Barcha sportchilar ro'yxati (guruh nomi bilan)."""
    s = database.get_session()
    try:
        rows = s.query(Sportchi).order_by(Sportchi.ism).all()
        return [
            {"id": x.id, "ism": x.ism,
             "guruh": x.guruh.nom if x.guruh else "",
             "tugilgan_sana": x.tugilgan_sana,
             "ota_ona_telefoni": x.ota_ona_telefoni,
             "telegram_chat_id": x.telegram_chat_id, "faol": x.faol}
            for x in rows
        ]
    finally:
        s.close()


@app.get("/api/guruhlar")
def guruhlar_royxati():
    """Barcha guruhlar ro'yxati (sportchilar soni, murabbiy bilan)."""
    s = database.get_session()
    try:
        rows = s.query(Guruh).order_by(Guruh.nom).all()
        return [
            {"id": g.id, "nom": g.nom, "sport_turi": g.sport_turi,
             "jadval": g.jadval,
             "murabbiy": g.murabbiy.ism if g.murabbiy else "",
             "sportchilar_soni": len(g.sportchilar)}
            for g in rows
        ]
    finally:
        s.close()


@app.get("/api/dashboard")
def dashboard():
    """Dashboard ma'lumotlari: bugungi statistika va jonli oqim (KIRDI+CHIQDI)."""
    s = database.get_session()
    try:
        jami = s.query(Sportchi).filter_by(faol=True).count()
    finally:
        s.close()
    keldi = attendance.today_present_count()
    events = attendance.today_events()
    return {
        "sana": datetime.date.today().isoformat(),
        "jami_sportchilar": jami,
        "keldi": keldi,
        "kelmadi": max(jami - keldi, 0),
        "jonli_oqim": [
            {"ism": ism, "vaqt": vaqt.strftime("%H:%M:%S"), "holat": holat}
            for ism, vaqt, holat in events
        ],
    }


@app.post("/api/davomat")
def davomat_qayd(sorov: DavomatSorov):
    """Davomat hodisasini qayd qiladi (kamera/skaner yuboradi).

    Holat avtomatik aniqlanadi: KIRDI yoki CHIQDI (toggle).
    """
    logged, holat = attendance.log_event(sorov.ism)
    return {"ism": sorov.ism, "holat": holat, "qayd_etildi": logged}


@app.post("/api/enroll")
def enroll_endpoint(sorov: EnrollSorov):
    """Sportchini ro'yxatga oladi — brauzer kamerasidan kelgan rasm bilan.

    Server O'Z kamerasini hech qachon ochmaydi — `image` majburiy.
    """
    if not sorov.image:
        return {"ok": False, "xabar": "Rasm yuborilmadi", "rasm_base64": None}
    bgr = cloud_scanner.decode_image(sorov.image)
    if bgr is None:
        return {"ok": False, "xabar": "Kadr o'qilmadi", "rasm_base64": None}
    ok, xabar = enrollment.enroll(
        sorov.ism, bgr,
        guruh=sorov.guruh,
        tugilgan_sana=sorov.tugilgan_sana,
        ota_ona_telefoni=sorov.ota_ona_telefoni,
        telegram_chat_id=sorov.telegram_chat_id,
    )
    rasm_base64 = None
    if ok:
        # Yangi yuz darhol skanerga ko'rinishi uchun bazani qayta yuklaymiz
        try:
            recognizer.load_known_faces()
        except Exception as e:
            print(f"[api] recognizer reload xatosi: {e}")
        jpeg = crypto_store.load_face_jpeg(sorov.ism.strip())
        if jpeg is not None:
            rasm_base64 = base64.b64encode(jpeg).decode("ascii")
    return {"ok": ok, "xabar": xabar, "rasm_base64": rasm_base64}


@app.post("/api/sportchilar/ochirish")
def sportchi_ochirish(sorov: OchirishSorov):
    """Sportchini tizimdan o'chiradi (yuz fayli + baza yozuvi)."""
    ochirildi = enrollment.remove_enrollment(sorov.ism)
    return {"ism": sorov.ism, "ochirildi": ochirildi}


# ===================== AI tahlil =====================

@app.get("/api/at-risk")
def at_risk():
    """Ketib qolish xavfi ostidagi sportchilar — xavf skori bo'yicha."""
    return risk.barcha_xavf()


@app.get("/api/insights")
def ai_insights():
    """AI Insights — joriy davomat holati bo'yicha xulosa va tavsiya."""
    return insights.insight_yarat()


# ===================== Skaner — brauzer kamerasi =====================

@app.post("/api/skaner/tekshir")
def skaner_tekshir(kadr: SkanerKadr):
    """Brauzer kamerasidan kelgan bitta kadrni qayta ishlaydi.

    Linkni ochgan har kim O'Z web-kamerasi bilan tizimni sinaydi.
    Server O'Z (PC) kamerasini hech qachon ochmaydi — faqat yuborilgan
    rasmni tahlil qiladi.
    """
    bgr = cloud_scanner.decode_image(kadr.image)
    return cloud_scanner.process(kadr.session_id, bgr)


# ===================== Dashboard (statik fayllar) =====================
# Bitta servis: API ham, React dashboard ham shu portda ishlaydi. Shunda
# bitta ngrok linki yetarli — frontend nisbiy (/api/...) so'rov yuboradi.
# Mount eng oxirida — /api/* yo'llari avval ro'yxatdan o'tgani uchun ustun.
_DIST = os.path.join(os.path.dirname(__file__), "..", "dashboard", "dist")
if os.path.isdir(_DIST):
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="dashboard")
    print(f"[api] Dashboard ulandi: {_DIST}")
else:
    print(f"[api] Dashboard topilmadi — avval 'npm run build' qiling ({_DIST})")


if __name__ == "__main__":
    import uvicorn
    print("Backend ishga tushyapti: http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)
