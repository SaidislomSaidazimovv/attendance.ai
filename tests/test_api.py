"""FastAPI backend testi — endpointlar to'g'ri javob beradimi.

FastAPI TestClient ishlatiladi: haqiqiy server ishga tushirilmaydi,
app to'g'ridan-to'g'ri (in-process) sinaladi.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import attendance
from fastapi.testclient import TestClient
import api

client = TestClient(api.app)
TEST = "TEST_API_BOLA"


def main():
    print("=== FastAPI backend testi ===\n")
    attendance.delete_child(TEST)   # toza boshlash
    results = []

    # 1) GET /
    r = client.get("/")
    print(f"[1] GET /              -> {r.status_code}  {r.json()}")
    results.append(r.status_code == 200 and "holat" in r.json())

    # 2) POST /api/davomat — yangi qayd
    r = client.post("/api/davomat", json={"ism": TEST, "holat": "KIRDI"})
    print(f"[2] POST /api/davomat  -> {r.status_code}  {r.json()}")
    results.append(r.status_code == 200 and r.json().get("qayd_etildi") is True)

    # 3) POST takror — qayd_etildi False bo'lishi kerak
    r = client.post("/api/davomat", json={"ism": TEST})
    print(f"[3] POST takror        -> {r.json()}")
    results.append(r.json().get("qayd_etildi") is False)

    # 4) GET /api/sportchilar
    r = client.get("/api/sportchilar")
    sportchilar = r.json()
    found = any(x["ism"] == TEST for x in sportchilar)
    print(f"[4] GET /api/sportchilar -> {len(sportchilar)} ta, TEST bor: {found}")
    results.append(r.status_code == 200 and found)

    # 5) GET /api/dashboard
    r = client.get("/api/dashboard")
    d = r.json()
    print(f"[5] GET /api/dashboard -> keldi={d.get('keldi')}, "
          f"jami={d.get('jami_sportchilar')}, "
          f"jonli_oqim={len(d.get('jonli_oqim', []))}")
    results.append(r.status_code == 200 and d.get("keldi", 0) >= 1)

    # 7) GET /api/guruhlar
    r = client.get("/api/guruhlar")
    print(f"[7] GET /api/guruhlar  -> {r.status_code}  {len(r.json())} ta guruh")
    results.append(r.status_code == 200 and isinstance(r.json(), list))

    # 6) GET /api/skaner/holat — skaner o'chiq holatda javob beradimi
    r = client.get("/api/skaner/holat")
    sk = r.json()
    print(f"[6] GET /api/skaner/holat -> {r.status_code}  {sk}")
    results.append(r.status_code == 200 and "holat" in sk
                   and sk.get("ishlayapti") is False)

    attendance.delete_child(TEST)   # tozalash
    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
