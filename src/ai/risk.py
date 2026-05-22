"""At-risk — sportchining ketib qolish (churn) xavfini baholaydi.

Qoidaga asoslangan, tushuntiriladigan ("glass-box") skoring ishlatiladi —
mashinaviy o'rganish (ML) emas. Sabab: 2 kunlik hakatonда churn uchun
belgilangan (labeled) tarixiy ma'lumot yo'q; qoidaga asoslangan skor esa
har bir ballni qaysi sababdan kelganini ko'rsatadi (halol va ishonchli).
"""
from ai import features

# Skor chegaralari
_KRITIK = 70
_XAVFLI = 40


def _bitta_xavf(x):
    """Bitta sportchi xususiyatidan (skor, daraja, sabablar) hisoblaydi."""
    skor = 0
    sabablar = []

    oxirgi = x["oxirgi_kelgan_kun"]
    if oxirgi is None:
        if x["royxat_yoshi_kun"] >= 14:
            skor += 50
            sabablar.append("2 haftadan beri birorta mashg'ulotga kelmagan")
        elif x["royxat_yoshi_kun"] >= 7:
            skor += 35
            sabablar.append("hali birorta mashg'ulotga kelmagan")
    elif oxirgi >= 21:
        skor += 50
        sabablar.append(f"{oxirgi} kundan beri kelmadi")
    elif oxirgi >= 14:
        skor += 40
        sabablar.append(f"{oxirgi} kundan beri kelmadi")
    elif oxirgi >= 7:
        skor += 22
        sabablar.append(f"{oxirgi} kundan beri kelmadi")

    yangi, oldingi = x["son_14kun"], x["son_oldingi_14kun"]
    if oldingi >= 2:
        ozgarish = (yangi - oldingi) / oldingi * 100
        if ozgarish <= -50:
            skor += 30
            sabablar.append(
                f"davomat keskin tushdi (oldin {oldingi}, hozir {yangi})")
        elif ozgarish <= -25:
            skor += 15
            sabablar.append("davomat sezilarli pasaymoqda")

    if (x["royxat_yoshi_kun"] <= 30 and x["jami_kirdi"] <= 2
            and oxirgi not in (0, 1)):
        skor += 18
        sabablar.append("yangi sportchi, davomat past")

    skor = min(skor, 100)
    if skor >= _KRITIK:
        daraja = "kritik"
    elif skor >= _XAVFLI:
        daraja = "xavfli"
    else:
        daraja = "barqaror"
    return skor, daraja, sabablar


def barcha_xavf():
    """Barcha sportchilarni xavf skori bo'yicha (kamayuvchi) qaytaradi.

    Har element: id, ism, guruh, skor, daraja, sabablar, oxirgi_kelgan_kun.
    """
    natija = []
    for x in features.barcha_xususiyatlar():
        skor, daraja, sabablar = _bitta_xavf(x)
        natija.append({
            "id": x["id"], "ism": x["ism"], "guruh": x["guruh"],
            "skor": skor, "daraja": daraja, "sabablar": sabablar,
            "oxirgi_kelgan_kun": x["oxirgi_kelgan_kun"],
        })
    natija.sort(key=lambda r: r["skor"], reverse=True)
    return natija
