"""
Excel -> PostgreSQL migration.

USAGE:
    Dry run — all people (no DB changes):
        python migrate_excel_to_db.py

    Dry run — one person only:
        python migrate_excel_to_db.py --person "Furkan Sönmez"

    Commit one person (inserts into DB):
        python migrate_excel_to_db.py --person "Furkan Sönmez" --commit

    Commit all (use only on empty table):
        python migrate_excel_to_db.py --commit

    --force  skips the "table already has rows" safety check.
             Use when adding a new person after others are already migrated.
"""
import sys
import math

# loader.py prints emoji; force UTF-8 so the Windows console doesn't crash
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import pandas as pd
from sqlalchemy import text

from src.loader import load_data, CURRENCY_NORMALIZE
from src.database import get_engine

# Excel (standardized) column  ->  database column
COLUMN_TO_DB = {
    "Salesperson":                    "salesperson",
    "İSTEM TARİHİ":                   "request_date",
    "TEKLİF VERME TARİHİ":            "quote_date",
    "FİRMA":                          "client_firm",
    "TEKLİF İSTEYEN":                 "requester",
    "NUMARA":                         "phone",
    "MAİL ADRESİ":                    "email",
    "İSTEĞİN NEREDEN GELDİĞİ":        "source",
    "İSTEM ÖZETİ":                    "request_summary",
    "İŞ DURUMU":                      "job_status",
    "MUHTEMEL İŞ SONUÇLANMA TARİHİ":  "expected_close_date",
    "TEKLİF VERME DURUMU":            "quote_status",
    "SONUÇLANDIRMA DURUMU":           "result_status",
    "TEKLİF TUTARI":                  "sale_value",
    "PARA BİRİMİ":                    "currency",
    "TEKLİF TUTARI (EUR)":            "sale_value_eur",
    "MALİYET (EUR)":                  "cost_value_eur",
    "DOSYA KONUMU":                   "file_location",
    "AÇIKLAMA":                       "notes",
    "YANIT SON TARİHİ":               "deadline_date",  # column added by sales team later
    "KATEGORİ":                       "category",        # added by sales team later
    "SEKTÖR":                         "sector",          # added by sales team later
    "BÖLGE":                          "region",          # Yurt İçi / Yurt Dışı — added by sales team later
    "ÜLKE":                           "country",         # only when region is Yurt Dışı
}

DATE_COLS = {"request_date", "quote_date", "expected_close_date", "deadline_date"}
NUM_COLS = {"sale_value", "sale_value_eur", "cost_value_eur"}
# VARCHAR length limits from the deals table schema
STR_LIMITS = {
    "salesperson": 100, "client_firm": 200, "requester": 100, "phone": 50,
    "email": 100, "source": 50, "job_status": 50, "quote_status": 50,
    "result_status": 100, "currency": 10, "file_location": 300, "category": 50,
    "sector": 100, "region": 20, "country": 100,
}


def _is_blank(v):
    if v is None:
        return True
    if isinstance(v, float) and math.isnan(v):
        return True
    return str(v).strip() == "" or str(v).strip().lower() in ("nan", "nat")


def clean_str(v):
    if _is_blank(v):
        return None
    return str(v).strip()


def clean_date(v):
    if _is_blank(v):
        return None
    try:
        d = pd.to_datetime(v, errors="coerce")
        if pd.isna(d) or d.year < 2000:
            return None
        return d.date()
    except Exception:
        return None


def clean_num(v):
    if _is_blank(v):
        return None
    try:
        return round(float(v), 2)
    except (ValueError, TypeError):
        return None


def build_rows(person_filter=None):
    df = load_data()

    # Drop the spreadsheet "total" rows that aren't real deals
    # (TOPLAM TUTAR (EURO) / (USD) / (TL) — any TOPLAM summary line)
    if "SONUÇLANDIRMA DURUMU" in df.columns:
        s = df["SONUÇLANDIRMA DURUMU"].astype(str).str.strip().str.upper()
        df = df[~s.str.startswith("TOPLAM")]

    if person_filter:
        df = df[df["Salesperson"] == person_filter]
        if df.empty:
            print(f"\n[!] No rows found for '{person_filter}'. Check the name matches exactly.")
            sys.exit(1)

    rows, issues = [], []
    for idx, src in df.iterrows():
        row = {}
        for xl_col, db_col in COLUMN_TO_DB.items():
            raw = src[xl_col] if xl_col in df.columns else None
            if db_col in DATE_COLS:
                row[db_col] = clean_date(raw)
            elif db_col in NUM_COLS:
                row[db_col] = clean_num(raw)
            else:
                val = clean_str(raw)
                if db_col == "currency" and val:
                    val = CURRENCY_NORMALIZE.get(val.strip().upper(), val)
                limit = STR_LIMITS.get(db_col)
                if limit and val and len(val) > limit:
                    issues.append(
                        f"row {idx}: '{db_col}' is {len(val)} chars "
                        f"(> {limit}); will be truncated")
                    val = val[:limit]
                row[db_col] = val

        if not row.get("salesperson"):
            issues.append(f"row {idx}: SKIPPED — no salesperson")
            continue
        # Skip completely empty rows (Excel trailing blank rows that only have salesperson)
        if not row.get("client_firm") and not row.get("request_date"):
            issues.append(f"row {idx}: SKIPPED — empty row (no client_firm and no request_date)")
            continue
        rows.append(row)

    return rows, issues


def report(rows, issues):
    print("\n" + "=" * 60)
    print(f"  TOTAL ROWS TO MIGRATE: {len(rows)}")
    print("=" * 60)

    by_person = {}
    null_req_date = 0
    statuses, currencies = {}, {}
    for r in rows:
        by_person[r["salesperson"]] = by_person.get(r["salesperson"], 0) + 1
        if r["request_date"] is None:
            null_req_date += 1
        s = r.get("result_status") or "(empty)"
        statuses[s] = statuses.get(s, 0) + 1
        c = r.get("currency") or "(empty)"
        currencies[c] = currencies.get(c, 0) + 1

    print("\nRows per salesperson:")
    for k, v in sorted(by_person.items()):
        print(f"  {k:<25} {v}")

    print(f"\nRows with NO request_date: {null_req_date} "
          f"(allowed — column is nullable)")

    print("\nDistinct result_status values (check 'won' wording):")
    for k, v in sorted(statuses.items(), key=lambda x: -x[1]):
        print(f"  {v:>4}  {k}")

    print("\nDistinct currency values:")
    for k, v in sorted(currencies.items(), key=lambda x: -x[1]):
        print(f"  {v:>4}  {k}")

    if issues:
        print(f"\n[!] {len(issues)} DATA ISSUE(S):")
        for i in issues:
            print(f"  - {i}")
    else:
        print("\n[OK] No data issues detected.")

    if rows:
        print("\nSample of first migrated row:")
        for k, v in rows[0].items():
            print(f"  {k:<22} = {v!r}")


def existing_count(engine):
    with engine.connect() as conn:
        return conn.execute(text("SELECT COUNT(*) FROM deals")).scalar()


def commit_rows(engine, rows):
    insert_sql = text("""
        INSERT INTO deals (
            salesperson, request_date, quote_date, client_firm,
            requester, phone, email, source, request_summary,
            job_status, expected_close_date, quote_status,
            result_status, sale_value, currency, sale_value_eur,
            cost_value_eur, file_location, notes, deadline_date, category,
            sector, region, country
        ) VALUES (
            :salesperson, :request_date, :quote_date, :client_firm,
            :requester, :phone, :email, :source, :request_summary,
            :job_status, :expected_close_date, :quote_status,
            :result_status, :sale_value, :currency, :sale_value_eur,
            :cost_value_eur, :file_location, :notes, :deadline_date, :category,
            :sector, :region, :country
        )
    """)
    with engine.begin() as conn:
        conn.execute(insert_sql, rows)
    print(f"\n[OK] Inserted {len(rows)} rows into the database.")


def main():
    commit = "--commit" in sys.argv
    force  = "--force"  in sys.argv

    # Extract --person "Name" argument
    person_filter = None
    if "--person" in sys.argv:
        idx = sys.argv.index("--person")
        if idx + 1 < len(sys.argv):
            person_filter = sys.argv[idx + 1]
        else:
            print("[!] --person requires a name argument.")
            sys.exit(1)

    scope = f"'{person_filter}'" if person_filter else "ALL salespeople"
    print(f"SCOPE : {scope}")
    print("MODE  :", "[COMMIT] will write to DB" if commit
          else "[DRY RUN] no database changes")

    rows, issues = build_rows(person_filter)
    report(rows, issues)

    if not commit:
        print("\nThis was a DRY RUN. Re-run with --commit to migrate for real.")
        return

    engine = get_engine()
    n = existing_count(engine)
    if n > 0 and not force:
        print(f"\n[ABORT] the 'deals' table already has {n} row(s).")
        print("   To add a new person on top of existing data, add --force.")
        print("   To start fresh, empty the table first then re-run without --force.")
        return

    confirm = input(f"\nType YES to insert {len(rows)} rows: ").strip()
    if confirm == "YES":
        commit_rows(engine, rows)
    else:
        print("Cancelled — nothing was written.")


if __name__ == "__main__":
    main()
