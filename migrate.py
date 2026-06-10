import pandas as pd
import os
import shutil
import tempfile
from src.database import get_engine
from src.loader import get_exchange_rates, convert_to_eur
from sqlalchemy import text

SALESPEOPLE = [
    {
        "path": r"C:\Users\ALASGHAIER\OneDrive - AKA SU TEKNOLOJİLERİ A.Ş\Furkan Sönmez - Teklif Takip",
        "file": "TEKLİF İSTEM TAKİP TABLOSU.xlsx",
        "name": "Furkan Sönmez",
        "sheet": 0
    },
    {
        "path": r"C:\Users\ALASGHAIER\OneDrive - AKA SU TEKNOLOJİLERİ A.Ş\Cüneyt Kaya - Teklif Takip",
        "file": "TEKLİF İSTEM TAKİP TABLOSU - ÖZET TABLOSU.xlsx",
        "name": "Cüneyt Kaya",
        "sheet": 0
    },
    {
        "path": r"C:\Users\ALASGHAIER\OneDrive - AKA SU TEKNOLOJİLERİ A.Ş\Nursena Ekinci - Teklif Takip",
        "file": "TEKLİF İSTEM TAKİP TABLOSU.xlsx",
        "name": "Nursena Ekinci",
        "sheet": "TEKLİF İSTEM TAKİP TABLOSU"
    },
]

COLUMN_MAP = {
    "FİRMASI": "FİRMA",
    "TEKLİF TUTARI (EURO)": "TEKLİF TUTARI",
    "İSTEM NO": "TTT",
}

CURRENCY_NORMALIZE = {
    "EURO": "EUR",
    "EUR": "EUR",
    "USD": "USD",
    "DOLAR": "USD",
    "DOLLAR": "USD",
    "TRY": "TRY",
    "TL": "TRY",
    "TÜRK LİRASI": "TRY",
}

def safe_str(val):
    if val is None:
        return None
    s = str(val).strip()
    if s in ("", "None", "nan", "NaN"):
        return None
    return s

def safe_date(val):
    try:
        if pd.isna(val):
            return None
    except:
        pass
    try:
        return pd.to_datetime(val).date()
    except:
        return None

def safe_float(val):
    try:
        f = float(val)
        if pd.isna(f):
            return None
        return f
    except:
        return None

def migrate():
    engine = get_engine()
    rates = get_exchange_rates()
    total_inserted = 0
    total_skipped = 0

    for person in SALESPEOPLE:
        filepath = os.path.join(person["path"], person["file"])
        print(f"\n📂 Processing {person['name']}...")

        try:
            with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
                shutil.copy2(filepath, tmp.name)
                df = pd.read_excel(tmp.name, header=4, sheet_name=person["sheet"])

            df.columns = df.columns.str.strip()
            df = df.rename(columns=COLUMN_MAP)
            df = df[df["SONUÇLANDIRMA DURUMU"] != "TOPLAM TUTAR (EURO)"]
            df["İSTEM TARİHİ"] = pd.to_datetime(df["İSTEM TARİHİ"], errors="coerce")
            df = df.dropna(subset=["İSTEM TARİHİ"])
            df["TEKLİF TUTARI"] = pd.to_numeric(df["TEKLİF TUTARI"], errors="coerce")

            if "PARA BİRİMİ" in df.columns:
                df["PARA BİRİMİ"] = df["PARA BİRİMİ"].fillna("EUR").astype(str).str.strip().str.upper()
                df["PARA BİRİMİ"] = df["PARA BİRİMİ"].map(lambda x: CURRENCY_NORMALIZE.get(x, "EUR"))
            else:
                df["PARA BİRİMİ"] = "EUR"

            df["TEKLİF TUTARI (EUR)"] = [
                convert_to_eur(val, cur, rates)
                for val, cur in zip(df["TEKLİF TUTARI"], df["PARA BİRİMİ"])
            ]

            inserted = 0
            with engine.connect() as conn:
                for _, row in df.iterrows():
                    try:
                        conn.execute(text("""
                            INSERT INTO deals (
                                salesperson, request_date, quote_date,
                                client_firm, requester, phone, email,
                                source, request_summary, job_status,
                                expected_close_date, quote_status,
                                result_status, sale_value, currency,
                                sale_value_eur, file_location, notes
                            ) VALUES (
                                :salesperson, :request_date, :quote_date,
                                :client_firm, :requester, :phone, :email,
                                :source, :request_summary, :job_status,
                                :expected_close_date, :quote_status,
                                :result_status, :sale_value, :currency,
                                :sale_value_eur, :file_location, :notes
                            )
                        """), {
                            "salesperson": person["name"],
                            "request_date": safe_date(row.get("İSTEM TARİHİ")),
                            "quote_date": safe_date(row.get("TEKLİF VERME TARİHİ")),
                            "client_firm": safe_str(row.get("FİRMA")),
                            "requester": safe_str(row.get("TEKLİF İSTEYEN")),
                            "phone": safe_str(row.get("NUMARA")),
                            "email": safe_str(row.get("MAİL ADRESİ")),
                            "source": safe_str(row.get("İSTEĞİN NEREDEN GELDİĞİ")),
                            "request_summary": safe_str(row.get("İSTEM ÖZETİ")),
                            "job_status": safe_str(row.get("İŞ DURUMU")),
                            "expected_close_date": safe_date(row.get("MUHTEMEL İŞ SONUÇLANMA TARİHİ")),
                            "quote_status": safe_str(row.get("TEKLİF VERME DURUMU")),
                            "result_status": safe_str(row.get("SONUÇLANDIRMA DURUMU")),
                            "sale_value": safe_float(row.get("TEKLİF TUTARI")),
                            "currency": safe_str(row.get("PARA BİRİMİ")) or "EUR",
                            "sale_value_eur": safe_float(row.get("TEKLİF TUTARI (EUR)")),
                            "file_location": safe_str(row.get("DOSYA KONUMU")),
                            "notes": safe_str(row.get("AÇIKLAMA")),
                        })
                        inserted += 1
                        total_inserted += 1
                    except Exception as e:
                        total_skipped += 1
                        print(f"  ⚠️ Skipped row: {e}")

                conn.commit()
            print(f"✅ {person['name']} — {inserted} rows inserted")

        except Exception as e:
            print(f"⚠️ Failed to process {person['name']}: {e}")

    print(f"\n🎉 Migration complete!")
    print(f"✅ Total inserted: {total_inserted}")
    print(f"⚠️ Total skipped: {total_skipped}")

if __name__ == "__main__":
    migrate()