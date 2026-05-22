"""FastAPI backend — REST API.

Dashboard, skaner va boshqa interfeyslar shu API orqali ma'lumot oladi.

Ishga tushirish:
  python api.py
yoki:
  uvicorn api:app --host 0.0.0.0 --port 8000
"""
import base64
import datetime
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import attendance
import config
import crypto_store
import database
import enrollment
import scanner
from database import Bola

app = FastAPI(title="AI Davomat Nazorat Tizimi")

# Dashboard (React) boshqa portda ishlaydi — CORS ruxsat beriladi
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class DavomatSorov(BaseModel):
    """Davomat qayd qilish so'rovi (kamera/skaner backendga yuboradi)."""
    ism: str
    holat: str = "KIRDI"


class EnrollSorov(BaseModel):
    """Bola ro'yxatga olish so'rovi (enrollment ekranidan keladi)."""
    ism: str
    guruh: str = ""
    ota_ona_telefoni: str = ""
    telegram_chat_id: str = ""


class OchirishSorov(BaseModel):
    """Bolani o'chirish so'rovi."""
    ism: str


@app.get("/")
def bosh_sahifa():
    """Tizim holati."""
    return {"tizim": "AI Davomat Nazorat Tizimi", "holat": "ishlayapti"}


@app.get("/api/bolalar")
def bolalar_royxati():
    """Barcha bolalar ro'yxati."""
    s = database.get_session()
    try:
        rows = s.query(Bola).order_by(Bola.ism).all()
        return [
            {"id": b.id, "ism": b.ism, "guruh": b.guruh,
             "ota_ona_telefoni": b.ota_ona_telefoni,
             "telegram_chat_id": b.telegram_chat_id, "faol": b.faol}
            for b in rows
        ]
    finally:
        s.close()


@app.get("/api/dashboard")
def dashboard():
    """Dashboard ma'lumotlari: bugungi statistika va jonli oqim (KIRDI+CHIQDI)."""
    s = database.get_session()
    try:
        jami = s.query(Bola).filter_by(faol=True).count()
    finally:
        s.close()
    keldi = attendance.today_present_count()
    events = attendance.today_events()
    return {
        "sana": datetime.date.today().isoformat(),
        "jami_bolalar": jami,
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
    """Bolani ro'yxatga oladi — kameradan yuzni suratga olib enroll qiladi."""
    ok, xabar = enrollment.enroll_from_webcam(
        sorov.ism,
        guruh=sorov.guruh,
        ota_ona_telefoni=sorov.ota_ona_telefoni,
        telegram_chat_id=sorov.telegram_chat_id,
    )
    rasm_base64 = None
    if ok:
        jpeg = crypto_store.load_face_jpeg(sorov.ism.strip())
        if jpeg is not None:
            rasm_base64 = base64.b64encode(jpeg).decode("ascii")
    return {"ok": ok, "xabar": xabar, "rasm_base64": rasm_base64}


@app.post("/api/bolalar/ochirish")
def bola_ochirish(sorov: OchirishSorov):
    """Bolani tizimdan o'chiradi (yuz fayli + baza yozuvi)."""
    ochirildi = enrollment.remove_enrollment(sorov.ism)
    return {"ism": sorov.ism, "ochirildi": ochirildi}


# ===================== Skaner (real-time) =====================

@app.post("/api/skaner/boshlash")
def skaner_boshlash():
    """Skanerni ishga tushiradi — kamera ochiladi, oqim boshlanadi."""
    scanner.service.start()
    return {"ok": True, "ishlayapti": scanner.service.is_running()}


@app.post("/api/skaner/toxtatish")
def skaner_toxtatish():
    """Skanerni to'xtatadi — kamera bo'shatiladi."""
    scanner.service.stop()
    return {"ok": True, "ishlayapti": scanner.service.is_running()}


@app.get("/api/skaner/holat")
def skaner_holat():
    """Skanerning joriy holati (React paneli shuni ko'rsatadi)."""
    return scanner.service.status()


@app.get("/api/skaner/stream")
def skaner_stream():
    """Skaner video oqimi — MJPEG (browserda <img> orqali ko'rsatiladi)."""
    def gen():
        boundary = b"--frame\r\n"
        while True:
            jpeg = scanner.service.latest_jpeg()
            if jpeg is None:
                matn = ("Skaner ishga tushmoqda..."
                        if scanner.service.is_running() else "Skaner o'chiq")
                jpeg = scanner.placeholder_jpeg(matn)
            yield (boundary + b"Content-Type: image/jpeg\r\n\r\n"
                   + jpeg + b"\r\n")
            time.sleep(0.05)

    return StreamingResponse(
        gen(), media_type="multipart/x-mixed-replace; boundary=frame")


if __name__ == "__main__":
    import uvicorn
    print("Backend ishga tushyapti: http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)
