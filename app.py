import sys
# Make stdout/stderr UTF-8 so emoji in print()/logs can't crash the app on
# Windows (the service console defaults to cp1252, which raised UnicodeEncodeError
# and broke deal-saving when a fallback message contained an emoji).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Import pandas up front so its C-extensions initialize in a clean context.
# If Streamlit is the first to import it (lazily, inside a component call), the
# init can fail with "SystemError: ... pandas._libs.tslib ... result with an
# exception set". Importing it here makes that later import a cached no-op.
import pandas  # noqa: F401

import streamlit as st
from streamlit_cookies_controller import CookieController
from src.auth import (
    show_login, get_user_role, get_salesperson_name, get_user_title, logout,
    COOKIE_KEY, decode_session,
)

st.set_page_config(page_title="Aquashine", layout="wide", page_icon="💧")

# Hide the CookieController component — visibility:hidden keeps JS running, display:none does not
st.markdown("""
<style>
[data-testid="stCustomComponentV1"] {
    visibility: hidden !important;
    height: 0 !important;
    max-height: 0 !important;
    min-height: 0 !important;
    overflow: hidden !important;
    margin: 0 !important;
    padding: 0 !important;
    position: fixed !important;
    top: 0; left: 0;
    pointer-events: none !important;
}
[data-testid="stCustomComponentV1"] iframe {
    height: 0 !important;
    width: 0 !important;
}
</style>
""", unsafe_allow_html=True)

controller = CookieController()

# ── Authentication ────────────────────────────────────────
if not st.session_state.get("authenticated"):
    token = controller.get(COOKIE_KEY)
    verified_user = decode_session(token) if token else None
    if verified_user:
        st.session_state["authenticated"] = True
        st.session_state["username"] = verified_user
        st.rerun()
    else:
        show_login(controller)
        st.stop()

from src.style import inject_css, get_logo
inject_css()

username = st.session_state.get("username")
role = get_user_role(username)
full_name = get_salesperson_name(username)

# An "✏️ Edit" link in the All Requests table arrives here as ?edit_deal=<id>.
# Route it to the CRM → Edit section with that deal pre-loaded.
_edit_deal = st.query_params.get("edit_deal")
if _edit_deal:
    try:
        st.session_state["ef_jump_id"] = int(_edit_deal)
        st.session_state["crm_active_section"] = "edit"
        st.session_state["main_nav"] = "➕ CRM"
    except (TypeError, ValueError):
        pass
    try:
        del st.query_params["edit_deal"]
    except KeyError:
        pass

ROLE_LABELS = {
    "admin": "🏢 Genel Müdür",
    "sales_manager": "📊 Ankara Bölge Satış Müdürü",
    "salesperson": "💼 Satış Temsilcisi",
}
# Prefer the per-person title from _users.py; fall back to the role label.
role_label = get_user_title(username) or ROLE_LABELS.get(role, role)

# ── Sidebar ───────────────────────────────────────────────
with st.sidebar:
    st.markdown("<div style='padding-top:20px'></div>", unsafe_allow_html=True)
    st.image(get_logo(width=240), use_container_width=True)
    st.markdown(f"""
    <div style="
        background: rgba(0,180,216,0.08);
        border-radius: 12px;
        padding: 12px 16px;
        margin: 14px 0 16px 0;
        border: 1px solid rgba(0,180,216,0.12);
    ">
        <div style="color:#CAF0F8; font-size:0.88em; font-weight:600; margin-bottom:3px;">
            {full_name}
        </div>
        <div style="color:rgba(144,224,239,0.55); font-size:0.72em; letter-spacing:0.3px;">
            {role_label}
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='color:rgba(174,214,241,0.4);font-size:10px;font-weight:600;letter-spacing:1.5px;text-transform:uppercase;padding:0 8px 6px 8px;'>Navigation</div>", unsafe_allow_html=True)

    # Optional pages appear ONLY if their module is actually present, so the same
    # app.py is safe on the server (where B2B Leads is intentionally NOT deployed)
    # and locally (where it is). Prevents a missing-module crash + a leaked nav item.
    import importlib.util as _ilu

    def _has(_m):
        try:
            return _ilu.find_spec(_m) is not None
        except Exception:
            return False

    nav_options = ["📊 Dashboard", "➕ CRM"]
    # B2B Leads + İhale Takip are management tools (BD / market sourcing, and they
    # spend Apollo credits) — managers & admin only, not the sales team.
    if role in ("sales_manager", "admin") and _has("src._b2b_leads_page"):
        nav_options.append("🎯 B2B Leads")
    if role in ("sales_manager", "admin") and _has("src._tenders_page"):
        nav_options.append("📑 İhale Takip")

    # Drop a stale selection (e.g. a page that's no longer available) so the keyed
    # radio never gets a value that isn't in its options.
    if st.session_state.get("main_nav") not in nav_options:
        st.session_state["main_nav"] = nav_options[0]

    page = st.radio(
        "Navigation",
        nav_options,
        label_visibility="collapsed",
        key="main_nav",
    )

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    st.markdown("---")

    if st.button("🚪 Logout", use_container_width=True):
        controller.remove(COOKIE_KEY)
        logout()


# ── Pages ─────────────────────────────────────────────────
if page == "📊 Dashboard":
    from src._dashboard_page import show_dashboard
    show_dashboard(role, full_name)

elif page == "➕ CRM":
    from src._crm_page import show_crm
    show_crm(role, full_name)

elif page == "🎯 B2B Leads":
    from src._b2b_leads_page import show_b2b_leads
    show_b2b_leads(role)

elif page == "📑 İhale Takip":
    from src._tenders_page import show_tenders
    show_tenders(role)
