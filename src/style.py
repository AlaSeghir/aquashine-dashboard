from pathlib import Path
import streamlit as st
from PIL import Image

_LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.png"

@st.cache_data
def get_logo(width: int = 320):
    import numpy as np
    logo = Image.open(_LOGO_PATH).convert("RGBA")
    # Remove white/near-white background so it looks clean on dark backgrounds
    arr = np.array(logo)
    r, g, b, a = arr[:,:,0], arr[:,:,1], arr[:,:,2], arr[:,:,3]
    white_mask = (r > 230) & (g > 230) & (b > 230)
    arr[white_mask, 3] = 0
    logo = Image.fromarray(arr)
    h = int(logo.height * (width / logo.width))
    return logo.resize((width, h), Image.Resampling.LANCZOS)

def inject_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

    /* ── Base ── */
    .stApp {
        background: linear-gradient(160deg, #EBF5FB 0%, #D6EAF8 45%, #EAF4FB 100%);
        font-family: 'Inter', 'Segoe UI', sans-serif !important;
    }

    .block-container {
        padding-top: 1rem !important;
    }

    /* ── Hide Streamlit chrome ── */
    #MainMenu { visibility: hidden; }

    /* ── Hide image fullscreen/expand button + element toolbar ── */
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

    /* ── Hide cookie controller component ── */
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
    footer { visibility: hidden; }
    header { visibility: hidden; }

    /* ── Sidebar base ── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #001D3D 0%, #003566 55%, #0A3D62 100%) !important;
        border-right: 2px solid rgba(0, 180, 216, 0.35) !important;
        box-shadow: 4px 0 24px rgba(0, 29, 61, 0.5) !important;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 0 !important;
    }

    [data-testid="stSidebar"] p {
        color: #AED6F1 !important;
    }

    [data-testid="stSidebar"] hr {
        border-color: rgba(0, 180, 216, 0.2) !important;
        margin: 10px 0 !important;
    }

    /* ── Sidebar nav radio ── */
    [data-testid="stSidebar"] .stRadio > label {
        color: rgba(174, 214, 241, 0.6) !important;
        font-size: 10px !important;
        text-transform: uppercase !important;
        letter-spacing: 1px !important;
    }

    [data-testid="stSidebar"] .stRadio > div {
        gap: 6px !important;
    }

    [data-testid="stSidebar"] .stRadio label {
        background: rgba(255,255,255,0.05) !important;
        border-radius: 10px !important;
        padding: 10px 16px !important;
        color: #AED6F1 !important;
        font-size: 14px !important;
        font-weight: 500 !important;
        border: 1px solid rgba(255,255,255,0.07) !important;
        cursor: pointer !important;
        transition: all 0.2s ease !important;
    }

    [data-testid="stSidebar"] .stRadio label:hover {
        background: rgba(0, 180, 216, 0.15) !important;
        color: white !important;
        border-color: rgba(0, 180, 216, 0.3) !important;
    }

    /* ── Sidebar logout button ── */
    [data-testid="stSidebar"] .stButton > button {
        background: rgba(231, 76, 60, 0.15) !important;
        color: #FF6B6B !important;
        border: 1px solid rgba(231, 76, 60, 0.25) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        font-size: 13px !important;
        transition: all 0.2s ease !important;
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(231, 76, 60, 0.3) !important;
        border-color: rgba(231, 76, 60, 0.5) !important;
        color: #FF8787 !important;
    }

    /* ── Main content buttons ── */
    [data-testid="stMain"] .stButton > button {
        background: linear-gradient(135deg, #0077B6 0%, #00B4D8 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 10px 24px !important;
        box-shadow: 0 4px 14px rgba(0, 119, 182, 0.3) !important;
        transition: all 0.25s ease !important;
    }

    [data-testid="stMain"] .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 20px rgba(0, 119, 182, 0.4) !important;
    }

    [data-testid="stMain"] .stButton > button:active {
        transform: translateY(0) !important;
    }

    /* ── Metric cards ── */
    [data-testid="metric-container"] {
        background: white !important;
        border-radius: 14px !important;
        padding: 20px 18px !important;
        box-shadow: 0 4px 18px rgba(0, 53, 102, 0.1) !important;
        border-left: 4px solid #0077B6 !important;
        transition: transform 0.2s ease, box-shadow 0.2s ease !important;
    }

    [data-testid="metric-container"]:hover {
        transform: translateY(-3px) !important;
        box-shadow: 0 10px 28px rgba(0, 53, 102, 0.15) !important;
    }

    [data-testid="stMetricValue"] {
        color: #001D3D !important;
        font-weight: 800 !important;
    }

    [data-testid="stMetricLabel"] {
        color: #0077B6 !important;
        font-weight: 600 !important;
        font-size: 0.83em !important;
    }

    /* ── Headings ── */
    h1 {
        color: #001D3D !important;
        font-weight: 800 !important;
        letter-spacing: -0.5px !important;
    }

    h2 {
        color: #003566 !important;
        font-weight: 700 !important;
    }

    h3 {
        color: #0A3D62 !important;
        font-weight: 700 !important;
    }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {
        background: white !important;
        border-radius: 12px !important;
        padding: 5px !important;
        box-shadow: 0 2px 12px rgba(0, 53, 102, 0.1) !important;
        gap: 4px !important;
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 8px !important;
        color: #0077B6 !important;
        font-weight: 600 !important;
        padding: 8px 22px !important;
        transition: all 0.2s !important;
    }

    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(0, 119, 182, 0.08) !important;
    }

    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #0077B6, #00B4D8) !important;
        color: white !important;
        box-shadow: 0 4px 10px rgba(0, 119, 182, 0.3) !important;
    }

    /* ── Dataframe ── */
    .stDataFrame {
        border-radius: 12px !important;
        overflow: hidden !important;
        box-shadow: 0 4px 16px rgba(0, 53, 102, 0.1) !important;
    }

    .stDataFrame td, .stDataFrame th,
    .stDataFrame [class*="cell"], .stDataFrame [class*="header"],
    .stDataFrame span, .stDataFrame div[role="gridcell"],
    .stDataFrame div[role="columnheader"] {
        font-size: 15px !important;
        line-height: 1.6 !important;
    }

    /* ── Inputs ── */
    .stSelectbox > div > div,
    .stTextInput > div > div > input,
    .stTextArea > div > textarea,
    .stNumberInput > div > div > input,
    .stDateInput > div > div > input {
        border-radius: 10px !important;
        border-color: #C8DFF0 !important;
        background: white !important;
        font-family: 'Inter', 'Segoe UI', sans-serif !important;
    }

    .stSelectbox > div > div:focus-within,
    .stTextInput > div > div > input:focus,
    .stTextArea > div > textarea:focus,
    .stNumberInput > div > div > input:focus {
        border-color: #0077B6 !important;
        box-shadow: 0 0 0 2px rgba(0, 119, 182, 0.15) !important;
    }

    /* ── Form container ── */
    [data-testid="stForm"] {
        background: white !important;
        border-radius: 16px !important;
        border: 1px solid #D6EAF8 !important;
        box-shadow: 0 4px 20px rgba(0, 53, 102, 0.08) !important;
        padding: 24px !important;
    }

    /* ── Expanders ── */
    .stExpander {
        background: white !important;
        border-radius: 12px !important;
        border: 1px solid #D6EAF8 !important;
        box-shadow: 0 2px 10px rgba(0, 53, 102, 0.07) !important;
    }

    /* ── Alert boxes ── */
    .stAlert {
        border-radius: 10px !important;
    }

    /* ── Radio (language selector) ── */
    [data-testid="stMain"] .stRadio label {
        color: #003566 !important;
        font-weight: 500 !important;
    }

    /* ── Caption ── */
    .stCaption {
        color: #7FB3D3 !important;
    }

    /* ── Section dividers ── */
    [data-testid="stMain"] hr {
        border-color: #D6EAF8 !important;
    }
    </style>
    """, unsafe_allow_html=True)


# Cells whose text matches one of these get colored green (good) or red (bad)
# in every render_table table — used for Quote Status and Result Status.
_STATUS_COLORS = {
    "teklif verildi": "#1E8E3E",      # proposal sent → green
    "teklif verilmedi": "#C0392B",    # proposal not sent → red
    "satış kazanıldı": "#1E8E3E",     # sale won → green
    "satış kaybedildi": "#C0392B",    # sale lost → red
}


def render_table(df, max_height: int = None):
    """Render a DataFrame as a fully styled HTML table with readable font sizes.
    Pass max_height (px) to enable internal scrolling with a fixed height."""
    import html as _html
    import streamlit.components.v1 as components

    for col in df.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]"]).columns:
        df = df.copy()
        df[col] = df[col].dt.strftime('%Y-%m-%d')
    headers = "".join(
        f'<th style="background:#003566;color:white;padding:11px 16px;'
        f'font-size:14px;font-weight:600;text-align:left;white-space:nowrap;">'
        f'{_html.escape(str(col))}</th>'
        for col in df.columns
    )
    rows_html = ""
    for i, row in df.iterrows():
        bg = "#ffffff" if i % 2 == 0 else "#F0F7FF"
        cells = ""
        for val in row:
            txt = str(val) if val is not None and str(val) not in ("nan", "None", "NaT") else ""
            color = _STATUS_COLORS.get(txt.strip().lower())
            text_style = f"color:{color};font-weight:700;" if color else "color:#001D3D;"
            cells += (
                f'<td style="padding:10px 16px;font-size:15px;{text_style}'
                f'border-bottom:1px solid #E8F4FD;max-width:260px;word-break:break-word;'
                f'white-space:normal;vertical-align:top;">'
                f'{_html.escape(txt)}</td>'
            )
        rows_html += f'<tr style="background:{bg};">{cells}</tr>'

    row_height = 60
    header_height = 46
    padding = 4
    content_height = len(df) * row_height + header_height + padding
    if max_height:
        frame_height = min(content_height, max_height + header_height + padding)
        overflow = "auto"
    else:
        frame_height = content_height
        overflow = "auto"

    full_html = f"""
    <html><head><style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{ font-family: Inter, 'Segoe UI', sans-serif; overflow-x:auto; overflow-y:{overflow}; }}
      table {{ width:max-content; min-width:100%; border-collapse:collapse; }}
    </style></head>
    <body>
      <table>
        <thead><tr>{headers}</tr></thead>
        <tbody>{rows_html}</tbody>
      </table>
    </body></html>
    """
    components.html(full_html, height=frame_height, scrolling=(overflow == "auto"))


def fmt_money(x):
    """Whole euros in the manager's chosen style: the first thousands-separator is
    always a dot; for big numbers (millions+) the LAST separator becomes a comma.
    e.g. 491,478 -> 491.478 ; 24,161,426 -> 24.161,426 ; 1,234,567,890 -> 1.234.567,890."""
    try:
        s = f"{float(x):,.0f}"
    except (ValueError, TypeError):
        return ""
    if s.count(",") >= 2:
        head, _, tail = s.rpartition(",")
        s = head.replace(",", ".") + "," + tail
    else:
        s = s.replace(",", ".")
    return s


def section_header(icon: str, title: str, subtitle: str = ""):
    subtitle_html = f'<div style="color:#7FB3D3;font-size:0.82em;margin-top:2px;">{subtitle}</div>' if subtitle else ""
    st.markdown(f"""
    <div style="
        background: white;
        border-radius: 14px;
        padding: 16px 20px;
        margin-bottom: 16px;
        box-shadow: 0 2px 12px rgba(0,53,102,0.08);
        border-left: 4px solid #00B4D8;
        display: flex;
        align-items: center;
        gap: 14px;
    ">
        <div style="font-size: 28px; line-height: 1;">{icon}</div>
        <div>
            <div style="color:#001D3D;font-size:1.1em;font-weight:700;letter-spacing:-0.3px;">{title}</div>
            {subtitle_html}
        </div>
    </div>
    """, unsafe_allow_html=True)
