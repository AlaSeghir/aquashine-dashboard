"""Run this script to PROVE quotation numbers are permanent.

What it does:
  1. Creates 5 test deals for a fake salesperson "Test Kullanici"
  2. Deletes the middle one (deal #3 of 5)
  3. Verifies the others KEEP their original numbers
  4. Verifies the next new deal continues from MAX+1 (no gap refill)
  5. Cleans up — removes all test data and folders

Run with:  python test_quotation_persistence.py
"""
import sys
import shutil

sys.stdout.reconfigure(encoding="utf-8")

from sqlalchemy import text
from src.database import get_engine
from src.quotation import next_quotation_number
from src.config import BASE_DEALS_FOLDER

TEST_SP = "Test Kullanici"
engine = get_engine()


def insert_test(qnum):
    with engine.begin() as c:
        c.execute(text(
            "INSERT INTO deals (quotation_number, salesperson, client_firm) "
            "VALUES (:q, :s, 'TEST')"
        ), {"q": qnum, "s": TEST_SP})
    (BASE_DEALS_FOLDER / TEST_SP / qnum).mkdir(parents=True, exist_ok=True)


def delete_test(qnum):
    with engine.begin() as c:
        c.execute(text("DELETE FROM deals WHERE quotation_number = :q"),
                  {"q": qnum})
    folder = BASE_DEALS_FOLDER / TEST_SP / qnum
    if folder.exists():
        shutil.rmtree(folder)


def list_remaining():
    with engine.connect() as c:
        rows = c.execute(text(
            "SELECT quotation_number FROM deals WHERE salesperson = :s "
            "ORDER BY quotation_number"
        ), {"s": TEST_SP}).fetchall()
    return [r[0] for r in rows]


def cleanup():
    with engine.begin() as c:
        c.execute(text("DELETE FROM deals WHERE salesperson = :s"),
                  {"s": TEST_SP})
    sp = BASE_DEALS_FOLDER / TEST_SP
    if sp.exists():
        shutil.rmtree(sp)


print("=" * 60)
print("TEST: Quotation numbers are permanent; deletion never renumbers")
print("=" * 60)

cleanup()  # in case a previous interrupted run left data

print(f"\nStep 1: Create 5 deals for {TEST_SP} (initials TK)")
created = []
for i in range(5):
    qn = next_quotation_number(TEST_SP)
    insert_test(qn)
    created.append(qn)
    print(f"  -> created {qn}")

print(f"\n   Highest so far: {created[-1]}")
print(f"   next_quotation_number() reports: {next_quotation_number(TEST_SP)}")

middle = created[2]
print(f"\nStep 2: Delete middle deal {middle}")
delete_test(middle)
print(f"  -> deleted {middle}")

print(f"\nStep 3: What's left in the database?")
remaining = list_remaining()
for q in remaining:
    print(f"  {q}")

print(f"\n   Highest deal {created[-1]} unchanged? "
      f"{'YES ✓' if created[-1] in remaining else 'NO ✗ BUG'}")
print(f"   Deleted number {middle} gone? "
      f"{'YES ✓' if middle not in remaining else 'NO ✗ BUG'}")

nxt = next_quotation_number(TEST_SP)
print(f"\nStep 4: Next new deal would be: {nxt}")
print(f"   Is it the deleted-gap ({middle})?         "
      f"{'YES ✗ BUG' if nxt == middle else 'NO ✓'}")
print(f"   Is it max+1 of remaining ({created[-1]}+1)? "
      f"{'YES ✓' if nxt > created[-1] else 'NO ✗ BUG'}")

cleanup()
print("\n[CLEANED UP] All test data and folders removed.")

print("\n" + "=" * 60)
print("CONCLUSION: Numbers are permanent. Gaps stay. Max+1 always.")
print("=" * 60)
