import streamlit as st
import pandas as pd
import plotly.express as px
from src.loader import load_data
from src.kpis import clean_data, calculate_kpis, filter_by_period
from src.database import get_deals_as_dataframe, get_overdue_deals
from src.auth import can_see_all, filter_visible_deals
from src.style import section_header, render_table, fmt_money

TRANSLATIONS = {
    "EN": {
        "title": "💧 Aquashine Sales Performance Dashboard",
        "salesperson": "👤 Salesperson",
        "time_period": "📅 Time Period",
        "status_filter": "📋 Result Status",
        "quote_status_filter": "📝 Quote Status",
        "sector_filter": "🏭 Sector",
        "region_filter": "🌍 Region",
        "all": "All",
        "periods": ["Daily", "Weekly", "Monthly", "Quarterly", "Yearly", "Specific Month"],
        "months_full": ["January","February","March","April","May","June","July","August","September","October","November","December"],
        "year_label": "Year",
        "month_label": "Month",
        "kpis_title": "📊 KPIs",
        "total_leads": "🎯 Total Leads",
        "won_deals": "✅ Won Deals",
        "conversion_rate": "📈 Conversion Rate",
        "revenue": "💶 Revenue",
        "avg_sale": "💰 Avg Sale",
        "total_pipeline": "📦 Total Pipeline",
        "margin": "📉 Margin %",
        "profit": "💵 Profit",
        "pending": "⏳ Pending cost data",
        "overdue_title": "⚠️ Proposals Not Yet Sent",
        "overdue_subtitle": "These proposals have not been sent to the client yet and the deadline is today, tomorrow, or already past.",
        "overdue_cols": ["Quotation #", "Salesperson", "Client", "Requester", "Deadline", "Urgency", "Quote Status"],
        "deal_breakdown": "📋 Deal Breakdown",
        "charts": "📈 Charts",
        "monthly_revenue": "Monthly Revenue by Salesperson (€)",
        "monthly_conversion": "Monthly Conversion Rate (%)",
        "deal_status": "Deal Status Breakdown",
        "no_won_deals": "No won deals to display revenue chart.",
        "no_data": "No data available for the selected period.",
        "proposal_price": "Proposal Price (EUR)",
        "proposal_unit": "Proposal Price Unit",
        "breakdown_total": "💰 Total Proposal Amount",
        "breakdown_count": "🔢 Deals",
        "breakdown_total_help": "Sum of proposal prices (EUR) for the deals shown below — respects the period and the filters above (e.g. Result Status = Satış kaybedildi).",
        "quote_date": "Quote Date",
        "contract_date": "Contract Date",
        "request_date": "Request Date",
        "col_quotation": "Quotation #",
        "col_category": "Category",
        "col_company": "Company",
        "col_sector": "Sector",
        "col_region": "Region",
        "col_country": "Country",
        "col_requester": "Requester",
        "col_quote_status": "Quote Status",
        "col_result_status": "Result Status",
        "col_salesperson": "Salesperson",
        "data_source": "📦 Data Source",
        "ax_month": "Month",
        "ax_revenue": "Revenue (€)",
        "ax_conversion": "Conversion Rate (%)",
        "ax_salesperson": "Salesperson",
        "ax_status": "Status",
        "ax_count": "Count",
    },
    "TR": {
        "title": "💧 Aquashine Satış Performans Paneli",
        "salesperson": "👤 Satış Temsilcisi",
        "time_period": "📅 Zaman Periyodu",
        "status_filter": "📋 Sonuç Durumu",
        "quote_status_filter": "📝 Teklif Durumu",
        "sector_filter": "🏭 Sektör",
        "region_filter": "🌍 Bölge",
        "all": "Tümü",
        "periods": ["Günlük", "Haftalık", "Aylık", "Çeyreklik", "Yıllık", "Belirli Ay"],
        "months_full": ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"],
        "year_label": "Yıl",
        "month_label": "Ay",
        "kpis_title": "📊 KPI'lar",
        "total_leads": "🎯 Toplam Talep",
        "won_deals": "✅ Kazanılan Satışlar",
        "conversion_rate": "📈 Dönüşüm Oranı",
        "revenue": "💶 Gelir",
        "avg_sale": "💰 Ortalama Satış",
        "total_pipeline": "📦 Toplam Teklif Hacmi",
        "margin": "📉 Marj %",
        "profit": "💵 Kâr",
        "pending": "⏳ Maliyet verisi bekleniyor",
        "overdue_title": "⚠️ Henüz Gönderilmemiş Teklifler",
        "overdue_subtitle": "Bu teklifler müşteriye henüz gönderilmedi ve son tarih bugün, yarın veya geçmiş durumda.",
        "overdue_cols": ["Teklif No", "Satış Temsilcisi", "Firma", "Talep Eden", "Son Tarih", "Aciliyet", "Teklif Durumu"],
        "deal_breakdown": "📋 Satış Detayları",
        "charts": "📈 Grafikler",
        "monthly_revenue": "Satış Temsilcisine Göre Aylık Gelir (€)",
        "monthly_conversion": "Aylık Dönüşüm Oranı (%)",
        "deal_status": "Satış Durumu Dağılımı",
        "no_won_deals": "Gelir grafiği için kazanılmış satış bulunamadı.",
        "no_data": "Seçilen dönem için veri bulunamadı.",
        "proposal_price": "Teklif Fiyatı (EUR)",
        "proposal_unit": "Para Birimi",
        "breakdown_total": "💰 Toplam Teklif Tutarı",
        "breakdown_count": "🔢 Adet",
        "breakdown_total_help": "Aşağıda görünen satışların teklif tutarları (EUR) toplamı — dönem ve yukarıdaki filtreleri dikkate alır (örn. Sonuç Durumu = Satış kaybedildi).",
        "quote_date": "Teklif Tarihi",
        "contract_date": "Sözleşme Tarihi",
        "request_date": "İstem Tarihi",
        "col_quotation": "Teklif No",
        "col_category": "Kategori",
        "col_company": "Firma",
        "col_sector": "Sektör",
        "col_region": "Bölge",
        "col_country": "Ülke",
        "col_requester": "Teklif İsteyen",
        "col_quote_status": "Teklif Verme Durumu",
        "col_result_status": "Sonuçlandırma Durumu",
        "col_salesperson": "Satış Temsilcisi",
        "data_source": "📦 Veri Kaynağı",
        "ax_month": "Ay",
        "ax_revenue": "Gelir (€)",
        "ax_conversion": "Dönüşüm Oranı (%)",
        "ax_salesperson": "Satış Temsilcisi",
        "ax_status": "Durum",
        "ax_count": "Adet",
    }
}

MONTH_NAMES = {
    "EN": ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"],
    "TR": ["Oca","Şub","Mar","Nis","May","Haz","Tem","Ağu","Eyl","Eki","Kas","Ara"],
}

def fmt_month(period_str, lang):
    """Convert '2025-08' → 'Aug 2025' or 'Ağu 2025' depending on lang."""
    year, m = period_str.split("-")
    return f"{MONTH_NAMES[lang][int(m) - 1]} {year}"

PERIOD_MAP_TR = {
    "Günlük": "Daily",
    "Haftalık": "Weekly",
    "Aylık": "Monthly",
    "Çeyreklik": "Quarterly",
    "Yıllık": "Yearly",
    "Belirli Ay": "SpecificMonth",
    "Specific Month": "SpecificMonth",
}

@st.cache_data(ttl=300)
def get_excel_data():
    df = load_data()
    return clean_data(df)

@st.cache_data(ttl=60)
def get_db_data():
    df = get_deals_as_dataframe()
    return clean_data(df)

def _fmt_days(days, lang):
    if days < 0:
        return f"{'Due tomorrow' if days == -1 else f'Due in {abs(days)} days'}" if lang == "EN" else f"{'Yarın son' if days == -1 else f'{abs(days)} gün kaldı'}"
    if days == 0:
        return "Due today" if lang == "EN" else "Bugün son"
    return f"{days} day{'s' if days != 1 else ''} overdue" if lang == "EN" else f"{days} gün gecikti"

def _show_overdue_alerts(role, full_name, T, lang="EN"):
    import pandas as pd
    try:
        overdue = get_overdue_deals(role, full_name)
    except Exception:
        return
    overdue = filter_visible_deals(overdue, role, full_name)  # managers don't see the boss
    if overdue.empty:
        return
    today = pd.Timestamp.today().normalize()
    overdue = overdue.copy()
    overdue["_days"] = (today - pd.to_datetime(overdue["deadline_date"])).dt.days
    overdue["urgency"] = overdue["_days"].apply(lambda d: _fmt_days(d, lang))
    overdue = overdue.sort_values("_days", ascending=False)
    display = overdue[["quotation_number", "salesperson", "client_firm",
                        "requester", "deadline_date", "urgency", "quote_status"]].copy()
    display.columns = T["overdue_cols"]
    st.markdown(f"""
    <div style="background:#FFF3CD;border:1px solid #FFEAA7;border-left:5px solid #F39C12;
                border-radius:12px;padding:14px 18px;margin-bottom:16px;">
        <div style="color:#856404;font-weight:700;font-size:1em;margin-bottom:4px;">
            {T['overdue_title']} — {len(overdue)}
        </div>
        <div style="color:#856404;font-size:0.83em;">{T['overdue_subtitle']}</div>
    </div>
    """, unsafe_allow_html=True)
    render_table(display, max_height=250)

def show_dashboard(role, full_name):
    lang = st.radio("🌐 Language / Dil", ["EN", "TR"], horizontal=True)

    T = TRANSLATIONS[lang]
    section_header("📊", T["title"].replace("💧 ", ""), "Sales performance overview")
    _show_overdue_alerts(role, full_name, T, lang)

    df = get_db_data()
    # A sales manager sees the team + themselves, but never the boss (admin).
    df = filter_visible_deals(df, role, full_name, person_col="Salesperson")

    col1, col2 = st.columns(2)
    with col1:
        if can_see_all(role):
            salespersons = [T["all"]] + list(df["Salesperson"].unique())
            selected_person = st.selectbox(T["salesperson"], salespersons)
        else:
            selected_person = full_name
            st.info(f"👤 Showing data for: **{full_name}**")
    with col2:
        period_label = st.selectbox(T["time_period"], T["periods"])

    period = PERIOD_MAP_TR.get(period_label, period_label)

    selected_year = None
    selected_month = None
    period_display = period_label
    if period == "SpecificMonth":
        import datetime
        cy = datetime.date.today().year
        sc1, sc2 = st.columns(2)
        with sc1:
            selected_year = st.selectbox(T["year_label"], list(range(2025, cy + 2)))
        with sc2:
            selected_month_name = st.selectbox(T["month_label"], T["months_full"])
            selected_month = T["months_full"].index(selected_month_name) + 1
        period_display = f"{selected_month_name} {selected_year}"

    filter_person = None if selected_person == T["all"] else selected_person

    filtered = filter_by_period(df, period, year=selected_year, month=selected_month)
    if filter_person:
        filtered = filtered[filtered["Salesperson"] == filter_person]

    kpis = calculate_kpis(filtered)

    st.markdown("---")
    st.subheader(f"{T['kpis_title']} — {period_display} {'(' + selected_person + ')' if selected_person != T['all'] else '(' + T['all'] + ')'}")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric(T["total_leads"], kpis["Total Leads"])
    c2.metric(T["won_deals"], kpis["Won Deals"])
    c3.metric(T["conversion_rate"], f"{kpis['Conversion Rate']}%")
    c4.metric(T["revenue"], f"€{fmt_money(kpis['Revenue (€)'])}")
    c5.metric(T["avg_sale"], f"€{fmt_money(kpis['Avg Sale (€)'])}")

    st.markdown("---")
    c6, c7, c8, c9 = st.columns(4)
    c6.metric(T["total_pipeline"], f"€{fmt_money(kpis['Total Pipeline (€)'])}")
    c7.metric("💹 Revenue Conversion", f"{kpis['Revenue Conversion (%)']:.1f}%")
    margin_val = kpis.get("Margin %")
    profit_val = kpis.get("Profit (€)")
    c8.metric(T["margin"], f"{margin_val}%" if margin_val is not None else T["pending"])
    c9.metric(T["profit"], f"€{fmt_money(profit_val)}" if profit_val is not None else T["pending"])

    st.markdown("---")
    st.subheader(T["deal_breakdown"])

    # Filters that drill the Deal Breakdown table only (KPIs/charts unaffected)
    def _opts(col):
        if col not in filtered.columns:
            return []
        return sorted(s for s in filtered[col].dropna().unique() if str(s).strip())

    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1:
        sel_status = st.selectbox(T["status_filter"], [T["all"]] + _opts("SONUÇLANDIRMA DURUMU"))
    with fc2:
        sel_quote = st.selectbox(T["quote_status_filter"], [T["all"]] + _opts("TEKLİF VERME DURUMU"))
    with fc3:
        sel_sector = st.selectbox(T["sector_filter"], [T["all"]] + _opts("SEKTÖR"))
    with fc4:
        sel_region = st.selectbox(T["region_filter"], [T["all"]] + _opts("BÖLGE"))

    table_df = filtered
    for col, val in [("SONUÇLANDIRMA DURUMU", sel_status), ("TEKLİF VERME DURUMU", sel_quote),
                     ("SEKTÖR", sel_sector), ("BÖLGE", sel_region)]:
        if val != T["all"] and col in table_df.columns:
            table_df = table_df[table_df[col] == val]

    # Total proposal amount for whatever the breakdown currently shows. Lets the
    # boss pick a period + Result Status (e.g. "Satış kaybedildi") and read the
    # summed proposal price — the downside as well as the upside.
    _pcol = "TEKLİF TUTARI (EUR)"
    _amt = pd.to_numeric(table_df[_pcol], errors="coerce").sum() if _pcol in table_df.columns else 0.0
    _tlabel = T["breakdown_total"] if sel_status == T["all"] else f"{T['breakdown_total']} — {sel_status}"
    mcol1, mcol2 = st.columns(2)
    mcol1.metric(_tlabel, f"€{fmt_money(_amt)}", help=T["breakdown_total_help"])
    mcol2.metric(T["breakdown_count"], len(table_df))

    filtered_display = table_df.rename(columns={
        "TEKLİF TUTARI (EUR)": T["proposal_price"],
        "PARA BİRİMİ": T["proposal_unit"],
        "TEKLİF VERME TARİHİ": T["quote_date"],
        "SÖZLEŞME TARİHİ": T["contract_date"],
        "İSTEM TARİHİ": T["request_date"],
        "FİRMA": T["col_company"],
        "TEKLİF İSTEYEN": T["col_requester"],
        "TEKLİF VERME DURUMU": T["col_quote_status"],
        "SONUÇLANDIRMA DURUMU": T["col_result_status"],
        "Salesperson": T["col_salesperson"],
        "Teklif No": T["col_quotation"],
        "KATEGORİ": T["col_category"],
        "SEKTÖR": T["col_sector"],
        "BÖLGE": T["col_region"],
        "ÜLKE": T["col_country"],
    })

    display_cols = [T["col_quotation"], T["col_category"], T["quote_date"], T["contract_date"], T["request_date"], T["col_company"], T["col_sector"], T["col_region"], T["col_country"], T["col_requester"], T["col_quote_status"], T["col_result_status"], T["proposal_price"], T["proposal_unit"], T["col_salesperson"]]
    display_cols = [c for c in display_cols if c in filtered_display.columns]
    tbl = filtered_display[display_cols].sort_values(T["col_quotation"], ascending=False, na_position="last").reset_index(drop=True)
    for dc in [T["quote_date"], T["contract_date"], T["request_date"]]:
        if dc in tbl.columns:
            tbl[dc] = pd.to_datetime(tbl[dc], errors="coerce").dt.strftime('%Y-%m-%d').fillna("")
    # Proposal price as whole euros (display only) — e.g. 16,261
    if T["proposal_price"] in tbl.columns:
        tbl[T["proposal_price"]] = pd.to_numeric(tbl[T["proposal_price"]], errors="coerce").apply(
            lambda x: fmt_money(x) if pd.notna(x) else "")
    render_table(tbl, max_height=400)

    st.markdown("---")
    st.subheader(T["charts"])

    df_person = df[df["Salesperson"] == filter_person] if filter_person else df

    won_deals = df_person[df_person["SONUÇLANDIRMA DURUMU"] == "Satış kazanıldı"].copy()
    if not won_deals.empty:
        won_deals["_period"] = won_deals["_EFF_DATE"].dt.to_period("M").astype(str)
        won_deals["Month"] = won_deals["_period"].apply(lambda p: fmt_month(p, lang))
        monthly_revenue = won_deals.groupby(["_period", "Month", "Salesperson"])["TEKLİF TUTARI (EUR)"].sum().reset_index()
        monthly_revenue = monthly_revenue.sort_values("_period")
        sorted_months_rev = monthly_revenue["Month"].unique().tolist()
        monthly_revenue = monthly_revenue.drop(columns="_period")
        monthly_revenue = monthly_revenue.rename(columns={
            "Month": T["ax_month"],
            "TEKLİF TUTARI (EUR)": T["ax_revenue"],
            "Salesperson": T["ax_salesperson"],
        })
        # Whole euros on the revenue chart (display only)
        monthly_revenue[T["ax_revenue"]] = monthly_revenue[T["ax_revenue"]].round(0)
        fig1 = px.bar(
            monthly_revenue,
            x=T["ax_month"], y=T["ax_revenue"], color=T["ax_salesperson"],
            title=T["monthly_revenue"],
            category_orders={T["ax_month"]: sorted_months_rev},
        )
        fig1.update_layout(yaxis_tickformat=",.0f", separators=",.")  # Turkish-style dots
        fig1.update_traces(hovertemplate="%{y:,.0f} €")
        st.plotly_chart(fig1, use_container_width=True, config={"displayModeBar": True})
    else:
        st.info(T["no_won_deals"])

    df_chart = df_person.copy()
    df_chart["_period"] = df_chart["_EFF_DATE"].dt.to_period("M").astype(str)
    df_chart["Month"] = df_chart["_period"].apply(lambda p: fmt_month(p, lang))
    today = pd.Timestamp.today().normalize()
    df_chart = df_chart[df_chart["_EFF_DATE"] <= today]
    _total = df_chart.groupby(["_period", "Month"]).size().rename("total")
    _won = df_chart[df_chart["SONUÇLANDIRMA DURUMU"] == "Satış kazanıldı"].groupby(["_period", "Month"]).size().rename("won")
    monthly = pd.concat([_total, _won], axis=1).fillna(0).reset_index()
    monthly["conv"] = (monthly["won"] / monthly["total"] * 100).round(1)
    monthly = monthly.drop(columns=["total", "won"]).sort_values("_period")
    sorted_months_conv = monthly["Month"].unique().tolist()
    monthly = monthly.drop(columns="_period")
    monthly = monthly.rename(columns={"Month": T["ax_month"], "conv": T["ax_conversion"]})
    fig2 = px.line(
        monthly, x=T["ax_month"], y=T["ax_conversion"],
        title=T["monthly_conversion"],
        markers=True,
        category_orders={T["ax_month"]: sorted_months_conv},
    )
    st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": True})

    if not filtered.empty:
        status_counts = filtered["SONUÇLANDIRMA DURUMU"].value_counts().reset_index()
        status_counts.columns = [T["ax_status"], T["ax_count"]]
        fig3 = px.pie(
            status_counts, names=T["ax_status"], values=T["ax_count"],
            title=T["deal_status"]
        )
        st.plotly_chart(fig3, use_container_width=True, config={"displayModeBar": True})
    else:
        st.info(T["no_data"])