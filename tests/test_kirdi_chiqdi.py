"""Kirdi/chiqdi toggle va cooldown testi.

1. Birinchi ko'rinish      -> KIRDI
2. Darhol takror           -> bloklanadi (cooldown)
3. Cooldown o'tgach        -> CHIQDI (toggle)
4. Yana                    -> KIRDI (toggle)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
import attendance

TEST = "TEST_KIRDICHIQDI"


def main():
    print("=== Kirdi/chiqdi toggle testi ===\n")
    attendance.delete_child(TEST)
    saved_cooldown = config.EVENT_COOLDOWN_SECONDS
    results = []

    # 1) Birinchi ko'rinish -> KIRDI
    config.EVENT_COOLDOWN_SECONDS = 20
    logged, holat = attendance.log_event(TEST)
    print(f"[1] birinchi       -> ({logged}, {holat})   kutilgan: (True, KIRDI)")
    results.append(logged is True and holat == "KIRDI")

    # 2) Darhol takror -> cooldown bloklaydi
    logged2, holat2 = attendance.log_event(TEST)
    print(f"[2] darhol takror  -> ({logged2}, {holat2})  kutilgan: (False, None)")
    results.append(logged2 is False and holat2 is None)

    # 3) Cooldown 0 -> toggle CHIQDI
    config.EVENT_COOLDOWN_SECONDS = 0
    logged3, holat3 = attendance.log_event(TEST)
    print(f"[3] cooldown o'tdi -> ({logged3}, {holat3})  kutilgan: (True, CHIQDI)")
    results.append(logged3 is True and holat3 == "CHIQDI")

    # 4) Yana -> toggle KIRDI
    logged4, holat4 = attendance.log_event(TEST)
    print(f"[4] yana           -> ({logged4}, {holat4})   kutilgan: (True, KIRDI)")
    results.append(logged4 is True and holat4 == "KIRDI")

    # 5) today_events — 3 ta hodisa bo'lishi kerak (KIRDI, CHIQDI, KIRDI)
    events = [e for e in attendance.today_events() if e[0] == TEST]
    print(f"[5] today_events   -> {len(events)} ta hodisa  kutilgan: 3")
    results.append(len(events) == 3)

    # Tozalash
    config.EVENT_COOLDOWN_SECONDS = saved_cooldown
    attendance.delete_child(TEST)

    passed = sum(results)
    print(f"\nNATIJA: {passed}/{len(results)} test o'tdi.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
