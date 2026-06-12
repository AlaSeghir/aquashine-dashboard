import pandas as pd
import os
import shutil
import tempfile
import requests
import xml.etree.ElementTree as ET

SALESPEOPLE = [
    {
        "path": r"C:\Users\ALASGHAIER\OneDrive - AKA SU TEKNOLOJİLERİ A.Ş\Furkan Sönmez - Teklif Takip",
        "file": "TEKLİF İSTEM TAKİP TABLOSU-REV01.xlsx",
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
    {
        "path": r"C:\Users\ALASGHAIER\OneDrive - AKA SU TEKNOLOJİLERİ A.Ş\Gülay Kaya - Satış",
        "file": "TEKLİF İSTEM TAKİP TABLOSU.xlsx",
        "name": "Gülay Kaya",
        "sheet": 0
    },
]

COLUMN_MAP = {
    "FİRMASI": "FİRMA",
    "TEKLİF TUTARI (EURO)": "TEKLİF TUTARI",
    "İSTEM NO": "TTT",
    "PARA BİRİMİ2": "PARA BİRİMİ",
    "PARA BİRİMİ22": "PARA BİRİMİ",
    "MALİYET1": "MALİYET",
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

def get_exchange_rates():
    """Fetch live exchange rates from TCMB (Turkey Central Bank) XML feed."""
    try:
        response = requests.get(
            "https://www.tcmb.gov.tr/kurlar/today.xml",
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0"}
        )
        response.raise_for_status()
        root = ET.fromstring(response.content)

        # Parse USD and EUR rates against TRY
        rates_try = {}
        for currency in root.findall("Currency"):
            code = currency.get("CurrencyCode")
            forex_buying = currency.findtext("ForexBuying")
            if code and forex_buying:
                try:
                    rates_try[code] = float(forex_buying.replace(",", "."))
                except:
                    pass

        # We need rates relative to EUR
        # EUR/TRY and USD/TRY → then USD/EUR = (USD/TRY) / (EUR/TRY)
        eur_try = rates_try.get("EUR")
        usd_try = rates_try.get("USD")

        if eur_try and usd_try:
            # Each value = how many of that currency equal 1 EUR.
            # convert_to_eur divides the amount by this, so 1 unit of the
            # currency becomes (1 / rate) EUR.
            rates = {
                "EUR": 1.0,
                "USD": eur_try / usd_try,  # how many USD = 1 EUR
                "TRY": eur_try,            # how many TRY = 1 EUR
            }
            print(f"[OK] TCMB rates fetched - 1 EUR = {eur_try:.2f} TRY, 1 USD = {usd_try:.4f} TRY")
            return rates
        else:
            raise ValueError("EUR or USD rate not found in TCMB XML")

    except Exception as e:
        print(f"[WARN] TCMB rate fetch failed, using fallback: {e}")
        return {"EUR": 1.0, "USD": 1.08, "TRY": 38.0}

def convert_to_eur(amount, currency, rates):
    try:
        currency = CURRENCY_NORMALIZE.get(str(currency).strip().upper(), "EUR")
        amount = float(amount)
        if currency == "EUR":
            return amount
        if currency in rates:
            return amount / rates[currency]
        return amount
    except:
        return None

def standardize_columns(df):
    df.columns = df.columns.str.strip()
    df = df.rename(columns=COLUMN_MAP)
    df = df.loc[:, ~df.columns.duplicated()]
    return df

def load_data():
    all_data = []
    rates = get_exchange_rates()

    for person in SALESPEOPLE:
        filepath = os.path.join(person["path"], person["file"])

        try:
            with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
                shutil.copy2(filepath, tmp.name)
                df = pd.read_excel(tmp.name, header=4, sheet_name=person["sheet"])

            df = standardize_columns(df)
            df["Salesperson"] = person["name"]

            df["TEKLİF TUTARI"] = pd.to_numeric(df["TEKLİF TUTARI"], errors="coerce")

            if "PARA BİRİMİ" in df.columns:
                df["PARA BİRİMİ"] = df["PARA BİRİMİ"].fillna("EUR").astype(str)
                df["TEKLİF TUTARI (EUR)"] = [
                    convert_to_eur(amount, currency, rates)
                    for amount, currency in zip(df["TEKLİF TUTARI"], df["PARA BİRİMİ"])
                ]
            else:
                df["TEKLİF TUTARI (EUR)"] = df["TEKLİF TUTARI"]

            if "MALİYET" in df.columns:
                df["MALİYET"] = pd.to_numeric(df["MALİYET"], errors="coerce")
                currency_col = df["PARA BİRİMİ"] if "PARA BİRİMİ" in df.columns else pd.Series(["EUR"] * len(df))
                df["MALİYET (EUR)"] = [
                    convert_to_eur(a, c, rates)
                    for a, c in zip(df["MALİYET"], currency_col)
                ]

            all_data.append(df)
            print(f"✅ Loaded {person['name']} — {len(df)} rows")

        except Exception as e:
            print(f"⚠️ Could not load {person['name']}'s file: {e}")

    combined = pd.concat(all_data, ignore_index=True)
    return combined