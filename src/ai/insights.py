"""AI Insights — LLM yordamida davomat ma'lumotini tabiiy tilga aylantiradi.

Kod avval barcha raqamlarni o'zi hisoblaydi (risk.py, trends.py) — LLM
faqat tayyor raqamlarni murabbiy uchun tushunarli xulosa va tavsiyaga
aylantiradi. LLM raqam ixtiro qilmaydi.

LLM (Gemini) ishlamasa yoki API kalit bo'lmasa — templates.py zaxira
xulosa beradi. Tizim AI'siz ham to'liq ishlaydi (Responsible AI talabi).
"""
import json

import requests

import config
from ai import risk, trends, templates

_TIMEOUT = 20


def _llm_chaqir(data):
    """Gemini'ga structured ma'lumot yuboradi, qisqa matn qaytaradi.

    Muvaffaqiyatsiz bo'lsa None qaytaradi (chaqiruvchi zaxiraga o'tadi).
    """
    prompt = (
        "Sen O'zbekistondagi bolalar sport maktabi uchun davomat "
        "tahlilchisisan. Quyidagi JSON ma'lumotiga asoslanib, murabbiy "
        "uchun qisqa xulosa yoz. Faqat berilgan raqamlarga tayan — raqam "
        "o'ylab topma. 3 jumladan oshmasin. Har bir tavsiya aniq harakat "
        "bo'lsin (kimga qo'ng'iroq qilish, qaysi guruhni tekshirish). "
        "O'zbek (lotin) tilida yoz.\n\n"
        f"Ma'lumot:\n{json.dumps(data, ensure_ascii=False)}"
    )
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{config.GEMINI_MODEL}:generateContent")
    try:
        resp = requests.post(
            url, params={"key": config.GEMINI_API_KEY},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=_TIMEOUT,
        )
        if resp.status_code != 200:
            print(f"[insights] LLM xato {resp.status_code}: {resp.text[:200]}")
            return None
        j = resp.json()
        matn = j["candidates"][0]["content"]["parts"][0]["text"].strip()
        return matn or None
    except Exception as e:
        print(f"[insights] LLM xatosi: {e}")
        return None


def insight_yarat():
    """Joriy davomat holati uchun bitta AI insight qaytaradi.

    Qaytaradi: dict — matn, manba ("ai" yoki "shablon"), kritik_soni,
    xavfli_soni.
    """
    xavf = risk.barcha_xavf()
    trend = trends.guruh_trendlari()
    kritik = [r for r in xavf if r["daraja"] == "kritik"]
    xavfli = [r for r in xavf if r["daraja"] == "xavfli"]

    zaxira = templates.template_insight(xavf, trend)
    asos = {"kritik_soni": len(kritik), "xavfli_soni": len(xavfli)}

    # LLM kaliti yo'q — to'g'ridan-to'g'ri zaxira (shablon)
    if not config.GEMINI_API_KEY:
        return {"matn": zaxira, "manba": "shablon", **asos}

    data = {
        "kritik_xavfli_sportchilar": [
            {"ism": r["ism"], "guruh": r["guruh"], "xavf_skori": r["skor"],
             "sabablar": r["sabablar"]}
            for r in kritik[:6]
        ],
        "xavfli_sportchilar_soni": len(xavfli),
        "guruh_trendlari": [
            {"nom": t["nom"], "ozgarish_foiz": t["ozgarish_foiz"]}
            for t in trend
        ],
    }
    matn = _llm_chaqir(data)
    if matn:
        return {"matn": matn, "manba": "ai", **asos}
    # LLM ishlamadi — zaxira
    return {"matn": zaxira, "manba": "shablon", **asos}
