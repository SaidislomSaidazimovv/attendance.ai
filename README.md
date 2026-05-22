# Ishonch — Sport maktablari uchun AI davomat tizimi

> Firibgarlikka chidamli yuz-tanish davomat tizimi: sportchining haqiqatan
> kelganini "tirik odam" tekshiruvi bilan tasdiqlaydi, ota-onaga real vaqtda
> xabar beradi va ketib qolish xavfini AI yordamida oldindan aniqlaydi.

**Build with AI: EdTech Hackathon** — General Education yo'nalishi.

---

## Muammo

Sport maktablari va bolalar sport klublarida davomat hali ham qog'ozda yoki
karta orqali yuritiladi. Buni aldash oson — boshqa kishi belgilashi mumkin.
Ota-ona bola mashg'ulotga bordi-bormaganini bilmaydi. Natijada to'lov nizolari,
murabbiy vaqtining yo'qolishi va bolalarning sezilmay ketib qolishi.

## Yechim

Eshikka o'rnatilgan kamera sportchini avtomatik taniydi, **anti-spoofing** bilan
soxta urinishni rad etadi, davomatni qayd qiladi va ota-onaga Telegram orqali
xabar beradi. Tizimning AI qatlami davomat ma'lumotidan **kelajakni o'qiydi** —
qaysi sportchi ketib qolishi mumkinligini oldindan aytadi.

## Asosiy imkoniyatlar

- **Yuz tanish** — sportchini kamerada avtomatik aniqlaydi (YuNet + ArcFace).
- **2 qatlamli anti-spoofing** — fotosurat, ekran yoki video bilan aldab
  bo'lmaydi (DeepFace MiniFASNet passiv + MediaPipe faol tekshiruv).
- **At-risk bashorat** — har sportchining davomat naqshini tahlil qilib,
  ketib qolish xavfini hisoblaydi (tushuntiriladigan, qoidaga asoslangan).
- **AI Insights** — LLM (Gemini) davomat raqamlarini murabbiy uchun tabiiy
  tilda xulosa va tavsiyaga aylantiradi. LLM ishlamasa — zaxira rejim.
- **Telegram xabarnoma** — ota-onaga real vaqtda keldi/chiqdi xabari.
- **AES-256 shifrlash** — biometrik ma'lumot shifrlangan saqlanadi.
- **Boshqaruv paneli** — bosh sahifa, xavf tahlili, skaner, sportchi qo'shish.

## Arxitektura

```
Kamera → Yuz aniqlash (YuNet) → Anti-spoofing → Yuz tanish (ArcFace)
       → Davomat (SQLite) → Telegram xabar
                          ↘ AI tahlil: at-risk skori + LLM Insights
Backend: FastAPI    Frontend: React + Vite + Tailwind
```

AI butunlay qurilmaning o'zida (edge) ishlaydi — internet uzilsa ham davomat
yoziladi, biometrik ma'lumot tashqariga chiqmaydi.

## Texnologiyalar

| Qatlam | Texnologiya |
|---|---|
| Yuz aniqlash | OpenCV YuNet |
| Yuz tanish | DeepFace (ArcFace) |
| Anti-spoofing | DeepFace MiniFASNet + MediaPipe |
| AI Insights | Google Gemini (LLM) |
| At-risk | Qoidaga asoslangan skoring (Python) |
| Backend | Python, FastAPI, SQLAlchemy, SQLite |
| Frontend | React, Vite, Tailwind CSS |
| Xabarnoma | Telegram Bot API |
| Shifrlash | AES-256-GCM (cryptography) |

## Ishga tushirish

### Talablar
- Python 3.11, Node.js 18+

### 1. Backend
```bash
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env        # sozlamalarni to'ldiring (ixtiyoriy)
cd src
python api.py                 # http://127.0.0.1:8000
```

### 2. Frontend
```bash
cd dashboard
npm install
npm run dev                   # http://localhost:5173
```

### 3. Demo ma'lumotlari (ixtiyoriy)
```bash
python tests/seed_demo.py     # namuna sportchilar va davomat tarixi
```

## Sozlamalar (.env)

`.env.example` faylini `.env` deb nusxalang va to'ldiring. Hammasi ixtiyoriy —
sozlanmasa, tizim zaxira rejimda to'liq ishlayveradi:

| O'zgaruvchi | Vazifa |
|---|---|
| `GEMINI_API_KEY` | AI Insights uchun ([aistudio.google.com/apikey](https://aistudio.google.com/apikey)) |
| `TELEGRAM_BOT_TOKEN` | Telegram xabarlari uchun (@BotFather) |
| `TELEGRAM_CHAT_ID` | Umumiy zaxira chat ID |

## Sinov

```bash
venv\Scripts\python.exe tests\test_database.py
venv\Scripts\python.exe tests\test_ai.py
venv\Scripts\python.exe tests\test_api.py
```

## Foydalanilgan AI / tashqi vositalar (oshkorlik)

- **OpenCV YuNet** — yuz aniqlash modeli (oldindan o'qitilgan).
- **DeepFace (ArcFace, MiniFASNet)** — yuz tanish va anti-spoofing.
- **MediaPipe FaceLandmarker** — faol liveness (yuz nuqtalari).
- **Google Gemini** — AI Insights uchun LLM (API).
- At-risk bashorati — qoidaga asoslangan o'z algoritmimiz (ML modeli emas).

## Cheklovlar (halol)

- Yuz tanish o'sib borayotgan bolalarda davriy yangilanishni talab qiladi.
- RGB kamera 3D niqob kabi murakkab hujumlarga to'liq kafolat bermaydi.
- Biometrika uchun ota-ona roziligi zarur.
- Tizim qaror qabul qilmaydi — faqat qayd etadi; yakuniy qaror insonda.
