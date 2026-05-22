"""Davomatni qayd qilish — ma'lumotlar bazasiga (SQLAlchemy orqali).

Bola tanilganda log_arrival() chaqiriladi: agar bola bugun birinchi marta
kelgan bo'lsa — Davomat yozuvi yaratiladi va True qaytadi. Takror bo'lsa False
(takror Telegram xabarining oldini oladi).
"""
import datetime

import config
import database
from database import Bola, Davomat


def _today_range():
    """Bugungi kun uchun (boshlanish, tugash) vaqt oralig'ini qaytaradi."""
    start = datetime.datetime.combine(datetime.date.today(), datetime.time.min)
    return start, start + datetime.timedelta(days=1)


def _get_or_create_bola(session, name):
    """Ismi bo'yicha bolani topadi; bo'lmasa — yangi yaratadi."""
    bola = session.query(Bola).filter_by(ism=name).first()
    if bola is None:
        bola = Bola(ism=name)
        session.add(bola)
        session.commit()
    return bola


def already_logged(name):
    """Bu bola bugun allaqachon KIRDI deb qayd etilganmi?"""
    s = database.get_session()
    try:
        bola = s.query(Bola).filter_by(ism=name).first()
        if bola is None:
            return False
        start, end = _today_range()
        return s.query(Davomat).filter(
            Davomat.bola_id == bola.id,
            Davomat.holat == "KIRDI",
            Davomat.vaqt >= start, Davomat.vaqt < end,
        ).first() is not None
    finally:
        s.close()


def log_arrival(name):
    """Bolaning kelganini qayd qiladi.

    Yangi qayd bo'lsa True, bugun allaqachon qayd etilgan bo'lsa False.
    """
    s = database.get_session()
    try:
        bola = _get_or_create_bola(s, name)
        start, end = _today_range()
        exists = s.query(Davomat).filter(
            Davomat.bola_id == bola.id,
            Davomat.holat == "KIRDI",
            Davomat.vaqt >= start, Davomat.vaqt < end,
        ).first()
        if exists:
            return False
        s.add(Davomat(bola_id=bola.id, holat="KIRDI"))
        s.commit()
        return True
    finally:
        s.close()


def today_arrivals():
    """Bugun kelganlar ro'yxati: [(ism, vaqt), ...] — eng yangisi birinchi."""
    s = database.get_session()
    try:
        start, end = _today_range()
        rows = (s.query(Davomat, Bola)
                .join(Bola, Davomat.bola_id == Bola.id)
                .filter(Davomat.holat == "KIRDI",
                        Davomat.vaqt >= start, Davomat.vaqt < end)
                .order_by(Davomat.vaqt.desc())
                .all())
        return [(bola.ism, dav.vaqt) for dav, bola in rows]
    finally:
        s.close()


def log_event(name):
    """Bola tanilganda chaqiriladi — holatiga qarab KIRDI yoki CHIQDI yozadi.

    Bola hozir tashqarida bo'lsa (oxirgi hodisa CHIQDI yoki umuman yo'q) -> KIRDI.
    Ichkarida bo'lsa (oxirgi hodisa KIRDI) -> CHIQDI.
    Cooldown ichida takror ko'rinса — e'tiborsiz qoldiriladi.

    Qaytaradi: (yozildi: bool, holat: str|None).
       (True, "KIRDI") / (True, "CHIQDI") / (False, None)
    """
    s = database.get_session()
    try:
        bola = _get_or_create_bola(s, name)
        start, end = _today_range()
        last = (s.query(Davomat)
                .filter(Davomat.bola_id == bola.id,
                        Davomat.vaqt >= start, Davomat.vaqt < end)
                .order_by(Davomat.vaqt.desc())
                .first())
        now = datetime.datetime.now()
        if last is not None:
            if (now - last.vaqt).total_seconds() < config.EVENT_COOLDOWN_SECONDS:
                return False, None          # juda tez takror — e'tiborsiz
            keyingi = "CHIQDI" if last.holat == "KIRDI" else "KIRDI"
        else:
            keyingi = "KIRDI"
        s.add(Davomat(bola_id=bola.id, holat=keyingi))
        s.commit()
        return True, keyingi
    finally:
        s.close()


def today_events():
    """Bugungi barcha hodisalar: [(ism, vaqt, holat), ...] — eng yangisi birinchi."""
    s = database.get_session()
    try:
        start, end = _today_range()
        rows = (s.query(Davomat, Bola)
                .join(Bola, Davomat.bola_id == Bola.id)
                .filter(Davomat.vaqt >= start, Davomat.vaqt < end)
                .order_by(Davomat.vaqt.desc())
                .all())
        return [(bola.ism, dav.vaqt, dav.holat) for dav, bola in rows]
    finally:
        s.close()


def today_present_count():
    """Bugun kelgan (kamida bitta KIRDI) alohida bolalar soni."""
    s = database.get_session()
    try:
        start, end = _today_range()
        return (s.query(Davomat.bola_id)
                .filter(Davomat.holat == "KIRDI",
                        Davomat.vaqt >= start, Davomat.vaqt < end)
                .distinct()
                .count())
    finally:
        s.close()


def today_count(name=None):
    """Bugungi KIRDI yozuvlari soni (ism bo'yicha yoki umumiy)."""
    s = database.get_session()
    try:
        start, end = _today_range()
        q = s.query(Davomat).filter(
            Davomat.holat == "KIRDI",
            Davomat.vaqt >= start, Davomat.vaqt < end,
        )
        if name is not None:
            bola = s.query(Bola).filter_by(ism=name).first()
            if bola is None:
                return 0
            q = q.filter(Davomat.bola_id == bola.id)
        return q.count()
    finally:
        s.close()


def get_chat_id(name):
    """Bolaning ota-onasi Telegram chat_id sini qaytaradi (yo'q bo'lsa "")."""
    s = database.get_session()
    try:
        bola = s.query(Bola).filter_by(ism=name).first()
        return (bola.telegram_chat_id or "") if bola else ""
    finally:
        s.close()


def delete_child(name):
    """Bolani va uning barcha davomat yozuvlarini o'chiradi (cascade).

    Topilsa True, topilmasa False qaytaradi.
    """
    s = database.get_session()
    try:
        bola = s.query(Bola).filter_by(ism=name).first()
        if bola is None:
            return False
        s.delete(bola)
        s.commit()
        return True
    finally:
        s.close()


def reset():
    """Bugungi barcha davomat yozuvlarini o'chiradi (asosan test uchun)."""
    s = database.get_session()
    try:
        start, end = _today_range()
        s.query(Davomat).filter(
            Davomat.vaqt >= start, Davomat.vaqt < end,
        ).delete(synchronize_session=False)
        s.commit()
    finally:
        s.close()
