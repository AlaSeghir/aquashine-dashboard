import os
import time
import bcrypt
import jwt as pyjwt
import streamlit as st
from pathlib import Path
from dotenv import load_dotenv
from src.style import get_logo

# Load secrets from .env (gitignored) — never hardcode them in source.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

COOKIE_KEY = "aquashine_session"
_JWT_SECRET = os.environ.get("JWT_SECRET")
if not _JWT_SECRET:
    raise RuntimeError("JWT_SECRET is not set. Add it to the .env file.")
_JWT_ALG = "HS256"

# User logins live in src/_users.py (gitignored — never committed).
from src._users import USERS

def check_login(username, password):
    user = USERS.get(username)
    if not user:
        return False
    return bcrypt.checkpw(password.encode(), user["password_hash"].encode())

def encode_session(username: str) -> str:
    return pyjwt.encode({"sub": username}, _JWT_SECRET, algorithm=_JWT_ALG)

def decode_session(token: str):
    """Return username if token is valid, else None."""
    try:
        payload = pyjwt.decode(token, _JWT_SECRET, algorithms=[_JWT_ALG])
        username = payload.get("sub")
        return username if username in USERS else None
    except pyjwt.PyJWTError:
        return None

def get_user_role(username):
    return USERS.get(username, {}).get("role", None)

def get_salesperson_name(username):
    return USERS.get(username, {}).get("name", None)

def get_user_title(username):
    """Display title shown in the sidebar (falls back to None if not set)."""
    return USERS.get(username, {}).get("title")

def can_see_all(role):
    return role in ("sales_manager", "admin")


def admin_names():
    """Full names of admin (boss) users. A sales manager must NOT see the boss's
    deals/dashboard, so these names are excluded for managers. Derived from USERS
    so it stays correct if names change."""
    return [u.get("name") for u in USERS.values()
            if u.get("role") == "admin" and u.get("name")]


def filter_visible_deals(df, role, full_name, person_col="salesperson"):
    """Restrict a deals dataframe to what (role, full_name) is allowed to see:
      - admin (boss)      → everyone
      - sales_manager     → everyone EXCEPT the boss (admin) — i.e. the team + self
      - salesperson       → only their own deals
    """
    if df is None or person_col not in df.columns:
        return df
    if role == "admin":
        return df
    if role == "sales_manager":
        return df[~df[person_col].isin(admin_names())]
    return df[df[person_col] == full_name]

def can_add_for_anyone(role):
    return role in ("sales_manager", "admin")

def show_login(controller):
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    header { visibility: hidden; }

    .stApp {
        background: linear-gradient(150deg, #001D3D 0%, #003566 35%, #0077B6 70%, #00B4D8 100%) !important;
        font-family: 'Inter', 'Segoe UI', sans-serif !important;
        min-height: 100vh;
    }

    /* Strip white backgrounds from all input wrappers */
    .stTextInput,
    .stTextInput > div,
    .stTextInput > div > div {
        background: transparent !important;
    }

    /* Login inputs — glass style */
    .stTextInput > div > div > input {
        background: rgba(0, 29, 61, 0.45) !important;
        color: white !important;
        border: 1px solid rgba(255,255,255,0.25) !important;
        border-radius: 12px !important;
        font-size: 15px !important;
        padding: 12px 16px !important;
        font-family: 'Inter', 'Segoe UI', sans-serif !important;
        caret-color: #00B4D8 !important;
    }

    .stTextInput > div > div > input::placeholder {
        color: rgba(255,255,255,0.4) !important;
    }

    .stTextInput > div > div > input:focus {
        background: rgba(0, 29, 61, 0.6) !important;
        border-color: #00B4D8 !important;
        box-shadow: 0 0 0 3px rgba(0,180,216,0.25) !important;
        outline: none !important;
    }

    .stTextInput label {
        color: rgba(202, 240, 248, 0.8) !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        letter-spacing: 0.5px !important;
    }

    /* Login button */
    .stButton > button {
        background: linear-gradient(135deg, #00B4D8 0%, #0077B6 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 12px !important;
        font-size: 15px !important;
        font-weight: 700 !important;
        padding: 14px 24px !important;
        letter-spacing: 0.5px !important;
        box-shadow: 0 6px 20px rgba(0, 180, 216, 0.4) !important;
        transition: all 0.3s ease !important;
    }

    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 10px 28px rgba(0, 180, 216, 0.55) !important;
    }

    .stAlert {
        border-radius: 10px !important;
    }

    /* Hide "Press Enter to submit form" hint */
    [data-testid="InputInstructions"] {
        display: none !important;
    }

    /* Hide the image fullscreen/expand button + element toolbar */
    [data-testid="StyledFullScreenButton"],
    [data-testid="stElementToolbar"],
    [data-testid="stElementToolbarButton"],
    [data-testid="stImage"] button,
    [data-testid="stFullScreenFrame"] button,
    button[title="View fullscreen"],
    button[title="Fullscreen"] {
        display: none !important;
        visibility: hidden !important;
    }
    </style>
    <script>
    function setAutocomplete() {
        var inputs = window.parent.document.querySelectorAll('input[type="text"]');
        inputs.forEach(function(el) { el.setAttribute('autocomplete', 'username'); });
        var pwds = window.parent.document.querySelectorAll('input[type="password"]');
        pwds.forEach(function(el) { el.setAttribute('autocomplete', 'current-password'); });
    }
    setTimeout(setAutocomplete, 300);
    setTimeout(setAutocomplete, 800);
    </script>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.6, 1])
    with col2:
        st.markdown("<div style='padding-top:16px'></div>", unsafe_allow_html=True)
        lg1, lg2, lg3 = st.columns([1, 4, 1])
        with lg2:
            st.image(get_logo(width=360), use_container_width=True)

        st.markdown("""
        <div style="
            background: rgba(255,255,255,0.07);
            border-radius: 18px;
            padding: 20px 28px 22px 28px;
            margin-top: 8px;
            border: 1px solid rgba(255,255,255,0.15);
            box-shadow: 0 16px 40px rgba(0,0,0,0.3), inset 0 1px 0 rgba(255,255,255,0.1);
            backdrop-filter: blur(10px);
        ">
            <div style="color:rgba(202,240,248,0.6); font-size:0.76em; font-weight:600;
                        letter-spacing:1.5px; margin-bottom:10px; text-transform:uppercase;">
                Sign in to your account
            </div>
        """, unsafe_allow_html=True)

        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username", label_visibility="visible")
            st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
            password = st.text_input("Password", placeholder="Enter your password", type="password", label_visibility="visible")
            st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
            login_btn = st.form_submit_button("Sign In →", use_container_width=True)

        st.markdown("</div>", unsafe_allow_html=True)

        if login_btn:
            if check_login(username, password):
                controller.set(COOKIE_KEY, encode_session(username))
                st.session_state["authenticated"] = True
                st.session_state["username"] = username
                # Give the browser time to actually persist the cookie
                # before rerunning, otherwise it never gets written.
                time.sleep(0.6)
                st.rerun()
            else:
                st.error("Incorrect username or password. Please try again.")


def logout():
    st.session_state["authenticated"] = False
    st.session_state["username"] = None
    # Give the browser time to actually delete the cookie before rerun,
    # otherwise the next reload reads the stale cookie and logs back in.
    time.sleep(0.6)
    st.rerun()