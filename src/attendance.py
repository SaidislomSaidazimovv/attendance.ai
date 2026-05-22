"""Davomatni qayd qilish — ma'lumotlar bazasiga (SQLAlchemy orqali).

Sportchi tanilganda log_event() chaqiriladi: holatiga qarab KIRDI yoki
CHIQDI yoziladi. Cooldown ichidagi takror hodisalar e'tiborsiz qoldiriladi.
"""
import datetime

import config
import database
from database import Sportchi, Davomat


def _today_range():
    """Bugungi kun uchun (boshlanish, tugash) vaqt oralig'ini qaytaradi."""
    start = datetime.datetime.combine(datetime.date.today(), datetime.time.min)
    return start, start + datetime.timedelta(days=1)


def _get_or_create_sportchi(session, name):
    """Ismi bo'yicha sportchini topadi; bo'lmasa — yangi yaratadi."""
    sportchi = session.query(Sportchi).filter_by(ism=name).first()
    if sportchi is None:
        sportchi = Sportchi(ism=name)
        session.add(sportchi)
        session.commit()
    return sportchi


def already_logged(name):
    """Bu sportchi bugun allaqachon KIRDI deb qayd etilganmi?"""
    s = database.get_session()
    try:
        sportchi = s.query(Sportchi).filter_by(ism=name).first()
        if sportchi is None:
            return False
        start, end = _today_range()
        return s.query(Davomat).filter(
            Davomat.sportchi_id == sportchi.id,
            Davomat.holat == "KIRDI",
            Davomat.vaqt >= start, Davomat.vaqt < end,
        ).first() is not None
    finally:
        s.close()


def log_arrival(name):
    """Sportchining kelganini qayd qiladi.

    Yangi qayd bo'lsa True, bugun allaqachon qayd etilgan bo'lsa False.
    """
    s = database.get_session()
    try:
        sportchi = _get_or_create_sportchi(s, name)
        start, end = _today_range()
        exists = s.query(Davomat).filter(
            Davomat.sportchi_id == sportchi.id,
            Davomat.holat == "KIRDI",
            Davomat.vaqt >= start, Davomat.vaqt < end,
        ).first()
        if exists:
            return False
        s.add(Davomat(sportchi_id=sportchi.id, holat="KIRDI"))
        s.commit()
        return True
    finally:
        s.close()


def today_arrivals():
    """Bugun kelganlar ro'yxati: [(ism, vaqt), ...] — eng yangisi birinchi."""
    s = database.get_session()
    try:
        start, end = _today_range()
        rows = (s.query(Davomat, Sportchi)
                .join(Sportchi, Davomat.sportchi_id == Sportchi.id)
                .filter(Davomat.holat == "KIRDI",
                        Davomat.vaqt >= start, Davomat.vaqt < end)
                .order_by(Davomat.vaqt.desc())
                .all())
        return [(sportchi.ism, dav.vaqt) for dav, sportchi in rows]
    finally:
        s.close()


def log_event(name):
    """Sportchi tanilganda chaqiriladi — holatiga qarab KIRDI yoki CHIQDI yozadi.

    Sportchi tashqarida bo'lsa (oxirgi hodisa CHIQDI yoki umuman yo'q) -> KIRDI.
    Ichkarida bo'lsa (oxirgi hodisa KIRDI) -> CHIQDI.
    Cooldown ichida takror ko'rinsa — e'tiborsiz qoldiriladi.

    Qaytaradi: (yozildi: bool, holat: str|None).
       (True, "KIRDI") / (True, "CHIQDI") / (False, None)
    """
    s = database.get_session()
    try:
        sportchi = _get_or_create_sportchi(s, name)
        start, end = _today_range()
        last = (s.query(Davomat)
                .filter(Davomat.sportchi_id == sportchi.id,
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
        s.add(Davomat(sportchi_id=sportchi.id, holat=keyingi))
        s.commit()
        return True, keyingi
    finally:
        s.close()


def today_events():
    """Bugungi barcha hodisalar: [(ism, vaqt, holat), ...] — eng yangisi birinchi."""
    s = database.get_session()
    try:
        start, end = _today_range()
        rows = (s.query(Davomat, Sportchi)
                .join(Sportchi, Davomat.sportchi_id == Sportchi.id)
                .filter(Davomat.vaqt >= start, Davomat.vaqt < end)
                .order_by(Davomat.vaqt.desc())
                .all())
        return [(sportchi.ism, dav.vaqt, dav.holat) for dav, sportchi in rows]
    finally:
        s.close()


def today_present_count():
    """Bugun kelgan (kamida bitta KIRDI) alohida sportchilar soni."""
    s = database.get_session()
    try:
        start, end = _today_range()
        return (s.query(Davomat.sportchi_id)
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
            sportchi = s.query(Sportchi).filter_by(ism=name).first()
            if sportchi is None:
                return 0
            q = q.filter(Davomat.sportchi_id == sportchi.id)
        return q.count()
    finally:
        s.close()


def get_chat_id(name):
    """Sportchining ota-onasi Telegram chat_id sini qaytaradi (yo'q bo'lsa "")."""
    s = database.get_session()
    try:
        sportchi = s.query(Sportchi).filter_by(ism=name).first()
        return (sportchi.telegram_chat_id or "") if sportchi else ""
    finally:
        s.close()


def delete_sportchi(name):
    """Sportchini va uning barcha davomat yozuvlarini o'chiradi (cascade).

    Topilsa True, topilmasa False qaytaradi.
    """
    s = database.get_session()
    try:
        sportchi = s.query(Sportchi).filter_by(ism=name).first()
        if sportchi is None:
            return False
        s.delete(sportchi)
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


# Eski testlar bilan moslik uchun nom
delete_child = delete_sportchi
