"""
Pre-migration validation. Builds the exact rows that would be inserted
(no DB changes) and asserts they are sane. Run before committing a migration.

    python test_migration_data.py
"""
import sys
import datetime
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")
from migrate_excel_to_db import build_rows

rows, issues = build_rows()

passed, failed = [], []

def check(name, ok, detail=""):
    (passed if ok else failed).append((name, detail))

# 1. Every row has a salesperson
no_sp = [r for r in rows if not r.get("salesperson")]
check("every row has a salesperson", not no_sp, f"{len(no_sp)} missing")

# 2. Per-person counts match the expected dry-run figures
EXPECTED = {"Cüneyt Kaya": 83, "Furkan Sönmez": 50,
            "Nursena Ekinci": 107, "Gülay Kaya": 27}
counts = {}
for r in rows:
    counts[r["salesperson"]] = counts.get(r["salesperson"], 0) + 1
check("total rows == 267", len(rows) == 267, f"got {len(rows)}")
for person, exp in EXPECTED.items():
    check(f"count[{person}] == {exp}", counts.get(person) == exp,
          f"got {counts.get(person)}")

# 3. Currency conversion sanity
bad_try, bad_usd, bad_eur = [], [], []
for r in rows:
    sv, cur, sve = r.get("sale_value"), r.get("currency"), r.get("sale_value_eur")
    if sv is None or sve is None or sv <= 0:
        continue
    ratio = sve / sv
    if cur == "TRY":
        # 1 TRY is a tiny fraction of 1 EUR — must convert DOWN (catches the bug)
        if not (0.01 < ratio < 0.05):
            bad_try.append((r["client_firm"], sv, sve, round(ratio, 5)))
    elif cur == "USD":
        if not (0.78 < ratio < 0.95):
            bad_usd.append((r["client_firm"], sv, sve, round(ratio, 4)))
    elif cur == "EUR":
        if abs(sve - sv) > 0.5:
            bad_eur.append((r["client_firm"], sv, sve))
check("TRY rows convert down (~1/53)", not bad_try, str(bad_try))
check("USD rows convert ~0.85x", not bad_usd, str(bad_usd))
check("EUR rows unchanged", not bad_eur, str(bad_eur))

# 4. No absurdly inflated EUR values (largest legit deal ~4.4M)
inflated = [(r["client_firm"], r["sale_value_eur"]) for r in rows
            if r.get("sale_value_eur") and r["sale_value_eur"] > 6_000_000]
check("no EUR value > 6,000,000", not inflated, str(inflated))

# 5. Date sanity — nothing before 2000 or after 2030
bad_dates = []
for r in rows:
    for col in ("request_date", "quote_date"):
        d = r.get(col)
        if isinstance(d, datetime.date) and not (2000 <= d.year <= 2030):
            bad_dates.append((r["client_firm"], col, d))
check("dates within 2000-2030", not bad_dates, str(bad_dates[:5]))

# 6. Spot-checks on known deals
def find(name):
    return [r for r in rows if r.get("client_firm") and name in r["client_firm"]]

sold = find("SOLD İSTANBUL")
check("SOLD İSTANBUL ~421 EUR (TRY 22500)",
      bool(sold) and sold[0]["sale_value_eur"] and 380 < sold[0]["sale_value_eur"] < 470,
      str([(r["sale_value"], r["currency"], r["sale_value_eur"]) for r in sold]))

enduro = find("ENDURO")
check("ENDURO ~4.3M EUR (USD ~5.1M)",
      bool(enduro) and any(r["sale_value_eur"] and 4_000_000 < r["sale_value_eur"] < 4_600_000 for r in enduro),
      str([(r["sale_value"], r["currency"], r["sale_value_eur"]) for r in enduro]))

# ---- report ----
print("\n" + "=" * 60)
print(f"  VALIDATION: {len(passed)} passed, {len(failed)} failed")
print("=" * 60)
for name, _ in passed:
    print(f"  [PASS] {name}")
for name, detail in failed:
    print(f"  [FAIL] {name}  -> {detail}")

sys.exit(1 if failed else 0)
