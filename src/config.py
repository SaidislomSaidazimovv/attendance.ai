"""Loyiha sozlamalari — barchasi bir joyda."""
import os
import sys

# Windows konsoli ba'zan cp1251 (kirill) kodlashda ishlaydi. DeepFace va
# boshqa kutubxonalar emoji chiqaradi -> UnicodeEncodeError bilan qulaydi.
# stdout/stderr ni UTF-8 ga o'tkazib, bu muammoni butun loyiha bo'yicha hal qilamiz.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# --- Papkalar ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KNOWN_FACES_DIR = os.path.join(BASE_DIR, "known_faces")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
MODELS_DIR = os.path.join(BASE_DIR, "models")

# --- Maxfiy sozlamalar (.env) ---
# Telegram token kabi maxfiy qiymatlar kodga emas, .env fayliga yoziladi.
# .env fayli repozitoriyga kiritilmaydi (namuna: .env.example).
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env"))
except Exception:
    pass

# --- Kamera ---
# None = ishlaydigan kamerani avtomatik qidiradi (tavsiya etiladi).
# Aniq raqam (0, 1, 2...) ham berish mumkin — kiosk rejimida tezroq.
CAMERA_INDEX = None

# --- Muassasa ---
MUASSASA_NOMI = "Yulduz bog'chasi"

# --- Yuz tanish ---
# Kosinus o'xshashligi chegarasi: shu qiymatdan yuqori bo'lsa "tanildi".
# Yuqori qiymat = qattiqroq (kamroq xato moslik). Test asosida sozlanadi.
RECOGNITION_SIM_THRESHOLD = 0.40

# --- Liveness (anti-spoofing) ---
# True bo'lsa, tanilgan yuz uchun passiv anti-spoofing tekshiriladi.
# Soxta (rasm/ekran) aniqlansa, davomat qayd etilmaydi.
LIVENESS_ENABLED = True

# --- Davomat ---
# Bir bola hodisasi (KIRDI/CHIQDI) qayd etilgach, shu soniyalar ichida uni
# qayta qayd etmaymiz — kamera oldida turganda takror toggle bo'lmasligi uchun.
EVENT_COOLDOWN_SECONDS = 20

# --- Ma'lumotlar bazasi ---
# SQLite (hozir) — bitta fayl, sozlashsiz, hackathon uchun ideal.
# PostgreSQL'ga o'tish uchun shu bitta qatorni o'zgartirish kifoya, masalan:
#   DATABASE_URL = "postgresql://user:parol@localhost/davomat"
DATABASE_URL = "sqlite:///" + os.path.join(BASE_DIR, "attendance.db")

# --- Telegram ---
# Token va chat ID .env faylidan o'qiladi (sozlanmasa — konsol zaxira rejimi).
#   TELEGRAM_BOT_TOKEN — @BotFather dan olinadi.
#   TELEGRAM_CHAT_ID   — umumiy zaxira chat (bolaga alohida chat_id berilmasa
#                        shu manzilga yuboriladi; demo uchun qulay).
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

# --- AI Insights (LLM) ---
# Gemini API kaliti .env faylidan o'qiladi. Sozlanmasa — AI Insights
# zaxira (shablon) rejimida ishlaydi, tizim baribir to'liq ishlaydi.
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
