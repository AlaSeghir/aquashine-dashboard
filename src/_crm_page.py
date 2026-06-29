import streamlit as st
import pandas as pd
import datetime
from src.crm_form import (
    show_crm_form, STATUS_OPTIONS, JOB_STATUS_OPTIONS, CURRENCY_OPTIONS,
    SOURCE_OPTIONS, SALESPEOPLE, CATEGORY_OPTIONS, SECTOR_OPTIONS,
    REGION_OPTIONS, COUNTRY_OPTIONS, TRANSLATIONS as FORM_T,
)
from src.database import get_all_deals, get_overdue_deals, get_deal_by_id, update_deal
from src.loader import get_exchange_rates, convert_to_eur
from src.auth import can_see_all
from src.style import render_table, fmt_money

TRANSLATIONS = {
    "EN": {
        "title": "💧 Aquashine CRM",
        "new_deal": "➕ New Request",
        "all_deals": "📋 All Requests",
        "no_deals": "No requests yet. Add your first request!",
        "edit_deal": "✏️ Edit Request",
        "edit_select": "Select a request to edit",
        "edit_none": "— Select —",
        "edit_save": "💾 Save Changes",
        "edit_success": "✅ Request updated successfully.",
        "edit_error": "❌ Error updating request:",
        "filter_person": "Filter by salesperson",
        "all": "All",
        "search": "Search by client, requester or quotation number...",
        "overdue_title": "⚠️ Proposals Not Yet Sent",
        "overdue_subtitle": "These proposals have not been sent to the client yet and the deadline is today, tomorrow, or already past.",
        "overdue_cols": ["Quotation #", "Salesperson", "Client", "Requester", "Deadline", "Urgency", "Quote Status"],
        "col_names": {
            "id": "ID", "quotation_number": "Quotation #", "category": "Category",
            "salesperson": "Salesperson", "sector": "Sector", "region": "Region",
            "country": "Country",
            "request_date": "Request Date", "quote_date": "Quote Date", "contract_date": "Contract Date", "client_firm": "Client",
            "requester": "Requester", "phone": "Phone", "email": "Email",
            "source": "Source", "request_summary": "Offer Name", "job_status": "Job Status",
            "expected_close_date": "Expected Close", "quote_status": "Quote Status",
            "result_status": "Result Status", "sale_value": "Sale Value", "currency": "Currency",
            "sale_value_eur": "Value (EUR)", "cost_value": "Cost Value", "cost_value_eur": "Cost (EUR)",
            "file_location": "File", "notes": "Notes",
            "deadline_date": "Response Deadline",
        },
    },
    "TR": {
        "title": "💧 Aquashine CRM",
        "new_deal": "➕ Yeni Talep",
        "all_deals": "📋 Tüm Talepler",
        "no_deals": "Henüz talep yok. İlk talebinizi ekleyin!",
        "edit_deal": "✏️ Talep Düzenle",
        "edit_select": "Düzenlenecek talebi seçin",
        "edit_none": "— Seçin —",
        "edit_save": "💾 Değişiklikleri Kaydet",
        "edit_success": "✅ Talep başarıyla güncellendi.",
        "edit_error": "❌ Talep güncellenirken hata:",
        "filter_person": "Satış temsilcisine göre filtrele",
        "all": "Tümü",
        "search": "Firma, talep eden veya teklif numarasına göre ara...",
        "overdue_title": "⚠️ Henüz Gönderilmemiş Teklifler",
        "overdue_subtitle": "Bu teklifler müşteriye henüz gönderilmedi ve son tarih bugün, yarın veya geçmiş durumda.",
        "overdue_cols": ["Teklif No", "Satış Temsilcisi", "Firma", "Talep Eden", "Son Tarih", "Aciliyet", "Teklif Durumu"],
        "col_names": {
            "id": "ID", "quotation_number": "Teklif No", "category": "Kategori",
            "salesperson": "Satış Temsilcisi", "sector": "Sektör", "region": "Bölge",
            "country": "Ülke",
            "request_date": "Talep Tarihi", "quote_date": "Teklif Tarihi", "contract_date": "Sözleşme Tarihi", "client_firm": "Firma",
            "requester": "Talep Eden", "phone": "Telefon", "email": "E-posta",
            "source": "Kaynak", "request_summary": "Teklif Adı", "job_status": "İş Durumu",
            "expected_close_date": "Tahmini Kapanış", "quote_status": "Teklif Durumu",
            "result_status": "Sonuç Durumu", "sale_value": "Satış Değeri", "currency": "Para Birimi",
            "sale_value_eur": "Değer (EUR)", "cost_value": "Maliyet Değeri", "cost_value_eur": "Maliyet (EUR)",
            "file_location": "Dosya", "notes": "Notlar",
            "deadline_date": "Yanıt Son Tarihi",
        },
    }
}

def _fmt_days(days, lang):
    if days < 0:
        return f"{'Due tomorrow' if days == -1 else f'Due in {abs(days)} days'}" if lang == "EN" else f"{'Yarın son' if days == -1 else f'{abs(days)} gün kaldı'}"
    if days == 0:
        return "Due today" if lang == "EN" else "Bugün son"
    return f"{days} day{'s' if days != 1 else ''} overdue" if lang == "EN" else f"{days} gün gecikti"

def _show_overdue_alerts(role, full_name, T, lang="EN"):
    try:
        overdue = get_overdue_deals(role, full_name)
    except Exception:
        return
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

def _to_date(v):
    """Coerce a DB date/datetime/None value into a datetime.date or None."""
    if v is None or (isinstance(v, float) and pd.isna(v)) or pd.isna(v):
        return None
    if isinstance(v, datetime.datetime):
        return v.date()
    if isinstance(v, datetime.date):
        return v
    try:
        return pd.to_datetime(v).date()
    except Exception:
        return None


def _idx(options, value, default=0):
    """Return the index of value in options, or default if not found."""
    try:
        return options.index(value)
    except (ValueError, AttributeError):
        return default


def _opts_with_current(base_options, current):
    """Return (options, index) so the deal's current value is always selectable,
    even if it isn't one of the standard options (prevents silent overwrite)."""
    current = current if (current is not None and str(current).strip() and not pd.isna(current)) else None
    if current is None:
        return base_options, 0
    if current in base_options:
        return base_options, base_options.index(current)
    opts = [current] + list(base_options)
    return opts, 0


# DB stores normalized currency codes; the form uses display labels
_CUR_DB_TO_FORM = {"EUR": "EURO", "USD": "USD", "TRY": "TRY"}


def _show_edit_form(role, full_name, T, lang):
    FT = FORM_T[lang]
    st.subheader(T["edit_deal"])

    df = get_all_deals()
    if not can_see_all(role):
        df = df[df["salesperson"] == full_name]

    if df.empty:
        st.info(T["no_deals"])
        return

    # Build a readable label for each deal: "Quotation # — Client — Requester (Salesperson)"
    def _txt(v, fallback="—"):
        if v is None or pd.isna(v) or not str(v).strip():
            return fallback
        return str(v).strip()

    df = df.sort_values("id", ascending=False).reset_index(drop=True)
    label_to_id = {}
    labels = [T["edit_none"]]
    for _, r in df.iterrows():
        qn = _txt(r.get("quotation_number"))
        client = _txt(r.get("client_firm"))
        requester = _txt(r.get("requester"))
        lbl = f"{qn} — {client} — {requester} ({_txt(r.get('salesperson'), '')})"
        # Guard against duplicate labels by appending the id
        if lbl in label_to_id:
            lbl = f"{lbl} [#{r['id']}]"
        label_to_id[lbl] = int(r["id"])
        labels.append(lbl)

    selected_label = st.selectbox(T["edit_select"], labels)
    if selected_label == T["edit_none"]:
        return

    deal_id = label_to_id[selected_label]
    deal = get_deal_by_id(deal_id)
    if deal is None:
        st.error(T["edit_error"])
        return

    cur_form = _CUR_DB_TO_FORM.get(str(deal.get("currency") or "").upper(), "EURO")

    with st.form(f"edit_form_{deal_id}"):
        col1, col2 = st.columns(2)

        with col1:
            # The deal stays with its original owner — editing never reassigns it.
            salesperson = deal.get("salesperson")
            st.info(f"{FT['adding_for']} **{salesperson}**")

            quotation_number = st.text_input(
                FT["quotation_number"], value=deal.get("quotation_number") or "", max_chars=50)
            cat_current = deal.get("category")
            if cat_current is None or pd.isna(cat_current) or not str(cat_current).strip():
                cat_opts, cat_i = ["—"] + CATEGORY_OPTIONS, 0
            else:
                cat_opts, cat_i = _opts_with_current(CATEGORY_OPTIONS, str(cat_current).strip())
            category = st.selectbox(FT["category"], cat_opts, index=cat_i)
            category_other = st.text_input(FT["category_other"], max_chars=50)
            request_date = st.date_input(FT["request_date"], value=_to_date(deal.get("request_date")))
            deadline_date = st.date_input(FT["deadline_date"], value=_to_date(deal.get("deadline_date")))
            client_firm = st.text_input(FT["client_firm"], value=deal.get("client_firm") or "", max_chars=200)
            sec_current = deal.get("sector")
            if sec_current is None or pd.isna(sec_current) or not str(sec_current).strip():
                sec_opts, sec_i = ["—"] + SECTOR_OPTIONS, 0
            else:
                sec_opts, sec_i = _opts_with_current(SECTOR_OPTIONS, str(sec_current).strip())
            sector = st.selectbox(FT["sector"], sec_opts, index=sec_i)
            reg_current = deal.get("region")
            if reg_current is None or pd.isna(reg_current) or not str(reg_current).strip():
                reg_opts, reg_i = ["—"] + REGION_OPTIONS, 0
            else:
                reg_opts, reg_i = _opts_with_current(REGION_OPTIONS, str(reg_current).strip())
            region = st.selectbox(FT["region"], reg_opts, index=reg_i)
            country_opts, country_i = _opts_with_current(COUNTRY_OPTIONS, deal.get("country"))
            country = st.selectbox(FT["country"], country_opts, index=country_i)
            requester = st.text_input(FT["requester"], value=deal.get("requester") or "", max_chars=100)
            phone = st.text_input(FT["phone"], value=deal.get("phone") or "", max_chars=30)
            email = st.text_input(FT["email"], value=deal.get("email") or "", max_chars=150)
            source_opts, source_i = _opts_with_current(SOURCE_OPTIONS, deal.get("source"))
            source = st.selectbox(FT["source"], source_opts, index=source_i)

        with col2:
            request_summary = st.text_area(FT["request_summary"], value=deal.get("request_summary") or "", max_chars=1000)
            job_opts, job_i = _opts_with_current(JOB_STATUS_OPTIONS, deal.get("job_status"))
            job_status = st.selectbox(FT["job_status"], job_opts, index=job_i)
            expected_close_date = st.date_input(FT["expected_close_date"], value=_to_date(deal.get("expected_close_date")))
            qs_opts, qs_i = _opts_with_current(["Teklif verildi", "Teklif verilmedi"], deal.get("quote_status"))
            quote_status = st.selectbox(FT["quote_status"], qs_opts, index=qs_i)
            quote_date = st.date_input(FT["quote_date"], value=_to_date(deal.get("quote_date")))
            st.caption(FT["quote_date_hint"])
            rs_opts, rs_i = _opts_with_current(STATUS_OPTIONS, deal.get("result_status"))
            result_status = st.selectbox(FT["result_status"], rs_opts, index=rs_i)
            contract_date = st.date_input(FT["contract_date"], value=_to_date(deal.get("contract_date")))
            st.caption(FT["contract_date_hint"])
            _cost_prefill = deal.get("cost_value")
            if _cost_prefill is None or pd.isna(_cost_prefill):
                _cost_prefill = deal.get("cost_value_eur")  # legacy rows saved in EUR only
            cost_value = st.number_input(FT["cost_value"], min_value=0.0, step=100.0, value=float(_cost_prefill or 0.0))
            sale_value = st.number_input(FT["sale_value"], min_value=0.0, step=100.0, value=float(deal.get("sale_value") or 0.0))
            currency = st.selectbox(FT["currency"], CURRENCY_OPTIONS, index=_idx(CURRENCY_OPTIONS, cur_form))
            file_location = st.text_input(FT["file_location"], value=deal.get("file_location") or "", max_chars=500)
            notes = st.text_area(FT["notes"], value=deal.get("notes") or "", max_chars=2000)

        submitted = st.form_submit_button(T["edit_save"])

        if submitted:
            if not client_firm or not requester or not quotation_number.strip():
                st.error(FT["error_required"])
                return

            # Proposal not sent → there must be NO quote date
            if quote_status == "Teklif verilmedi" and quote_date is not None:
                st.error(FT["error_quote_date_conflict"])
                return
            # Proposal sent → a quote date is required
            if quote_status == "Teklif verildi" and quote_date is None:
                st.error(FT["error_quote_date_required"])
                return

            # "Diğer" (Other) → use the typed category instead
            if category == "Diğer":
                if not category_other.strip():
                    st.error(FT["error_category_other"])
                    return
                category_final = category_other.strip()
            else:
                category_final = None if category == "—" else category

            updates = {
                "quotation_number": quotation_number.strip(),
                "category": category_final,
                "salesperson": salesperson,
                "request_date": request_date,
                "quote_date": quote_date,
                "contract_date": contract_date,
                "client_firm": client_firm,
                "sector": None if sector == "—" else sector,
                "region": None if region == "—" else region,
                "country": country if (region == "Yurt Dışı" and country != "—") else None,
                "requester": requester,
                "phone": phone,
                "email": email,
                "source": source,
                "request_summary": request_summary,
                "job_status": job_status,
                "expected_close_date": expected_close_date,
                "deadline_date": deadline_date,
                "quote_status": quote_status,
                "result_status": result_status,
                "sale_value": sale_value,
                "currency": currency,
                "cost_value": cost_value,
                # cost shares the deal's currency; convert to EUR like the sale
                "cost_value_eur": convert_to_eur(cost_value, currency, get_exchange_rates()),
                "file_location": file_location,
                "notes": notes,
            }

            try:
                update_deal(deal_id, updates)
            except Exception as e:
                st.error(f"{T['edit_error']} {e}")
                return

            st.success(T["edit_success"])


def show_crm(role, full_name):
    lang = st.radio("🌐 Language / Dil", ["EN", "TR"], horizontal=True)
    T = TRANSLATIONS[lang]

    st.title(T["title"])
    _show_overdue_alerts(role, full_name, T, lang)

    tab1, tab2, tab3 = st.tabs([T["new_deal"], T["all_deals"], T["edit_deal"]])

    with tab1:
        show_crm_form(role=role, full_name=full_name, lang=lang)

    with tab3:
        _show_edit_form(role, full_name, T, lang)

    with tab2:
        st.subheader(T["all_deals"])
        df = get_all_deals()

        if not can_see_all(role):
            df = df[df["salesperson"] == full_name]

        if df.empty:
            st.info(T["no_deals"])
        else:
            f1, f2 = st.columns([1, 2])
            with f1:
                if can_see_all(role):
                    persons = [T["all"]] + sorted(df["salesperson"].dropna().unique().tolist())
                    sel_person = st.selectbox(T["filter_person"], persons)
                    if sel_person != T["all"]:
                        df = df[df["salesperson"] == sel_person]
            with f2:
                search = st.text_input(T["search"], "")
                if search.strip():
                    import re
                    def _fold(s):
                        s = re.sub(r'\s+', ' ', str(s)).strip().upper()
                        for a, b in [('İ','I'),('Ş','S'),('Ğ','G'),('Ü','U'),('Ö','O'),('Ç','C'),('ı','I'),('ş','S'),('ğ','G'),('ü','U'),('ö','O'),('ç','C')]:
                            s = s.replace(a, b)
                        return s
                    q = _fold(search)
                    mask = (
                        df["client_firm"].fillna("").apply(_fold).str.contains(q, regex=False) |
                        df["requester"].fillna("").apply(_fold).str.contains(q, regex=False) |
                        df["quotation_number"].fillna("").apply(_fold).str.contains(q, regex=False)
                    )
                    df = df[mask]

            df = df.copy()
            # Newest first by quotation number (e.g. T-CK26072 above T-CK26071)
            df = df.sort_values("quotation_number", ascending=False, na_position="last")
            # Show amounts AS ENTERED (the deal's own currency) + Currency. The EUR
            # conversions live on the dashboard, hidden here to avoid clutter.
            # Older rows have only the EUR cost, so fall back to it for Cost Value.
            if "cost_value" in df.columns and "cost_value_eur" in df.columns:
                df["cost_value"] = df["cost_value"].where(df["cost_value"].notna(), df["cost_value_eur"])
            df = df.drop(columns=[c for c in ("sale_value_eur", "cost_value_eur") if c in df.columns])
            # Put Cost Value right after Sale Value / Currency
            if "cost_value" in df.columns and "currency" in df.columns:
                cols = [c for c in df.columns if c != "cost_value"]
                cols.insert(cols.index("currency") + 1, "cost_value")
                df = df[cols]
            # Money columns in the manager's whole-number style (display only)
            for _c in ("sale_value", "cost_value"):
                if _c in df.columns:
                    df[_c] = pd.to_numeric(df[_c], errors="coerce").apply(
                        lambda x: fmt_money(x) if pd.notna(x) else "")
            df_display = df.rename(columns=T["col_names"]).reset_index(drop=True)
            render_table(df_display, max_height=450)