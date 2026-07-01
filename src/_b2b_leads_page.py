"""B2B Leads page — browse / filter / update Apollo-sourced B2B prospects.

Reads & writes the `b2b_leads` table in the aquashine_marketing DB (same DB as
the tender tracker). New leads are populated by an external fetcher script that
this page can launch on demand via the Refresh button.

This file is fully self-contained: it only reuses get_marketing_engine() and
section_header() from the existing app — no existing page/auth code is changed.
"""
import os
import re
import sys
import subprocess
from pathlib import Path

import pandas as pd
import streamlit as st
from sqlalchemy import text

from src.database import get_marketing_engine
from src._email_draft import draft_email
from src.style import section_header

# External fetcher (override with B2B_FETCH_SCRIPT env var when deploying).
FETCH_SCRIPT = os.environ.get(
    "B2B_FETCH_SCRIPT", r"C:\Users\ALASGHAIER\aquashine-b2b\fetch_b2b_leads.py")
REVEAL_SCRIPT = os.environ.get(
    "B2B_REVEAL_SCRIPT", r"C:\Users\ALASGHAIER\aquashine-b2b\reveal_leads.py")
OBO_SCRIPT = os.environ.get(
    "B2B_OBO_SCRIPT", r"C:\Users\ALASGHAIER\aquashine-b2b\fetch_obo_projects.py")
OBO_STATUS = ["new", "pursuing", "contacted", "not_interested"]
OBO_LABEL = {"EN": "🏛️ US Government", "TR": "🏛️ ABD Devlet"}

STATUS_OPTIONS = ["new", "contacted", "replied", "not_interested"]
STATUS_COLORS = {
    "new": "#0077B6",            # blue
    "contacted": "#F39C12",      # orange
    "replied": "#1E8E3E",        # green
    "not_interested": "#C0392B",  # red
}

TRANSLATIONS = {
    "EN": {
        "title": "B2B Leads", "subtitle": "Apollo-sourced B2B prospects for outreach",
        "refresh": "🔄 Refresh Leads", "fetching": "Fetching new leads… this can take a minute.",
        "fetch_done": "✅ Fetch finished.", "fetch_error": "❌ The fetcher reported an error:",
        "fetch_missing": "❌ Fetcher script not found at:", "fetch_timeout": "❌ Fetch timed out (10 min).",
        "reveal": "✉️ Reveal Emails", "revealing": "Revealing emails via Apollo… (spends credits)",
        "reveal_done": "✅ Email reveal finished.",
        "show_log": "📄 Show details",
        "reveal_one": "🔓 Reveal this email (1 credit)", "revealing_one": "Revealing email…",
        "reveal_one_ok": "✅ Email revealed:", "reveal_one_none": "ℹ️ No email found for this lead.",
        "reveal_warn": "⚠️ Fetching is free. Revealing an email spends ~1 Apollo credit — so browse the list and reveal only the leads you actually want to contact, using the 🔓 button in each lead's details.",
        "load_error": "Could not load leads", "no_data": "No leads yet. Click “Refresh Leads” to fetch some.",
        "total": "📋 Total Leads", "new": "🆕 New", "contacted": "📨 Contacted",
        "replied": "💬 Replied", "by_region": "By region",
        "all": "All", "f_status": "📌 Status", "f_country": "🌍 Country",
        "f_industry": "🏭 Industry", "f_search": "🔎 Search company", "f_title": "👤 Title",
        "email_draft_title": "✉️ Outreach Email (AI draft)", "email_generate": "✍️ Draft with AI",
        "email_regenerate": "🔄 Re-draft", "email_generating": "Drafting…",
        "email_error": "❌ Couldn't draft:", "email_subject_l": "Subject", "email_body_l": "Email body",
        "email_save": "💾 Save draft", "email_saved": "✅ Draft saved.",
        "email_manual_note": "Review & edit, then Save. Copy it to send manually for now (auto-send comes later).",
        "leads_shown": "leads shown", "export": "⬇️ Export CSV",
        "select_hint": "Click a row above to see full details and update the lead.",
        "details": "Lead details", "company": "Company", "domain": "Domain",
        "industry": "Industry", "location": "Location", "employees": "Employees",
        "region": "Region", "contact": "Contact", "title": "Title", "email": "Email",
        "phone": "Phone", "apollo": "Apollo ID", "notes": "Notes",
        "update_title": "✏️ Update status & notes", "save": "💾 Save",
        "saved": "✅ Lead updated.", "save_error": "❌ Could not save:",
        "obo_refresh": "🔄 Refresh Projects", "obo_fetching": "Checking the OBO portal…",
        "obo_caption": "U.S. State Dept embassy/consulate projects in design or under construction. Re-checks the public OBO portal; new projects appear when State publishes them.",
        "obo_no_data": "No projects yet. Click “Refresh Projects”.",
        "obo_total": "📋 Projects", "obo_post": "Post (city)", "obo_phase": "Phase",
        "obo_hint": "Click a project to view and track it.",
        "obo_projects_tab": "🏗️ Embassy Projects (OBO)", "obo_leads_tab": "👷 Contractor Leads (Apollo)",
        "obo_cols": {"title": "Project", "post": "Post", "phase": "Phase", "status": "Status", "url": "Link", "found_at": "Found"},
        "cols": {
            "company_name": "Company", "country": "Country", "region": "Region",
            "contact_name": "Contact", "contact_title": "Title", "industry": "Industry",
            "status": "Status", "found_at": "Found",
        },
    },
    "TR": {
        "title": "B2B Potansiyel Müşteriler", "subtitle": "Apollo kaynaklı B2B potansiyel müşteriler",
        "refresh": "🔄 Yenile", "fetching": "Yeni kayıtlar getiriliyor… bir dakika sürebilir.",
        "fetch_done": "✅ Getirme tamamlandı.", "fetch_error": "❌ Getirici hata bildirdi:",
        "fetch_missing": "❌ Getirici betiği bulunamadı:", "fetch_timeout": "❌ Getirme zaman aşımına uğradı (10 dk).",
        "reveal": "✉️ E-postaları Aç", "revealing": "E-postalar Apollo ile açılıyor… (kredi harcar)",
        "reveal_done": "✅ E-posta açma tamamlandı.",
        "show_log": "📄 Ayrıntıları göster",
        "reveal_one": "🔓 Bu e-postayı aç (1 kredi)", "revealing_one": "E-posta açılıyor…",
        "reveal_one_ok": "✅ E-posta açıldı:", "reveal_one_none": "ℹ️ Bu kayıt için e-posta bulunamadı.",
        "reveal_warn": "⚠️ Kayıt getirmek ücretsizdir. Bir e-postayı açmak ~1 Apollo kredisi harcar — bu yüzden listeyi gezin ve yalnızca iletişim kurmak istediğiniz kayıtları, her kaydın detayındaki 🔓 düğmesiyle açın.",
        "load_error": "Kayıtlar yüklenemedi", "no_data": "Henüz kayıt yok. “Yenile” ile getirin.",
        "total": "📋 Toplam", "new": "🆕 Yeni", "contacted": "📨 İletişim Kuruldu",
        "replied": "💬 Yanıt Verildi", "by_region": "Bölgeye göre",
        "all": "Tümü", "f_status": "📌 Durum", "f_country": "🌍 Ülke",
        "f_industry": "🏭 Sektör", "f_search": "🔎 Firma ara", "f_title": "👤 Ünvan",
        "email_draft_title": "✉️ Tanıtım E-postası (AI taslağı)", "email_generate": "✍️ AI ile Taslak",
        "email_regenerate": "🔄 Yeniden Taslak", "email_generating": "Taslak hazırlanıyor…",
        "email_error": "❌ Taslak oluşturulamadı:", "email_subject_l": "Konu", "email_body_l": "E-posta metni",
        "email_save": "💾 Taslağı kaydet", "email_saved": "✅ Taslak kaydedildi.",
        "email_manual_note": "İnceleyip düzenleyin, sonra Kaydedin. Şimdilik göndermek için kopyalayın (otomatik gönderim sonra).",
        "leads_shown": "kayıt gösteriliyor", "export": "⬇️ CSV indir",
        "select_hint": "Detay ve güncelleme için yukarıdaki bir satıra tıklayın.",
        "details": "Kayıt detayları", "company": "Firma", "domain": "Alan adı",
        "industry": "Sektör", "location": "Konum", "employees": "Çalışan",
        "region": "Bölge", "contact": "Kişi", "title": "Ünvan", "email": "E-posta",
        "phone": "Telefon", "apollo": "Apollo ID", "notes": "Notlar",
        "update_title": "✏️ Durum & not güncelle", "save": "💾 Kaydet",
        "saved": "✅ Kayıt güncellendi.", "save_error": "❌ Kaydedilemedi:",
        "obo_refresh": "🔄 Projeleri Yenile", "obo_fetching": "OBO portalı kontrol ediliyor…",
        "obo_caption": "ABD Dışişleri (OBO) tasarım/inşaat aşamasındaki büyükelçilik-konsolosluk projeleri. Genel portal yeniden taranır; yeni projeler yayınlandığında görünür.",
        "obo_no_data": "Henüz proje yok. “Projeleri Yenile” düğmesine basın.",
        "obo_total": "📋 Projeler", "obo_post": "Lokasyon", "obo_phase": "Aşama",
        "obo_hint": "Görüntülemek ve takip etmek için bir projeye tıklayın.",
        "obo_projects_tab": "🏗️ Elçilik Projeleri (OBO)", "obo_leads_tab": "👷 Yüklenici Kayıtları (Apollo)",
        "obo_cols": {"title": "Proje", "post": "Lokasyon", "phase": "Aşama", "status": "Durum", "url": "Bağlantı", "found_at": "Bulundu"},
        "cols": {
            "company_name": "Firma", "country": "Ülke", "region": "Bölge",
            "contact_name": "Kişi", "contact_title": "Ünvan", "industry": "Sektör",
            "status": "Durum", "found_at": "Bulundu",
        },
    },
}


def _val(v):
    """None / NaN / 'nan' / empty -> '' ; otherwise a clean stripped string."""
    if v is None:
        return ""
    try:
        if pd.isna(v):
            return ""
    except (TypeError, ValueError):
        pass
    s = str(v).strip()
    return "" if s.lower() == "nan" else s


def _region(notes):
    """Region is stored in notes as a `segment:Turkey` / `segment:Middle_East` tag."""
    m = re.search(r"segment:(\S+)", _val(notes))
    return m.group(1).replace("_", " ") if m else "—"


def _split_notes(notes):
    """Separate the segment tag from the human-written part of notes."""
    notes = _val(notes)
    m = re.search(r"segment:\S+", notes)
    seg = m.group(0) if m else ""
    user = re.sub(r"segment:\S+", "", notes).strip(" |").strip()
    return seg, user


def _run_script(path, T, spinner_key, done_key, extra_args=None):
    if not Path(path).exists():
        st.error(f"{T['fetch_missing']} {path}")
        return
    with st.spinner(T[spinner_key]):
        try:
            result = subprocess.run(
                [sys.executable, path] + (extra_args or []),
                capture_output=True, text=True, timeout=600)
        except subprocess.TimeoutExpired:
            st.error(T["fetch_timeout"])
            return
        except Exception as e:  # noqa: BLE001
            st.error(f"{T['fetch_error']} {e}")
            return
    if result.returncode == 0:
        st.success(T[done_key])  # clean — no log dump on the dashboard
    else:
        st.error(T["fetch_error"])
        with st.expander(T["show_log"], expanded=True):  # keep details on errors only
            st.code(((result.stdout or "") + "\n" + (result.stderr or ""))[-3000:])


def _reveal_one(lead_id, T):
    """Reveal a single lead's email via Apollo (1 credit). Outcome shown after rerun."""
    if not Path(REVEAL_SCRIPT).exists():
        st.session_state["b2b_msg"] = ("warn", f"{T['fetch_missing']} {REVEAL_SCRIPT}")
        st.rerun()
    try:
        with st.spinner(T["revealing_one"]):
            result = subprocess.run(
                [sys.executable, REVEAL_SCRIPT, "--lead-id", str(lead_id)],
                capture_output=True, text=True, timeout=120)
    except Exception as e:  # noqa: BLE001
        st.session_state["b2b_msg"] = ("warn", f"{T['fetch_error']} {e}")
        st.rerun()
        return
    m = re.search(r"\[REVEALED\].*?→\s*(\S+)", result.stdout or "")
    st.session_state["b2b_msg"] = (
        ("ok", f"{T['reveal_one_ok']} {m.group(1)}") if m else ("warn", T["reveal_one_none"]))
    st.rerun()


def _save_update(lead_id, new_status, seg, new_notes, T):
    final_notes = (f"{seg} | {new_notes}".strip(" |") if seg else new_notes).strip()
    try:
        with get_marketing_engine().begin() as conn:
            conn.execute(
                text("UPDATE b2b_leads SET status = :s, notes = :n WHERE id = :id"),
                {"s": new_status, "n": final_notes, "id": int(lead_id)})
        st.success(T["saved"])
        st.rerun()
    except Exception as e:  # noqa: BLE001
        st.error(f"{T['save_error']} {e}")


def _save_draft(lead_id, subject, body, T):
    try:
        with get_marketing_engine().begin() as conn:
            conn.execute(
                text("UPDATE b2b_leads SET email_subject = :s, email_body = :b WHERE id = :id"),
                {"s": subject, "b": body, "id": int(lead_id)})
        st.success(T["email_saved"])
    except Exception as e:  # noqa: BLE001
        st.error(f"{T['save_error']} {e}")


def _email_draft_section(lead, T):
    """AI-drafted outreach email: generate → edit → save. No sending yet — the
    user copies it out manually until the send-from mailbox is wired up."""
    lid = int(lead["id"])
    st.markdown("---")
    st.markdown(f"**{T['email_draft_title']}**")

    # Re-seed the editor from the SAVED draft whenever it isn't populated — first
    # view, or after Streamlit discarded the widget state when you switched to
    # another lead and back. setdefault never clobbers an in-progress edit/generate.
    saved_subj = _val(lead.get("email_subject"))
    saved_body = _val(lead.get("email_body"))
    if saved_subj or saved_body:
        st.session_state.setdefault(f"emsub_{lid}", saved_subj)
        st.session_state.setdefault(f"embody_{lid}", saved_body)

    # "Have a draft" = there's actual content in the editor (not a separate flag
    # that can outlive the content).
    has = bool(st.session_state.get(f"emsub_{lid}") or st.session_state.get(f"embody_{lid}"))
    label = T["email_regenerate"] if has else T["email_generate"]
    if st.button(label, key=f"emgen_{lid}"):
        try:
            with st.spinner(T["email_generating"]):
                subj, body = draft_email(dict(lead))
            st.session_state[f"emsub_{lid}"] = subj      # set before the widgets below
            st.session_state[f"embody_{lid}"] = body
            has = True
        except Exception as e:  # noqa: BLE001
            st.warning(f"{T['email_error']} {e}")

    if has:
        st.caption(T["email_manual_note"])
        st.text_input(T["email_subject_l"], key=f"emsub_{lid}")
        st.text_area(T["email_body_l"], key=f"embody_{lid}", height=280)
        if st.button(T["email_save"], key=f"emsave_{lid}"):
            _save_draft(lid, st.session_state.get(f"emsub_{lid}", ""),
                        st.session_state.get(f"embody_{lid}", ""), T)


def _show_detail(lead, T):
    seg, user_notes = _split_notes(lead.get("notes"))

    # Location: join only the parts we actually have (no leading "—, ")
    loc_parts = [x for x in (_val(lead.get("city")), _val(lead.get("country"))) if x]
    location = ", ".join(loc_parts) if loc_parts else "—"

    # Region: segment tag, else fall back to country
    region = _region(lead.get("notes"))
    if region == "—":
        region = _val(lead.get("country")) or "—"

    with st.expander(f"📇 {_val(lead.get('company_name')) or '—'} — {_val(lead.get('contact_name'))}", expanded=True):
        left, right = st.columns(2)
        with left:
            st.markdown(f"**{T['company']}:** {_val(lead.get('company_name')) or '—'}")
            st.markdown(f"**{T['domain']}:** {_val(lead.get('company_domain')) or '—'}")
            st.markdown(f"**{T['industry']}:** {_val(lead.get('industry')) or '—'}")
            st.markdown(f"**{T['location']}:** {location}")
            st.markdown(f"**{T['employees']}:** {_val(lead.get('employee_count')) or '—'}")
            st.markdown(f"**{T['region']}:** {region}")
        with right:
            st.markdown(f"**{T['contact']}:** {_val(lead.get('contact_name')) or '—'}")
            st.markdown(f"**{T['title']}:** {_val(lead.get('contact_title')) or '—'}")
            st.markdown(f"**{T['email']}:** {_val(lead.get('contact_email')) or '—'}")
            st.markdown(f"**{T['phone']}:** {_val(lead.get('contact_phone')) or '—'}")
            li = _val(lead.get("linkedin_url"))
            st.markdown(f"**LinkedIn:** [{li}]({li})" if li else "**LinkedIn:** —")
            st.markdown(f"**{T['apollo']}:** {_val(lead.get('apollo_id')) or '—'}")
        if user_notes:
            st.markdown(f"**{T['notes']}:** {user_notes}")

        # Per-lead email reveal — only spend a credit on leads you care about.
        if not _val(lead.get("contact_email")) and _val(lead.get("apollo_id")):
            if st.button(T["reveal_one"], key=f"b2b_reveal_{int(lead['id'])}"):
                _reveal_one(int(lead["id"]), T)

        _email_draft_section(lead, T)

        st.markdown(f"**{T['update_title']}**")
        with st.form(f"b2b_update_{int(lead['id'])}"):
            cur = str(lead.get("status") or "new")
            new_status = st.selectbox(
                T["f_status"], STATUS_OPTIONS,
                index=STATUS_OPTIONS.index(cur) if cur in STATUS_OPTIONS else 0)
            new_notes = st.text_area(T["notes"], value=user_notes)
            if st.form_submit_button(T["save"]):
                _save_update(lead["id"], new_status, seg, new_notes, T)


# Apollo-lead lists shown as tabs (Trading will be added once its targeting is
# defined; US Government is a separate engine and is added separately).
LISTS = ["industrial", "construction", "trading"]
LIST_LABELS = {
    "industrial": {"EN": "🏭 Industrial", "TR": "🏭 Endüstriyel"},
    "construction": {"EN": "🏗️ Construction", "TR": "🏗️ İnşaat"},
    "trading": {"EN": "🔁 Trading (MENA)", "TR": "🔁 Ticaret (MENA)"},
}


def _render_list(role, T, list_name):
    """Render one Apollo-lead list (cards, filters, table, reveal). Widget keys
    are suffixed with the list so the tabs don't collide."""
    k = list_name

    rc1, _ = st.columns([1, 4])
    with rc1:
        if st.button(T["refresh"], use_container_width=True, key=f"refresh_{k}"):
            _run_script(FETCH_SCRIPT, T, "fetching", "fetch_done", extra_args=["--list", list_name])
    st.caption(T["reveal_warn"])

    # list_name comes from the fixed LISTS set, so it's safe to inline.
    try:
        df = pd.read_sql(
            f"SELECT * FROM b2b_leads WHERE list = '{list_name}' "
            "ORDER BY found_at DESC NULLS LAST, id DESC", get_marketing_engine())
    except Exception as e:  # noqa: BLE001
        st.error(f"{T['load_error']}: {e}")
        return

    if df.empty:
        st.info(T["no_data"])
        return

    df["region"] = df["notes"].apply(_region)
    _no_seg = df["region"] == "—"
    df.loc[_no_seg, "region"] = df.loc[_no_seg, "country"].fillna("—").replace({"": "—"})

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(T["total"], len(df))
    c2.metric(T["new"], int((df["status"] == "new").sum()))
    c3.metric(T["contacted"], int((df["status"] == "contacted").sum()))
    c4.metric(T["replied"], int((df["status"] == "replied").sum()))

    reg_counts = df[df["region"] != "—"]["region"].value_counts()
    if len(reg_counts):
        st.caption(T["by_region"])
        rcols = st.columns(min(len(reg_counts), 6))
        for i, (reg, cnt) in enumerate(reg_counts.items()):
            if i < len(rcols):
                rcols[i].metric(reg, int(cnt))

    st.markdown("---")

    def _opts(col):
        return [T["all"]] + sorted(v for v in df[col].dropna().unique() if str(v).strip())

    f1, f2, f3, f4, f5 = st.columns(5)
    with f1:
        sel_status = st.selectbox(T["f_status"], [T["all"]] + STATUS_OPTIONS, key=f"st_{k}")
    with f2:
        sel_title = st.selectbox(T["f_title"], _opts("contact_title"), key=f"ti_{k}")
    with f3:
        sel_country = st.selectbox(T["f_country"], _opts("country"), key=f"co_{k}")
    with f4:
        sel_industry = st.selectbox(T["f_industry"], _opts("industry"), key=f"in_{k}")
    with f5:
        search = st.text_input(T["f_search"], "", key=f"se_{k}")

    view = df
    if sel_status != T["all"]:
        view = view[view["status"] == sel_status]
    if sel_title != T["all"]:
        view = view[view["contact_title"] == sel_title]
    if sel_country != T["all"]:
        view = view[view["country"] == sel_country]
    if sel_industry != T["all"]:
        view = view[view["industry"] == sel_industry]
    if search.strip():
        view = view[view["company_name"].fillna("").str.contains(search.strip(), case=False, regex=False)]

    view = view.reset_index(drop=True)
    st.caption(f"{len(view)} / {len(df)} {T['leads_shown']}")

    st.download_button(
        T["export"], view.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"b2b_{list_name}.csv", mime="text/csv", key=f"ex_{k}")

    if view.empty:
        return

    table_cols = ["company_name", "country", "region", "contact_name", "contact_title",
                  "industry", "status", "found_at"]
    disp = view[table_cols].copy()
    disp["found_at"] = pd.to_datetime(disp["found_at"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M")
    disp = disp.where(disp.notna(), "—")
    disp = disp.replace({"": "—", "None": "—"})
    disp = disp.rename(columns=T["cols"])

    status_label = T["cols"]["status"]

    def _style_status(val):
        c = STATUS_COLORS.get(str(val).strip().lower(), "#555")
        return f"background-color:{c};color:white;font-weight:600;text-align:center;"

    try:
        styler = disp.style.map(_style_status, subset=[status_label])
    except AttributeError:
        styler = disp.style.applymap(_style_status, subset=[status_label])

    event = st.dataframe(
        styler, use_container_width=True, hide_index=True, height=420,
        on_select="rerun", selection_mode="single-row", key=f"b2b_table_{k}")

    rows = event.selection.rows if (event and event.selection) else []
    if rows:
        _show_detail(view.iloc[rows[0]], T)
    else:
        st.caption(T["select_hint"])


def _save_obo(proj_id, status, notes, T):
    try:
        with get_marketing_engine().begin() as conn:
            conn.execute(
                text("UPDATE obo_projects SET status = :s, notes = :n WHERE id = :id"),
                {"s": status, "n": notes, "id": int(proj_id)})
        st.success(T["saved"])
        st.rerun()
    except Exception as e:  # noqa: BLE001
        st.error(f"{T['save_error']} {e}")


def _render_obo(T):
    """US Government (OBO) embassy/consulate projects — a monitor, not Apollo leads."""
    rc1, _ = st.columns([1, 4])
    with rc1:
        if st.button(T["obo_refresh"], use_container_width=True, key="refresh_obo"):
            _run_script(OBO_SCRIPT, T, "obo_fetching", "fetch_done")
    st.caption(T["obo_caption"])

    try:
        df = pd.read_sql(
            "SELECT * FROM obo_projects ORDER BY found_at DESC, id DESC", get_marketing_engine())
    except Exception as e:  # noqa: BLE001
        st.error(f"{T['load_error']}: {e}")
        return
    if df.empty:
        st.info(T["obo_no_data"])
        return

    c1, c2 = st.columns(2)
    c1.metric(T["obo_total"], len(df))
    c2.metric(T["new"], int((df["status"] == "new").sum()))
    st.markdown("---")

    cols = ["title", "post", "phase", "status", "url", "found_at"]
    disp = df[cols].copy()
    disp["found_at"] = pd.to_datetime(disp["found_at"], errors="coerce").dt.strftime("%Y-%m-%d")
    disp = disp.rename(columns=T["obo_cols"])

    event = st.dataframe(
        disp, use_container_width=True, hide_index=True, height=380,
        on_select="rerun", selection_mode="single-row", key="obo_table",
        column_config={T["obo_cols"]["url"]: st.column_config.LinkColumn(
            T["obo_cols"]["url"], display_text="🔗")})

    rows = event.selection.rows if (event and event.selection) else []
    if not rows:
        st.caption(T["obo_hint"])
        return

    proj = df.iloc[rows[0]]
    url = _val(proj.get("url"))
    with st.expander(f"🏛️ {_val(proj.get('title')) or '—'}", expanded=True):
        st.markdown(f"**{T['obo_post']}:** {_val(proj.get('post')) or '—'}")
        st.markdown(f"**{T['obo_phase']}:** {_val(proj.get('phase')) or '—'}")
        st.markdown(f"**Link:** [{url}]({url})" if url else "**Link:** —")
        with st.form(f"obo_update_{int(proj['id'])}"):
            cur = str(proj.get("status") or "new")
            new_status = st.selectbox(
                T["f_status"], OBO_STATUS,
                index=OBO_STATUS.index(cur) if cur in OBO_STATUS else 0)
            new_notes = st.text_area(T["notes"], value=_val(proj.get("notes")))
            if st.form_submit_button(T["save"]):
                _save_obo(proj["id"], new_status, new_notes, T)


def show_b2b_leads(role):
    lang = st.radio("🌐 Language / Dil", ["EN", "TR"], horizontal=True)
    T = TRANSLATIONS[lang]

    section_header("🎯", T["title"], T["subtitle"])

    # Show the outcome of a per-lead reveal (set just before a rerun)
    msg = st.session_state.pop("b2b_msg", None)
    if msg:
        (st.success if msg[0] == "ok" else st.warning)(msg[1])

    tab_labels = [LIST_LABELS[name][lang] for name in LISTS] + [OBO_LABEL[lang]]
    tabs = st.tabs(tab_labels)
    for tab, list_name in zip(tabs, LISTS):
        with tab:
            _render_list(role, T, list_name)
    with tabs[-1]:
        # US Government = the OBO project tracker + curated Apollo contractor leads.
        _sub = st.tabs([T["obo_projects_tab"], T["obo_leads_tab"]])
        with _sub[0]:
            _render_obo(T)
        with _sub[1]:
            _render_list(role, T, "usgov")
