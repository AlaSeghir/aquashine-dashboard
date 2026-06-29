import pandas as pd

def clean_data(df):
    df = df[df["SONUÇLANDIRMA DURUMU"] != "TOPLAM TUTAR (EURO)"]
    df.columns = df.columns.str.strip()
    df["İSTEM TARİHİ"] = pd.to_datetime(df["İSTEM TARİHİ"], errors="coerce")
    if "TEKLİF VERME TARİHİ" in df.columns:
        df["TEKLİF VERME TARİHİ"] = pd.to_datetime(df["TEKLİF VERME TARİHİ"], errors="coerce")
    df["TEKLİF TUTARI (EUR)"] = pd.to_numeric(df["TEKLİF TUTARI (EUR)"], errors="coerce")
    if "MALİYET (EUR)" in df.columns:
        df["MALİYET (EUR)"] = pd.to_numeric(df["MALİYET (EUR)"], errors="coerce")
    # Effective date for period attribution: prefer the CONTRACT date (so revenue
    # lands in the period the contract was signed), then fall back to the quote
    # date, then the request date. The fallback makes the switch a smooth
    # transition — deals without a contract date keep using their quote date.
    if "SÖZLEŞME TARİHİ" in df.columns:
        df["SÖZLEŞME TARİHİ"] = pd.to_datetime(df["SÖZLEŞME TARİHİ"], errors="coerce")
        eff = df["SÖZLEŞME TARİHİ"].copy()
    else:
        eff = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    if "TEKLİF VERME TARİHİ" in df.columns:
        eff = eff.fillna(df["TEKLİF VERME TARİHİ"])
    eff = eff.fillna(df["İSTEM TARİHİ"])
    df["_EFF_DATE"] = eff
    df = df.dropna(subset=["_EFF_DATE"])
    return df

def filter_by_period(df, period, date_col="_EFF_DATE", year=None, month=None):
    # Normalize to midnight so time-of-day never affects range comparisons
    today = pd.Timestamp.today().normalize()

    if period == "Daily":
        return df[df[date_col].dt.date == today.date()]
    elif period == "Weekly":
        start = today - pd.Timedelta(days=today.weekday())
        end = start + pd.Timedelta(days=7)
        return df[(df[date_col] >= start) & (df[date_col] < end)]
    elif period == "Monthly":
        return df[(df[date_col].dt.month == today.month) &
                  (df[date_col].dt.year == today.year)]
    elif period == "Quarterly":
        quarter = (today.month - 1) // 3
        start_month = quarter * 3 + 1
        start = pd.Timestamp(today.year, start_month, 1)
        end = start + pd.DateOffset(months=3)
        return df[(df[date_col] >= start) & (df[date_col] < end)]
    elif period == "Yearly":
        return df[df[date_col].dt.year == today.year]
    elif period == "SpecificMonth" and year and month:
        return df[(df[date_col].dt.year == year) & (df[date_col].dt.month == month)]
    return df

def calculate_kpis(df):
    total_leads = len(df)
    won = df[df["SONUÇLANDIRMA DURUMU"] == "Satış kazanıldı"]
    won_deals = len(won)

    conversion_rate = (won_deals / total_leads * 100) if total_leads > 0 else 0
    revenue = won["TEKLİF TUTARI (EUR)"].sum()
    avg_sale = won["TEKLİF TUTARI (EUR)"].mean() if won_deals > 0 else 0

    total_pipeline = df["TEKLİF TUTARI (EUR)"].sum()
    revenue_conversion = (revenue / total_pipeline * 100) if total_pipeline > 0 else 0

    if "MALİYET (EUR)" in df.columns:
        cost = won["MALİYET (EUR)"].sum() if won_deals > 0 else 0.0
        profit = round(revenue - cost, 2)
        margin = round((profit / revenue * 100), 1) if revenue > 0 else 0.0
    else:
        cost = profit = margin = None

    return {
        "Total Leads": total_leads,
        "Won Deals": won_deals,
        "Conversion Rate": round(conversion_rate, 1),
        "Revenue (€)": round(revenue, 2),
        "Avg Sale (€)": round(avg_sale, 2),
        "Total Pipeline (€)": round(total_pipeline, 2),
        "Revenue Conversion (%)": round(revenue_conversion, 1),
        "Margin %": margin,
        "Profit (€)": profit,
    }