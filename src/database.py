"""Ma'lumotlar bazasi — SQLAlchemy ORM.

Hozir SQLite ishlatiladi (bitta fayl, sozlashsiz). PostgreSQL'ga o'tish
uchun config.DATABASE_URL ni o'zgartirish kifoya — bu modul o'zgarmaydi.

Modellar:
  Bola    — muassasaga qatnaydigan bola (o'quvchi).
  Davomat — bolaning kelgan/ketgan vaqti (KIRDI / CHIQDI yozuvi).
"""
import datetime

from sqlalchemy import (Boolean, Column, DateTime, ForeignKey, Integer,
                        String, create_engine)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

import config

Base = declarative_base()


class Bola(Base):
    """Bola — muassasaga qatnaydigan o'quvchi."""
    __tablename__ = "bolalar"

    id = Column(Integer, primary_key=True)
    ism = Column(String(120), nullable=False, unique=True)
    guruh = Column(String(80), default="")
    ota_ona_ismi = Column(String(120), default="")
    ota_ona_telefoni = Column(String(40), default="")
    telegram_chat_id = Column(String(40), default="")   # ota-ona Telegram chat ID
    faol = Column(Boolean, default=True)
    yaratilgan = Column(DateTime, default=datetime.datetime.now)

    davomatlar = relationship("Davomat", back_populates="bola",
                              cascade="all, delete-orphan")


class Davomat(Base):
    """Davomat yozuvi — bolaning kelgan yoki ketgan vaqti."""
    __tablename__ = "davomat"

    id = Column(Integer, primary_key=True)
    bola_id = Column(Integer, ForeignKey("bolalar.id"), nullable=False)
    vaqt = Column(DateTime, default=datetime.datetime.now)
    holat = Column(String(10), nullable=False)          # "KIRDI" yoki "CHIQDI"

    bola = relationship("Bola", back_populates="davomatlar")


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
