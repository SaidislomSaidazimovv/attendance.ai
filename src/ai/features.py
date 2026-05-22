"""Sportchi davomat xususiyatlari — bazadan deterministik hisoblanadi.

Bu modul faqat raqamlarni hisoblaydi (hech qanday AI emas). Xavf bahosi
risk.py da, tabiiy tilga aylantirish insights.py da bajariladi.
"""
import datetime

import database
from database import Sportchi, Davomat


def _kirdi_kunlar(session, sportchi_id, dan, gacha):
    """Berilgan oraliqda sportchi KIRDI qilgan alohida KUNLAR to'plami."""
    rows = (session.query(Davomat.vaqt)
            .filter(Davomat.sportchi_id == sportchi_id,
                    Davomat.holat == "KIRDI",
                    Davomat.vaqt >= dan, Davomat.vaqt < gacha)
            .all())
    return {r[0].date() for r in rows}


def barcha_xususiyatlar():
    """Barcha faol sportchilar uchun xususiyat dict'lari ro'yxatini qaytaradi.

    Har dict: id, ism, guruh, oxirgi_kelgan_kun, son_14kun,
    son_oldingi_14kun, jami_kirdi, royxat_yoshi_kun.
    """
    s = database.get_session()
    try:
        now = datetime.datetime.now()
        bugun = now.date()
        d14 = now - datetime.timedelta(days=14)
        d28 = now - datetime.timedelta(days=28)
        natija = []
        for sp in s.query(Sportchi).filter_by(faol=True).all():
            oxirgi = (s.query(Davomat.vaqt)
                      .filter(Davomat.sportchi_id == sp.id,
                              Davomat.holat == "KIRDI")
                      .order_by(Davomat.vaqt.desc())
                      .first())
            oxirgi_kun = (bugun - oxirgi[0].date()).days if oxirgi else None
            son_yangi = len(_kirdi_kunlar(s, sp.id, d14, now))
            son_oldingi = len(_kirdi_kunlar(s, sp.id, d28, d14))
            jami = (s.query(Davomat)
                    .filter(Davomat.sportchi_id == sp.id,
                            Davomat.holat == "KIRDI")
                    .count())
            royxat_yosh = ((bugun - sp.yaratilgan.date()).days
                           if sp.yaratilgan else 0)
            natija.append({
                "id": sp.id,
                "ism": sp.ism,
                "guruh": sp.guruh.nom if sp.guruh else "",
                "oxirgi_kelgan_kun": oxirgi_kun,
                "son_14kun": son_yangi,
                "son_oldingi_14kun": son_oldingi,
                "jami_kirdi": jami,
                "royxat_yoshi_kun": royxat_yosh,
            })
        return natija
    finally:
        s.close()
