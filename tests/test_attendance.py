"""Davomat moduli testi — ma'lumotlar bazasiga ulangan.

log_arrival, takrorning oldini olish, already_logged, today_count,
today_arrivals va delete_child tekshiriladi.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import attendance

TEST = "TEST_ATT_BOLA"


def main():
    print("=== Davomat (DB) testi ===\n")
    attendance.delete_child(TEST)   # toza boshlash
    results = []

    r1 = attendance.log_arrival(TEST)
    print(f"[1] birinchi log_arrival -> {r1}  (kutilgan: True)")
    results.append(r1 is True)

    r2 = attendance.log_arrival(TEST)
    print(f"[2] takror log_arrival   -> {r2}  (kutilgan: False)")
    results.append(r2 is False)

    r3 = attendance.already_logged(TEST)
    print(f"[3] already_logged       -> {r3}  (kutilgan: True)")
    results.append(r3 is True)

    c = attendance.today_count(TEST)
    print(f"[4] today_count          -> {c}  (kutilgan: 1)")
    results.append(c == 1)

    arr = attendance.today_arrivals()
    found = any(ism == TEST for ism, vaqt in arr)
    print(f"[5] today_arrivals da bor -> {found}  (kutilgan: True)")
    results.append(found)

    attendance.delete_child(TEST)
    gone = attendance.today_count(TEST) == 0
    print(f"[6] delete_child         -> {gone}  (kutilgan: True)")
    results.append(gone)

    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
