import streamlit as st
import pandas as pd
import plotly.express as px
from src.loader import load_data
from src.kpis import clean_data, calculate_kpis, filter_by_period
from src.database import get_deals_as_dataframe
from src.auth import show_login, get_user_role, get_salesperson_name, can_see_all, logout

st.set_page_config(page_title="Aquashine Sales Dashboard", layout="wide")

# ── Authentication ────────────────────────────────────────
if not st.session_state.get("authenticated"):
    show_login()
    st.stop()

username = st.session_state.get("username")
role = get_user_role(username)
full_name = get_salesperson_name(username)

if st.sidebar.button("🚪 Logout"):
    logout()

st.sidebar.write(f"👤 **{full_name}**")
st.sidebar.write(f"🔑 Role: **{role}**")

# ── Language Toggle ───────────────────────────────────────
TRANSLATIONS = {
    "EN": {
        "title": "💧 Aquashine Sales Performance Dashboard",
        "salesperson": "👤 Salesperson",
        "time_period": "📅 Time Period",
        "all": "All",
        "periods": ["Daily", "Weekly", "Monthly", "Quarterly", "Yearly"],
        "kpis_title": "📊 KPIs",
        "total_leads": "🎯 Total Leads",
        "won_deals": "✅ Won Deals",
        "conversion_rate": "📈 Conversion Rate",
        "revenue": "💶 Revenue",
        "avg_sale": "💰 Avg Sale",
        "margin": "📉 Margin %",
        "profit": "💵 Profit",
        "pending": "⏳ Pending cost data",
        "deal_breakdown": "📋 Deal Breakdown",
        "charts": "📈 Charts",
        "monthly_revenue": "Monthly Revenue by Salesperson (€)",
        "monthly_conversion": "Monthly Conversion Rate (%)",
        "deal_status": "Deal Status Breakdown",
        "no_won_deals": "No won deals to display revenue chart.",
        "no_data": "No data available for the selected period.",
        "proposal_price": "Proposal Price (EUR)",
        "proposal_unit": "Proposal Price Unit",
        "col_date": "İSTEM TARİHİ",
        "col_firm": "FİRMA",
        "col_requester": "TEKLİF İSTEYEN",
        "col_status": "SONUÇLANDIRMA DURUMU",
        "data_source": "📦 Data Source",
    },
    "TR": {
        "title": "💧 Aquashine Satış Performans Paneli",
        "salesperson": "👤 Satış Temsilcisi",
        "time_period": "📅 Zaman Periyodu",
        "all": "Tümü",
        "periods": ["Günlük", "Haftalık", "Aylık", "Çeyreklik", "Yıllık"],
        "kpis_title": "📊 KPI'lar",
        "total_leads": "🎯 Toplam Talep",
        "won_deals": "✅ Kazanılan Satışlar",
        "conversion_rate": "📈 Dönüşüm Oranı",
        "revenue": "💶 Gelir",
        "avg_sale": "💰 Ortalama Satış",
        "margin": "📉 Marj %",
        "profit": "💵 Kâr",
        "pending": "⏳ Maliyet verisi bekleniyor",
        "deal_breakdown": "📋 Satış Detayları",
        "charts": "📈 Grafikler",
        "monthly_revenue": "Satış Temsilcisine Göre Aylık Gelir (€)",
        "monthly_conversion": "Aylık Dönüşüm Oranı (%)",
        "deal_status": "Satış Durumu Dağılımı",
        "no_won_deals": "Gelir grafiği için kazanılmış satış bulunamadı.",
        "no_data": "Seçilen dönem için veri bulunamadı.",
        "proposal_price": "Teklif Fiyatı (EUR)",
        "proposal_unit": "Para Birimi",
        "col_date": "İSTEM TARİHİ",
        "col_firm": "FİRMA",
        "col_requester": "TEKLİF İSTEYEN",
        "col_status": "SONUÇLANDIRMA DURUMU",
        "data_source": "📦 Veri Kaynağı",
    }
}

PERIOD_MAP_TR = {
    "Günlük": "Daily",
    "Haftalık": "Weekly",
    "Aylık": "Monthly",
    "Çeyreklik": "Quarterly",
    "Yıllık": "Yearly",
}

# ── Top Controls ──────────────────────────────────────────
top1, top2 = st.columns(2)
with top1:
    lang = st.radio("🌐 Language / Dil", ["EN", "TR"], horizontal=True)
with top2:
    data_source = st.radio(
        "📦 Data Source",
        ["📊 Excel (OneDrive)", "🗄️ Database (PostgreSQL)"],
        horizontal=True
    )

T = TRANSLATIONS[lang]
st.title(T["title"])

# ── Load Data ─────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_excel_data():
    df = load_data()
    return clean_data(df)

@st.cache_data(ttl=60)
def get_db_data():
    df = get_deals_as_dataframe()
    return clean_data(df)

if data_source == "📊 Excel (OneDrive)":
    df = get_excel_data()
    st.caption("📊 Reading from OneDrive Excel files")
else:
    df = get_db_data()
    st.caption("🗄️ Reading from PostgreSQL database")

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
filter_person = None if selected_person == T["all"] else selected_person

filtered = filter_by_period(df, period)
if filter_person:
    filtered = filtered[filtered["Salesperson"] == filter_person]

kpis = calculate_kpis(filtered)

st.markdown("---")
st.subheader(f"{T['kpis_title']} — {period_label} {'(' + selected_person + ')' if selected_person != T['all'] else '(' + T['all'] + ')'}")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric(T["total_leads"], kpis["Total Leads"])
c2.metric(T["won_deals"], kpis["Won Deals"])
c3.metric(T["conversion_rate"], f"{kpis['Conversion Rate']}%")
c4.metric(T["revenue"], f"€{kpis['Revenue (€)']:,.2f}")
c5.metric(T["avg_sale"], f"€{kpis['Avg Sale (€)']:,.2f}")

st.markdown("---")
c6, c7 = st.columns(2)
c6.metric(T["margin"], T["pending"])
c7.metric(T["profit"], T["pending"])

st.markdown("---")
st.subheader(T["deal_breakdown"])

filtered_display = filtered.rename(columns={
    "TEKLİF TUTARI (EUR)": T["proposal_price"],
    "PARA BİRİMİ": T["proposal_unit"],
})

display_cols = ["İSTEM TARİHİ", "FİRMA", "TEKLİF İSTEYEN", "SONUÇLANDIRMA DURUMU", T["proposal_price"], T["proposal_unit"], "Salesperson"]
display_cols = [c for c in display_cols if c in filtered_display.columns]
st.dataframe(
    filtered_display[display_cols].sort_values("İSTEM TARİHİ", ascending=False),
    use_container_width=True
)

# ── Charts ────────────────────────────────────────────────
st.markdown("---")
st.subheader(T["charts"])

# Chart 1: Monthly Revenue by Salesperson
won_deals = df[df["SONUÇLANDIRMA DURUMU"] == "Satış kazanıldı"].copy()
if not won_deals.empty:
    won_deals["Month"] = won_deals["İSTEM TARİHİ"].dt.to_period("M").astype(str)
    monthly_revenue = won_deals.groupby(["Month", "Salesperson"])["TEKLİF TUTARI (EUR)"].sum().reset_index()
    fig1 = px.bar(
        monthly_revenue, x="Month", y="TEKLİF TUTARI (EUR)", color="Salesperson",
        title=T["monthly_revenue"],
        labels={"TEKLİF TUTARI (EUR)": "Revenue (€)", "Month": "Month"}
    )
    st.plotly_chart(fig1, use_container_width=True)
else:
    st.info(T["no_won_deals"])

# Chart 2: Monthly Conversion Rate
df_chart = df.copy()
df_chart["Month"] = df_chart["İSTEM TARİHİ"].dt.to_period("M").astype(str)
monthly = df_chart.groupby("Month").apply(
    lambda x: pd.Series({
        "Conversion Rate (%)": round(
            len(x[x["SONUÇLANDIRMA DURUMU"] == "Satış kazanıldı"]) / len(x) * 100, 1
        )
    })
).reset_index()
fig2 = px.line(
    monthly, x="Month", y="Conversion Rate (%)",
    title=T["monthly_conversion"],
    markers=True
)
st.plotly_chart(fig2, use_container_width=True)

# Chart 3: Deal Status Breakdown
if not filtered.empty:
    status_counts = filtered["SONUÇLANDIRMA DURUMU"].value_counts().reset_index()
    status_counts.columns = ["Status", "Count"]
    fig3 = px.pie(
        status_counts, names="Status", values="Count",
        title=T["deal_status"]
    )
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info(T["no_data"])