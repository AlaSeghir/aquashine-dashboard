import streamlit as st
import pandas as pd
from src.database import get_tenders_dataframe
from src.auth import can_see_all
from src.style import section_header, render_table

TRANSLATIONS = {
    "EN": {
        "title": "İhale Takip — Tender Tracking",
        "subtitle": "Public water & wastewater tenders found on EKAP",
        "denied": "This section is for management only.",
        "load_error": "Could not load tenders",
        "no_data": "No tenders found yet.",
        "total": "📋 Total Tenders",
        "mal": "📦 Goods (Mal)",
        "hizmet": "🔧 Services (Hizmet)",
        "provinces": "📍 Provinces",
        "f_province": "📍 Province",
        "f_type": "🏷️ Type",
        "f_keyword": "🔑 Keyword",
        "all": "All",
        "caption": "Updated daily from EKAP. Construction tenders excluded. Open tenders only — past deadlines are hidden.",
        "cols": {
            "ikn": "Tender No", "title": "Tender", "authority": "Authority",
            "province": "Province", "tender_type": "Type",
            "matched_keyword": "Keyword", "tender_datetime": "Tender Date",
        },
    },
    "TR": {
        "title": "İhale Takip Sistemi",
        "subtitle": "EKAP'ta bulunan su ve atıksu arıtma ihaleleri",
        "denied": "Bu bölüm sadece yöneticiler içindir.",
        "load_error": "İhaleler yüklenemedi",
        "no_data": "Henüz ihale bulunamadı.",
        "total": "📋 Toplam İhale",
        "mal": "📦 Mal Alımı",
        "hizmet": "🔧 Hizmet Alımı",
        "provinces": "📍 Farklı İl",
        "f_province": "📍 İl",
        "f_type": "🏷️ Tür",
        "f_keyword": "🔑 Anahtar Kelime",
        "all": "Tümü",
        "caption": "EKAP üzerinden her gün otomatik güncellenir. Yapım (inşaat) ihaleleri hariç. Sadece açık ihaleler gösterilir (süresi geçenler gizlenir).",
        "cols": {
            "ikn": "İhale No", "title": "İhale Adı", "authority": "Kurum",
            "province": "İl", "tender_type": "Tür",
            "matched_keyword": "Anahtar Kelime", "tender_datetime": "İhale Tarihi",
        },
    },
}


def show_tenders(role):
    # Management only — defense in depth (the nav option is already hidden for others).
    if not can_see_all(role):
        st.error("⛔ " + TRANSLATIONS["EN"]["denied"])
        return

    lang = st.radio("🌐 Language / Dil", ["EN", "TR"], horizontal=True)
    T = TRANSLATIONS[lang]

    section_header("📑", T["title"], T["subtitle"])

    try:
        df = get_tenders_dataframe()
    except Exception as e:
        st.error(f"{T['load_error']}: {e}")
        return

    # Hide closed tenders (deadline already passed) — they stay in the DB as a record.
    today = pd.Timestamp.now().normalize()
    _td = pd.to_datetime(df["tender_date"], errors="coerce")
    df = df[_td.isna() | (_td >= today)]

    if df.empty:
        st.info(T["no_data"])
        return

    n_mal = int(df["tender_type"].astype(str).str.contains("Mal", case=False, na=False).sum())
    n_hizmet = int(df["tender_type"].astype(str).str.contains("Hizmet", case=False, na=False).sum())
    n_prov = int(df["province"].dropna().nunique())

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(T["total"], len(df))
    c2.metric(T["mal"], n_mal)
    c3.metric(T["hizmet"], n_hizmet)
    c4.metric(T["provinces"], n_prov)
    st.caption(T["caption"])

    st.markdown("---")

    def _opts(col):
        return [T["all"]] + sorted(v for v in df[col].dropna().unique() if str(v).strip())

    f1, f2, f3 = st.columns(3)
    with f1:
        sel_prov = st.selectbox(T["f_province"], _opts("province"))
    with f2:
        sel_type = st.selectbox(T["f_type"], _opts("tender_type"))
    with f3:
        sel_kw = st.selectbox(T["f_keyword"], _opts("matched_keyword"))

    view = df
    if sel_prov != T["all"]:
        view = view[view["province"] == sel_prov]
    if sel_type != T["all"]:
        view = view[view["tender_type"] == sel_type]
    if sel_kw != T["all"]:
        view = view[view["matched_keyword"] == sel_kw]

    # Soonest-closing first (by tender date)
    if "tender_date" in view.columns:
        view = view.sort_values("tender_date", ascending=True, na_position="last")
    cols = ["ikn", "matched_keyword", "title", "tender_type", "authority", "province", "tender_datetime"]
    cols = [c for c in cols if c in view.columns]
    disp = view[cols].rename(columns=T["cols"]).reset_index(drop=True)
    render_table(disp, max_height=600)
