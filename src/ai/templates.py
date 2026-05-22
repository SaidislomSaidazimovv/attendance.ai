"""LLM'siz zaxira xulosa — qoidaga asoslangan tabiiy tildagi insight.

LLM (Gemini) ishlamasa yoki API kalit bo'lmasa, insights.py shu modulдан
foydalanadi. Shunday qilib tizim AI'siz ham to'liq ishlaydi (Responsible AI).
"""


def template_insight(xavf_royxati, trendlar):
    """Xavf ro'yxati va guruh trendlaridan qisqa xulosa matni tuzadi."""
    kritik = [r for r in xavf_royxati if r["daraja"] == "kritik"]
    xavfli = [r for r in xavf_royxati if r["daraja"] == "xavfli"]
    qatorlar = []

    if kritik:
        ismlar = ", ".join(r["ism"] for r in kritik[:3])
        qatorlar.append(
            f"Kritik xavf ostida {len(kritik)} ta sportchi: {ismlar}. "
            f"Ota-onalariga bugun qo'ng'iroq qilish tavsiya etiladi.")
    if xavfli:
        qatorlar.append(
            f"Yana {len(xavfli)} ta sportchi xavf ostida — "
            f"davomatini kuzatib boring.")

    tushgan = sorted([t for t in trendlar if t["ozgarish_foiz"] <= -15],
                     key=lambda t: t["ozgarish_foiz"])
    if tushgan:
        t = tushgan[0]
        qatorlar.append(
            f"\"{t['nom']}\" guruhi davomati o'tgan haftaga nisbatan "
            f"{abs(t['ozgarish_foiz'])}% tushdi.")

    if not qatorlar:
        qatorlar.append(
            "Davomat barqaror — hozircha jiddiy xavf aniqlanmadi.")
    return " ".join(qatorlar)
