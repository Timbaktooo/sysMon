SLABS = [  # (upper limit, energy, PPCA for Nov 2026)
    (100, 2.65, 0.53), (300, 5.85, 1.17),
    (500, 7.10, 1.38), (float("inf"), 8.35, 1.52)]
WHEELING, DUTY, SALE_TAX, DAY_REBATE = 2.28, 0.16, 0.3594, 0.55

def bill(units, day_units=0):
    fixed = 90 if units <= 100 else 135 if units <= 500 else 160
    charges, lower = 0, 0
    for upper, energy, ppca in SLABS:
        charges += max(0, min(units, upper) - lower) * (energy + ppca)
        lower = upper
    taxable = fixed + charges + units * WHEELING - day_units * DAY_REBATE
    return taxable * (1 + DUTY) + units * SALE_TAX

if __name__ == "__main__":
    print(f"Your bill: {bill(181, day_units=42):.2f}")
    print(f"6 extra units: {bill(187) - bill(181):.2f}")
