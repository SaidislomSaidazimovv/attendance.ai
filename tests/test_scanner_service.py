"""Skaner xizmati testi — kamera talab qilmaydigan qism.

Boshlang'ich holat, placeholder kadr va holat dict tuzilishi tekshiriladi.
Kamerali to'liq sinov uchun: dashboardda "Skaner" sahifasini oching.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import scanner


def main():
    print("=== Skaner xizmati testi (kamerasiz) ===\n")
    results = []

    st = scanner.service.status()
    ok1 = st.get("holat") == scanner.ST_OFF and st.get("ishlayapti") is False
    print(f"[1] boshlang'ich holat OFF  -> {'OK' if ok1 else 'XATO'}  ({st})")
    results.append(ok1)

    ok2 = scanner.service.is_running() is False
    print(f"[2] is_running False        -> {'OK' if ok2 else 'XATO'}")
    results.append(ok2)

    jpeg = scanner.placeholder_jpeg("test")
    ok3 = jpeg is not None and jpeg[:2] == b"\xff\xd8"
    print(f"[3] placeholder JPEG kadr   -> {'OK' if ok3 else 'XATO'}")
    results.append(ok3)

    ok4 = (scanner.service.latest_jpeg() is None
           and scanner.service.latest_raw() is None)
    print(f"[4] kadrlar bo'sh (o'chiq)  -> {'OK' if ok4 else 'XATO'}")
    results.append(ok4)

    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
