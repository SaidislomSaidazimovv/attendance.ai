"""AI tahlil paketi testi — risk, trends, insights.

Demo ma'lumotlarini to'ldiradi, so'ng xavf skori, guruh trendi va
AI insight to'g'ri ishlashini tekshiradi.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import seed_demo
from ai import risk, trends, insights


def main():
    print("=== AI tahlil paketi testi ===\n")
    seed_demo.main()
    print()
    results = []

    # 1) Risk skori — uchala daraja ham chiqishi kerak
    xavf = risk.barcha_xavf()
    kritik = [r for r in xavf if r["daraja"] == "kritik"]
    xavfli = [r for r in xavf if r["daraja"] == "xavfli"]
    barqaror = [r for r in xavf if r["daraja"] == "barqaror"]
    print(f"[1] Xavf: {len(kritik)} kritik, {len(xavfli)} xavfli, "
          f"{len(barqaror)} barqaror")
    for r in xavf[:4]:
        print(f"    {r['ism']}: {r['skor']} ({r['daraja']}) — "
              f"{', '.join(r['sabablar']) or 'sabab yo''q'}")
    ok1 = len(kritik) >= 1 and len(xavfli) >= 1 and len(barqaror) >= 1
    print(f"    -> {'OK' if ok1 else 'XATO'}")
    results.append(ok1)

    # 2) Har bir xavfli sportchi sababga ega (glass-box)
    ok2 = all(r["sabablar"] for r in xavf if r["daraja"] != "barqaror")
    print(f"[2] Har xavfli sportchi tushuntirilgan -> {'OK' if ok2 else 'XATO'}")
    results.append(ok2)

    # 3) Guruh trendlari
    tr = trends.guruh_trendlari()
    ok3 = len(tr) >= 1 and all("ozgarish_foiz" in t for t in tr)
    print(f"[3] Guruh trendlari: {len(tr)} ta guruh -> "
          f"{'OK' if ok3 else 'XATO'}")
    results.append(ok3)

    # 4) AI Insights (kalitsiz — shablon zaxira rejimi)
    ins = insights.insight_yarat()
    ok4 = bool(ins.get("matn")) and ins.get("manba") in ("ai", "shablon")
    print(f"[4] Insight ({ins.get('manba')}) -> {'OK' if ok4 else 'XATO'}")
    print(f"    \"{ins.get('matn')}\"")
    results.append(ok4)

    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
