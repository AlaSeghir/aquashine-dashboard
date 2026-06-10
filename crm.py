import streamlit as st
from src.crm_form import show_crm_form
from src.database import get_all_deals
from src.auth import show_login, get_user_role, get_salesperson_name, can_see_all, logout

st.set_page_config(page_title="Aquashine CRM", layout="wide")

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

st.title("💧 Aquashine CRM")

tab1, tab2 = st.tabs(["➕ New Deal", "📋 All Deals"])

with tab1:
    show_crm_form(role=role, full_name=full_name)

with tab2:
    st.subheader("📋 All Deals")
    df = get_all_deals()

    # Salespersons only see their own deals
    if not can_see_all(role):
        df = df[df["salesperson"] == full_name]

    if df.empty:
        st.info("No deals yet. Add your first deal!")
    else:
        st.dataframe(df, use_container_width=True)