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
from src.auth import can_see_all, filter_visible_deals
from src.style import render_table, fmt_money, _STATUS_COLORS

TRANSLATIONS = {
    "EN": {
        "title": "💧 Aquashine CRM",
        "new_deal": "➕ New Request",
        "all_deals": "📋 All Requests",
        "no_deals": "No requests yet. Add your first request!",
        "edit_deal": "✏️ Edit Request",
        "edit_select": "Select a request to edit",
        "edit_none": "— Select —",
        "edit_col": "Edit",
        "edit_btn": "✏️ Edit",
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
        "edit_col": "Düzenle",
        "edit_btn": "✏️ Düzenle",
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
    df = filter_visible_deals(df, role, full_name)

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
    # No sentinel option: the picker shows a greyed placeholder (index=None) until
    # a real deal is chosen, so "— Select —" doesn't sit in the box by default.
    # (None is the "no selection" value — language-independent, so an EN/TR switch
    # can't desync it either.)
    labels = []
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

    # If the "Edit this deal" button in All Requests set a jump target, pre-select
    # that deal here — before the selectbox is created — so we land straight on it.
    _jump_id = st.session_state.pop("ef_jump_id", None)
    if _jump_id is not None:
        for _lbl, _id in label_to_id.items():
            if _id == _jump_id:
                st.session_state["ef_select"] = _lbl
                st.session_state["ef_deal_id"] = _jump_id
                break

    selected_label = st.selectbox(
        T["edit_select"], labels, index=None,
        placeholder=T["edit_none"], key="ef_select")
    # Resolve the picked deal defensively. Repeated language switches can corrupt
    # a selectbox's value in the browser (it can come back as the *displayed*
    # label instead of the option value), so never index label_to_id directly —
    # that's what raised KeyError: '— Select —'. Remember the chosen id in our own
    # var so a desync neither crashes nor loses the selection.
    picked_id = label_to_id.get(selected_label)
    if picked_id is not None:
        st.session_state["ef_deal_id"] = picked_id        # a real deal was chosen
    elif selected_label is None:
        st.session_state.pop("ef_deal_id", None)           # placeholder = no selection
    # any other value = a browser desync artifact → keep the last good selection
    deal_id = st.session_state.get("ef_deal_id")
    if deal_id is None:
        return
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

            # Keys are scoped to this deal_id so the labels changing on a language
            # switch don't reset the fields (Streamlit keeps a widget's value by its
            # key). Same deal + EN/TR switch keeps the keys → edits persist;
            # selecting a different deal uses new keys → fields reload from it.
            quotation_number = st.text_input(
                FT["quotation_number"], value=deal.get("quotation_number") or "", max_chars=50,
                key=f"ef_quotation_{deal_id}")
            cat_current = deal.get("category")
            if cat_current is None or pd.isna(cat_current) or not str(cat_current).strip():
                cat_opts, cat_i = ["—"] + CATEGORY_OPTIONS, 0
            else:
                cat_opts, cat_i = _opts_with_current(CATEGORY_OPTIONS, str(cat_current).strip())
            category = st.selectbox(FT["category"], cat_opts, index=cat_i, key=f"ef_category_{deal_id}")
            category_other = st.text_input(FT["category_other"], max_chars=50, key=f"ef_category_other_{deal_id}")
            request_date = st.date_input(FT["request_date"], value=_to_date(deal.get("request_date")), key=f"ef_request_date_{deal_id}")
            deadline_date = st.date_input(FT["deadline_date"], value=_to_date(deal.get("deadline_date")), key=f"ef_deadline_date_{deal_id}")
            client_firm = st.text_input(FT["client_firm"], value=deal.get("client_firm") or "", max_chars=200, key=f"ef_client_firm_{deal_id}")
            sec_current = deal.get("sector")
            if sec_current is None or pd.isna(sec_current) or not str(sec_current).strip():
                sec_opts, sec_i = ["—"] + SECTOR_OPTIONS, 0
            else:
                sec_opts, sec_i = _opts_with_current(SECTOR_OPTIONS, str(sec_current).strip())
            sector = st.selectbox(FT["sector"], sec_opts, index=sec_i, key=f"ef_sector_{deal_id}")
            reg_current = deal.get("region")
            if reg_current is None or pd.isna(reg_current) or not str(reg_current).strip():
                reg_opts, reg_i = ["—"] + REGION_OPTIONS, 0
            else:
                reg_opts, reg_i = _opts_with_current(REGION_OPTIONS, str(reg_current).strip())
            region = st.selectbox(FT["region"], reg_opts, index=reg_i, key=f"ef_region_{deal_id}")
            country_opts, country_i = _opts_with_current(COUNTRY_OPTIONS, deal.get("country"))
            country = st.selectbox(FT["country"], country_opts, index=country_i, key=f"ef_country_{deal_id}")
            requester = st.text_input(FT["requester"], value=deal.get("requester") or "", max_chars=100, key=f"ef_requester_{deal_id}")
            phone = st.text_input(FT["phone"], value=deal.get("phone") or "", max_chars=30, key=f"ef_phone_{deal_id}")
            email = st.text_input(FT["email"], value=deal.get("email") or "", max_chars=150, key=f"ef_email_{deal_id}")
            source_opts, source_i = _opts_with_current(SOURCE_OPTIONS, deal.get("source"))
            source = st.selectbox(FT["source"], source_opts, index=source_i, key=f"ef_source_{deal_id}")

        with col2:
            request_summary = st.text_area(FT["request_summary"], value=deal.get("request_summary") or "", max_chars=1000, key=f"ef_request_summary_{deal_id}")
            job_opts, job_i = _opts_with_current(JOB_STATUS_OPTIONS, deal.get("job_status"))
            job_status = st.selectbox(FT["job_status"], job_opts, index=job_i, key=f"ef_job_status_{deal_id}")
            expected_close_date = st.date_input(FT["expected_close_date"], value=_to_date(deal.get("expected_close_date")), key=f"ef_expected_close_date_{deal_id}")
            qs_opts, qs_i = _opts_with_current(["Teklif verildi", "Teklif verilmedi"], deal.get("quote_status"))
            quote_status = st.selectbox(FT["quote_status"], qs_opts, index=qs_i, key=f"ef_quote_status_{deal_id}")
            quote_date = st.date_input(FT["quote_date"], value=_to_date(deal.get("quote_date")), key=f"ef_quote_date_{deal_id}")
            st.caption(FT["quote_date_hint"])
            rs_opts, rs_i = _opts_with_current(STATUS_OPTIONS, deal.get("result_status"))
            result_status = st.selectbox(FT["result_status"], rs_opts, index=rs_i, key=f"ef_result_status_{deal_id}")
            contract_date = st.date_input(FT["contract_date"], value=_to_date(deal.get("contract_date")), key=f"ef_contract_date_{deal_id}")
            st.caption(FT["contract_date_hint"])
            _cost_prefill = deal.get("cost_value")
            if _cost_prefill is None or pd.isna(_cost_prefill):
                _cost_prefill = deal.get("cost_value_eur")  # legacy rows saved in EUR only
            cost_value = st.number_input(FT["cost_value"], min_value=0.0, step=100.0, value=float(_cost_prefill or 0.0), key=f"ef_cost_value_{deal_id}")
            sale_value = st.number_input(FT["sale_value"], min_value=0.0, step=100.0, value=float(deal.get("sale_value") or 0.0), key=f"ef_sale_value_{deal_id}")
            currency = st.selectbox(FT["currency"], CURRENCY_OPTIONS, index=_idx(CURRENCY_OPTIONS, cur_form), key=f"ef_currency_{deal_id}")
            file_location = st.text_input(FT["file_location"], value=deal.get("file_location") or "", max_chars=500, key=f"ef_file_location_{deal_id}")
            notes = st.text_area(FT["notes"], value=deal.get("notes") or "", max_chars=2000, key=f"ef_notes_{deal_id}")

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

    # Section nav. st.tabs — and even a keyed radio — lose the active section on a
    # *repeated* language switch: the browser reconciles the widget away when its
    # labels change. Buttons hold no selection state of their own, so we keep the
    # active section in our own session_state var, which a language switch can't
    # touch. Labels translate; the value (new/all/edit) stays stable.
    if "crm_active_section" not in st.session_state:
        st.session_state["crm_active_section"] = "new"
    _nav = [("new", T["new_deal"]), ("all", T["all_deals"]), ("edit", T["edit_deal"])]
    for _col, (_val, _label) in zip(st.columns(len(_nav)), _nav):
        with _col:
            if st.button(_label, key=f"crm_nav_{_val}", use_container_width=True,
                         type="primary" if st.session_state["crm_active_section"] == _val else "secondary"):
                st.session_state["crm_active_section"] = _val
                st.rerun()
    section = st.session_state["crm_active_section"]

    if section == "new":
        show_crm_form(role=role, full_name=full_name, lang=lang)

    elif section == "edit":
        _show_edit_form(role, full_name, T, lang)

    elif section == "all":
        st.subheader(T["all_deals"])
        df = get_all_deals()
        df = filter_visible_deals(df, role, full_name)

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
            # Same styled table as before (fixed column order) but with a per-row
            # ✏️ Edit button on the right. Each button is a link carrying
            # ?edit_deal=<id>; app.py routes that straight to the Edit section with
            # the deal loaded. (HTML tables can't host real Streamlit buttons, so a
            # query-param link is how we get a working action on each row.)
            import html as _html
            _order = ["id", "quotation_number", "salesperson", "request_date", "quote_date",
                      "contract_date", "client_firm", "requester", "phone", "email", "source",
                      "request_summary", "job_status", "expected_close_date", "quote_status",
                      "result_status", "sale_value", "currency", "cost_value", "file_location",
                      "notes", "deadline_date", "category", "sector", "region", "country"]
            _cols = [c for c in _order if c in df.columns]
            _ids = df["id"].tolist()
            _vw = df[_cols].copy()
            for _dc in ("request_date", "quote_date", "contract_date", "expected_close_date", "deadline_date"):
                if _dc in _vw.columns:
                    _vw[_dc] = pd.to_datetime(_vw[_dc], errors="coerce").dt.strftime("%Y-%m-%d")

            # Per-column max width: text-heavy columns may grow a bit; everything
            # else stays compact. Cells WRAP (no nowrap) so short values keep their
            # column narrow and only long phrases get taller — not wider forever.
            _W = {"id": 55, "quotation_number": 115, "salesperson": 120,
                  "request_date": 115, "quote_date": 115, "contract_date": 115,
                  "client_firm": 165, "requester": 130, "phone": 145, "email": 165,
                  "source": 95, "request_summary": 240, "job_status": 110,
                  "expected_close_date": 115, "quote_status": 120, "result_status": 200,
                  "sale_value": 100, "currency": 95, "cost_value": 100,
                  "file_location": 210, "notes": 240, "deadline_date": 115,
                  "category": 150, "sector": 130, "region": 100, "country": 110}
            _edit_w = 92
            _total = sum(_W.get(c, 130) for c in _cols) + _edit_w
            _colgroup = "".join(f'<col style="width:{_W.get(c, 130)}px">' for c in _cols)
            _colgroup += f'<col style="width:{_edit_w}px">'

            _hcell = ("background:#003566;color:#fff;padding:10px 14px;font-size:13px;"
                      "font-weight:600;text-align:left;vertical-align:middle;line-height:1.25;"
                      "word-break:normal;overflow-wrap:normal;position:sticky;top:0;z-index:2;")
            _hdr = "".join(f'<th style="{_hcell}">{_html.escape(str(T["col_names"].get(c, c)))}</th>'
                           for c in _cols)
            # Edit header sits in the top-right corner above everything (z-index 3).
            _hdr += ('<th style="background:#013a73;color:#fff;padding:10px;font-size:13px;'
                     'font-weight:600;text-align:center;vertical-align:middle;position:sticky;top:0;'
                     'right:0;z-index:3;box-shadow:-5px 0 7px -4px rgba(0,0,0,0.22);">'
                     f'{_html.escape(T["edit_col"])}</th>')

            _body = ""
            for _i in range(len(_vw)):
                _bg = "#ffffff" if _i % 2 == 0 else "#F0F7FF"
                _cells = ""
                for _v in _vw.iloc[_i]:
                    _t = str(_v) if _v is not None and str(_v) not in ("nan", "None", "NaT") else ""
                    _c = _STATUS_COLORS.get(_t.strip().lower())
                    _stl = f"color:{_c};font-weight:700;" if _c else "color:#001D3D;"
                    _cells += (f'<td style="padding:9px 14px;font-size:13px;{_stl}'
                               f'border-bottom:1px solid #E8F4FD;white-space:normal;line-height:1.35;'
                               f'overflow-wrap:break-word;word-break:normal;vertical-align:top;">'
                               f'{_html.escape(_t)}</td>')
                _did = int(_ids[_i])
                # Edit cell is sticky-right but BELOW the header (z-index 1) so it
                # scrolls under the title row instead of floating over it.
                _cells += (
                    f'<td style="padding:8px;border-bottom:1px solid #E8F4FD;text-align:center;'
                    f'vertical-align:middle;background:{_bg};position:sticky;right:0;z-index:1;'
                    f'box-shadow:-5px 0 7px -4px rgba(0,0,0,0.10);">'
                    f'<a href="?edit_deal={_did}" target="_self" '
                    f'style="display:inline-block;padding:5px 14px;background:#0077B6;color:#fff;'
                    f'border-radius:6px;text-decoration:none;font-weight:600;font-size:13px;white-space:nowrap;">'
                    f'{_html.escape(T["edit_btn"])}</a></td>')
                _body += f'<tr style="background:{_bg};">{_cells}</tr>'

            st.markdown(
                # transform:translateZ(0) puts the scroll area on its own GPU layer
                # (like the old iframe table did), so it's rasterised once and just
                # slid — that stops the 1px borders from shimmering on Windows
                # display-scaling while scrolling sideways.
                '<div style="max-height:520px;overflow:auto;border-radius:10px;border:1px solid #D6EAF8;'
                'transform:translateZ(0);backface-visibility:hidden;">'
                f'<table style="table-layout:fixed;width:{_total}px;border-collapse:separate;'
                'border-spacing:0;font-family:Inter,Segoe UI,sans-serif;">'
                f'<colgroup>{_colgroup}</colgroup>'
                f'<thead><tr>{_hdr}</tr></thead><tbody>{_body}</tbody></table></div>',
                unsafe_allow_html=True)