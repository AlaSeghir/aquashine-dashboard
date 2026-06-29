from sqlalchemy import create_engine, text
import pandas as pd
from src.config import DB_CONFIG

def get_engine():
    url = f"postgresql+psycopg2://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
    return create_engine(url)


def deal_exists(quotation_number: str) -> bool:
    """True if a deal with this quotation number is already saved.
    Used to stop duplicate inserts (e.g. clicking Save several times) and
    accidental reuse of a number that already belongs to another deal."""
    engine = get_engine()
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT 1 FROM deals WHERE quotation_number = :q LIMIT 1"),
            {"q": quotation_number}).first()
    return row is not None


def get_marketing_engine():
    """Engine for the separate 'aquashine_marketing' DB (the tenders pipeline)."""
    cfg = dict(DB_CONFIG)
    cfg["database"] = "aquashine_marketing"
    url = f"postgresql+psycopg2://{cfg['user']}:{cfg['password']}@{cfg['host']}:{cfg['port']}/{cfg['database']}"
    return create_engine(url)


def get_tenders_dataframe():
    """All water/wastewater tenders found by the EKAP pipeline, newest first."""
    return pd.read_sql(
        "SELECT * FROM tenders ORDER BY found_at DESC, id DESC",
        get_marketing_engine())

def test_connection():
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("✅ Database connected successfully")
        return True
    except Exception as e:
        print(f"⚠️ Database connection failed: {e}")
        return False

def get_all_deals():
    engine = get_engine()
    df = pd.read_sql("SELECT * FROM deals ORDER BY request_date DESC", engine)
    return df


def get_latest_company_info():
    """Return {client_firm: {sector, region, country, requester, phone, email}}
    using the most recent deal (highest id) for each company — used to auto-fill
    the New Request form for returning customers."""
    engine = get_engine()
    df = pd.read_sql("""
        SELECT DISTINCT ON (client_firm)
            client_firm, sector, region, country, requester, phone, email
        FROM deals
        WHERE client_firm IS NOT NULL AND btrim(client_firm) <> ''
        ORDER BY client_firm, id DESC
    """, engine)

    def _clean(v):
        if v is None or (isinstance(v, float) and pd.isna(v)) or pd.isna(v):
            return None
        s = str(v).strip()
        return s or None

    out = {}
    for _, r in df.iterrows():
        firm = _clean(r["client_firm"])
        if not firm:
            continue
        out[firm] = {
            "sector": _clean(r["sector"]),
            "region": _clean(r["region"]),
            "country": _clean(r["country"]),
            "requester": _clean(r["requester"]),
            "phone": _clean(r["phone"]),
            "email": _clean(r["email"]),
        }
    return out

def insert_deal(deal: dict):
    engine = get_engine()
    with engine.connect() as conn:
        conn.execute(text("""
            INSERT INTO deals (
                quotation_number,
                salesperson, request_date, quote_date, contract_date, client_firm,
                requester, phone, email, source, request_summary,
                job_status, expected_close_date, quote_status,
                result_status, sale_value, currency, sale_value_eur,
                cost_value, cost_value_eur,
                file_location, notes, deadline_date, category,
                sector, region, country
            ) VALUES (
                :quotation_number,
                :salesperson, :request_date, :quote_date, :contract_date, :client_firm,
                :requester, :phone, :email, :source, :request_summary,
                :job_status, :expected_close_date, :quote_status,
                :result_status, :sale_value, :currency, :sale_value_eur,
                :cost_value, :cost_value_eur,
                :file_location, :notes, :deadline_date, :category,
                :sector, :region, :country
            )
        """), deal)
        conn.commit()
    print(f"[OK] Deal inserted for {deal['salesperson']}")

def get_overdue_deals(role, full_name):
    """Return deals where the proposal hasn't been sent yet and the deadline
    is today, tomorrow, or already past."""
    import pandas as pd
    engine = get_engine()
    person_filter = ""
    params = {}
    if role == "salesperson":
        person_filter = "AND salesperson = :name"
        params["name"] = full_name
    query = text(f"""
        SELECT quotation_number, salesperson, client_firm, requester,
               deadline_date, quote_status
        FROM deals
        WHERE deadline_date IS NOT NULL
          AND deadline_date <= CURRENT_DATE + INTERVAL '1 day'
          AND (quote_status IS NULL OR quote_status != 'Teklif verildi')
          {person_filter}
        ORDER BY deadline_date ASC
    """)
    with engine.connect() as conn:
        result = conn.execute(query, params)
        df = pd.DataFrame(result.fetchall(), columns=list(result.keys()))
    return df


def get_deals_as_dataframe():
    """Load all deals from DB in the same format as the Excel loader."""
    engine = get_engine()
    df = pd.read_sql("""
        SELECT
            id AS "TTT",
            quotation_number AS "Teklif No",
            request_date AS "İSTEM TARİHİ",
            quote_date AS "TEKLİF VERME TARİHİ",
            contract_date AS "SÖZLEŞME TARİHİ",
            requester AS "TEKLİF İSTEYEN",
            client_firm AS "FİRMA",
            phone AS "NUMARA",
            email AS "MAİL ADRESİ",
            source AS "İSTEĞİN NEREDEN GELDİĞİ",
            request_summary AS "İSTEM ÖZETİ",
            job_status AS "İŞ DURUMU",
            expected_close_date AS "MUHTEMEL İŞ SONUÇLANMA TARİHİ",
            quote_status AS "TEKLİF VERME DURUMU",
            result_status AS "SONUÇLANDIRMA DURUMU",
            sale_value AS "TEKLİF TUTARI",
            currency AS "PARA BİRİMİ",
            sale_value_eur AS "TEKLİF TUTARI (EUR)",
            cost_value_eur AS "MALİYET (EUR)",
            file_location AS "DOSYA KONUMU",
            notes AS "AÇIKLAMA",
            salesperson AS "Salesperson",
            deadline_date AS "YANIT SON TARİHİ",
            category AS "KATEGORİ",
            sector AS "SEKTÖR",
            region AS "BÖLGE",
            country AS "ÜLKE"
        FROM deals
        ORDER BY request_date DESC
    """, engine)
    return df


def get_deal_by_id(deal_id: int):
    engine = get_engine()
    df = pd.read_sql(
        "SELECT * FROM deals WHERE id = %(id)s",
        engine, params={"id": deal_id}
    )
    return df.iloc[0].to_dict() if not df.empty else None


def update_deal(deal_id: int, updates: dict):
    from src.loader import get_exchange_rates, convert_to_eur, CURRENCY_NORMALIZE
    if "sale_value" in updates and "currency" in updates:
        rates = get_exchange_rates()
        updates["sale_value_eur"] = convert_to_eur(updates["sale_value"], updates["currency"], rates)
        # Store the normalized currency code (EUR/USD/TRY) to match migrated data
        updates["currency"] = CURRENCY_NORMALIZE.get(
            str(updates["currency"]).strip().upper(), updates["currency"])
    engine = get_engine()
    set_clause = ", ".join(f"{col} = :{col}" for col in updates)
    updates["_id"] = deal_id
    with engine.begin() as conn:
        conn.execute(text(f"UPDATE deals SET {set_clause} WHERE id = :_id"), updates)
    print(f"[OK] Deal {deal_id} updated")