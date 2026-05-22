"""Ma'lumotlar bazasi — SQLAlchemy ORM.

Sport maktablari uchun modellar:
  Murabbiy  — sport guruhiga biriktirilgan murabbiy.
  Guruh     — sport guruhi/jamoasi (futbol, gimnastika, suzish...).
  Sportchi  — sport maktabiga qatnaydigan bola.
  Davomat   — sportchining kelgan/ketgan vaqti (KIRDI / CHIQDI yozuvi).

Hozir SQLite ishlatiladi. PostgreSQL'ga o'tish uchun config.DATABASE_URL
ni o'zgartirish kifoya — bu modul o'zgarmaydi.
"""
import datetime

from sqlalchemy import (Boolean, Column, DateTime, ForeignKey, Integer,
                        String, create_engine)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

import config

Base = declarative_base()


class Murabbiy(Base):
    """Murabbiy — sport guruhini olib boradigan o'qituvchi."""
    __tablename__ = "murabbiylar"

    id = Column(Integer, primary_key=True)
    ism = Column(String(120), nullable=False)
    telefon = Column(String(40), default="")
    yaratilgan = Column(DateTime, default=datetime.datetime.now)

    guruhlar = relationship("Guruh", back_populates="murabbiy")


class Guruh(Base):
    """Guruh — sport guruhi yoki jamoasi."""
    __tablename__ = "guruhlar"

    id = Column(Integer, primary_key=True)
    nom = Column(String(120), nullable=False, unique=True)
    sport_turi = Column(String(80), default="")          # futbol, gimnastika...
    jadval = Column(String(200), default="")             # masalan "Du, Cho, Ju 16:00"
    murabbiy_id = Column(Integer, ForeignKey("murabbiylar.id"), nullable=True)
    yaratilgan = Column(DateTime, default=datetime.datetime.now)

    murabbiy = relationship("Murabbiy", back_populates="guruhlar")
    sportchilar = relationship("Sportchi", back_populates="guruh")


class Sportchi(Base):
    """Sportchi — sport maktabiga qatnaydigan bola."""
    __tablename__ = "sportchilar"

    id = Column(Integer, primary_key=True)
    ism = Column(String(120), nullable=False, unique=True)
    tugilgan_sana = Column(String(20), default="")       # ixtiyoriy: "2015-03-12"
    guruh_id = Column(Integer, ForeignKey("guruhlar.id"), nullable=True)
    ota_ona_ismi = Column(String(120), default="")
    ota_ona_telefoni = Column(String(40), default="")
    telegram_chat_id = Column(String(40), default="")    # ota-ona Telegram chat ID
    faol = Column(Boolean, default=True)
    yaratilgan = Column(DateTime, default=datetime.datetime.now)

    guruh = relationship("Guruh", back_populates="sportchilar")
    davomatlar = relationship("Davomat", back_populates="sportchi",
                              cascade="all, delete-orphan")


class Davomat(Base):
    """Davomat yozuvi — sportchining kelgan yoki ketgan vaqti."""
    __tablename__ = "davomat"

    id = Column(Integer, primary_key=True)
    sportchi_id = Column(Integer, ForeignKey("sportchilar.id"), nullable=False)
    vaqt = Column(DateTime, default=datetime.datetime.now)
    holat = Column(String(10), nullable=False)           # "KIRDI" yoki "CHIQDI"

    sportchi = relationship("Sportchi", back_populates="davomatlar")


# SQLite ko'p oqimli (FastAPI) ishlashi uchun check_same_thread=False kerak.
_connect_args = (
    {"check_same_thread": False}
    if config.DATABASE_URL.startswith("sqlite")
    else {}
)
_engine = create_engine(config.DATABASE_URL, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)


def init_db():
    """Jadvallarni yaratadi (agar mavjud bo'lmasa)."""
    Base.metadata.create_all(_engine)


def get_session():
    """Yangi ma'lumotlar bazasi sessiyasini qaytaradi."""
    return SessionLocal()


# Modul import qilinganda jadvallar mavjudligini ta'minlaymiz (idempotent)
init_db()
