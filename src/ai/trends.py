"""Guruh davomat trendlari — shu hafta va o'tgan hafta taqqoslanadi."""
import datetime

import database
from database import Sportchi, Guruh, Davomat


def _kelishlar_soni(session, sportchi_ids, dan, gacha):
    """Berilgan oraliqdagi alohida (sportchi, kun) kelishlar soni."""
    if not sportchi_ids:
        return 0
    rows = (session.query(Davomat.sportchi_id, Davomat.vaqt)
            .filter(Davomat.sportchi_id.in_(sportchi_ids),
                    Davomat.holat == "KIRDI",
                    Davomat.vaqt >= dan, Davomat.vaqt < gacha)
            .all())
    return len({(r[0], r[1].date()) for r in rows})


def guruh_trendlari():
    """Har guruh uchun shu hafta va o'tgan hafta davomat taqqoslamasi.

    Har element: nom, sport_turi, sportchilar_soni, bu_hafta, otgan_hafta,
    ozgarish_foiz.
    """
    s = database.get_session()
    try:
        now = datetime.datetime.now()
        hafta1 = now - datetime.timedelta(days=7)
        hafta2 = now - datetime.timedelta(days=14)
        natija = []
        for g in s.query(Guruh).order_by(Guruh.nom).all():
            ids = [sp.id for sp in
                   s.query(Sportchi).filter_by(guruh_id=g.id, faol=True).all()]
            if not ids:
                continue
            bu_hafta = _kelishlar_soni(s, ids, hafta1, now)
            otgan = _kelishlar_soni(s, ids, hafta2, hafta1)
            if otgan > 0:
                ozgarish = round((bu_hafta - otgan) / otgan * 100)
            else:
                ozgarish = 0
            natija.append({
                "nom": g.nom,
                "sport_turi": g.sport_turi,
                "sportchilar_soni": len(ids),
                "bu_hafta": bu_hafta,
                "otgan_hafta": otgan,
                "ozgarish_foiz": ozgarish,
            })
        return natija
    finally:
        s.close()
