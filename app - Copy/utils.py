"""Formatting utilities and custom CSS for TienAnh Dashboard."""
from datetime import date, timedelta


def format_number(value: float) -> str:
    """Format a number using Vietnamese separators."""
    numeric = float(value or 0)
    if numeric.is_integer():
        return f"{numeric:,.0f}".replace(",", ".")
    formatted = f"{numeric:,.2f}".rstrip("0").rstrip(".")
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


def format_decimal(value: float, decimals: int = 2) -> str:
    """Format a float with a fixed number of decimal places."""
    return f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def today_iso() -> str:
    """Return today's date in ISO format."""
    return date.today().isoformat()


def date_minus_days(days: int) -> str:
    """Return the ISO date for N days ago."""
    return (date.today() - timedelta(days=days)).isoformat()


def first_of_month() -> str:
    """Return the first day of the current month in ISO format."""
    today = date.today()
    return date(today.year, today.month, 1).isoformat()


def css_custom() -> str:
    """Return custom CSS injected into the Streamlit page."""
    return """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

    :root {
        --bg: #f8f9fb;
        --surface: #ffffff;
        --text: #111827;
        --muted: #6b7280;
        --border: #e5e7eb;
        --border-light: #f3f4f6;
        --primary: #111827;
        --green: #059669;
        --green-bg: #dcfce7;
        --green-text: #065f46;
        --red: #dc2626;
        --red-bg: #fee2e2;
        --red-text: #991b1b;
        --orange: #d97706;
        --orange-bg: #fef3c7;
        --blue: #3b82f6;
        --blue-bg: #dbeafe;
        --radius: 12px;
        --radius-sm: 8px;
        --shadow: 0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04);
        --shadow-md: 0 4px 12px rgba(0,0,0,0.05);
    }

    [data-testid="stHeader"], [data-testid="stToolbar"] { display: none; }

    html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background: var(--bg); color: var(--text);
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    .block-container { max-width: 1300px; padding: 20px 32px 48px; }

    /* ─── Sidebar ─── */
    section[data-testid="stSidebar"] {
        background: var(--surface); border-right: 1px solid var(--border);
        min-width: 240px !important; width: 240px !important;
    }
    section[data-testid="stSidebar"] > div { padding: 20px 14px; }

    .sidebar-brand {
        padding: 10px 12px 24px; border-bottom: 1px solid var(--border); margin-bottom: 20px;
    }
    .sidebar-brand-title { font-size: 15px; font-weight: 800; color: var(--text); }
    .sidebar-brand-sub { font-size: 12px; color: var(--muted); margin-top: 2px; }

    /* Sidebar nav radio — MUST be vertical list */
    section[data-testid="stSidebar"] div[data-testid="stRadio"] [role="radiogroup"] {
        display: flex !important; flex-direction: column !important; gap: 4px !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stRadio"] label {
        align-items: center; background: transparent; border: 0 !important;
        border-radius: var(--radius-sm); color: var(--muted);
        display: flex !important; font-size: 14px; font-weight: 600;
        min-height: 44px; padding: 0 14px; box-shadow: none !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stRadio"] label:hover {
        background: var(--border-light); color: var(--text);
    }
    section[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked) {
        background: #eef2ff; color: var(--text); font-weight: 700;
    }
    section[data-testid="stSidebar"] div[data-testid="stRadio"] label p {
        color: inherit; font-size: 14px; font-weight: inherit;
    }

    /* ─── Top Bar ─── */
    .st-key-app_toolbar {
        background: rgba(248, 249, 251, 0.96);
        backdrop-filter: blur(10px);
        border-bottom: 1px solid var(--border);
        box-shadow: 0 8px 18px rgba(17, 24, 39, 0.04);
        margin: -20px -32px 26px;
        padding: 16px 32px 0;
        position: sticky;
        top: 0;
        z-index: 1000;
    }
    .topbar-brand { font-size: 22px; font-weight: 800; color: var(--text); line-height: 1.2; padding-top: 8px; }
    .topbar-icons {
        display: flex; align-items: center; justify-content: flex-end;
        gap: 16px; font-size: 20px; color: var(--muted); line-height: 44px;
    }
    .topbar-divider { border-top: 1px solid var(--border); margin: 12px -32px 0; }

    /* ─── Login ─── */
    .login-shell {
        margin: 12vh auto 24px; max-width: 420px; text-align: center;
    }
    .login-brand {
        color: var(--text); font-size: 30px; font-weight: 900; letter-spacing: 0;
    }
    .login-subtitle {
        color: var(--muted); font-size: 14px; font-weight: 600; margin-top: 8px;
    }
    .st-key-login_card {
        margin: 0 auto; max-width: 420px;
    }
    .st-key-login_card > div[data-testid="stVerticalBlockBorderWrapper"] > div {
        background: var(--surface); border: 1px solid var(--border) !important;
        border-radius: var(--radius) !important; box-shadow: var(--shadow-md);
        padding: 10px 8px 6px;
    }
    .login-account {
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 12px 14px;
        margin-bottom: 14px;
        background: #f8fafc;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
    }
    .login-account span {
        color: var(--muted);
        font-size: 12px;
        font-weight: 800;
        letter-spacing: .08em;
        text-transform: uppercase;
    }
    .login-account strong {
        color: var(--text);
        font-size: 16px;
        font-weight: 900;
    }

    /* ─── Page Title ─── */
    .page-title {
        font-size: 28px; font-weight: 800; color: var(--text);
        margin: 0 0 24px; line-height: 1.2;
    }
    .page-subtitle-row {
        display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px;
    }
    .page-subtitle { color: var(--muted); font-size: 13px; font-weight: 500; }

    /* ─── Summary Cards ─── */
    .summary-card {
        background: var(--surface); border: 1px solid var(--border);
        border-radius: var(--radius); padding: 24px; min-height: 140px;
        box-shadow: var(--shadow); transition: box-shadow 0.2s, transform 0.2s;
    }
    .summary-card:hover { box-shadow: var(--shadow-md); transform: translateY(-1px); }
    .summary-header { display: flex; justify-content: space-between; align-items: center; }
    .summary-label {
        font-size: 12px; font-weight: 700; color: var(--muted);
        letter-spacing: 0.06em; text-transform: uppercase;
    }
    .summary-icon {
        width: 40px; height: 40px; border-radius: 12px;
        display: flex; align-items: center; justify-content: center; font-size: 18px;
    }
    .summary-icon.green { background: var(--green-bg); color: var(--green); }
    .summary-icon.red { background: var(--red-bg); color: var(--red); }
    .summary-icon.blue { background: var(--blue-bg); color: var(--blue); }
    .summary-amount {
        font-size: 26px; font-weight: 800; color: var(--text);
        margin-top: 18px; line-height: 1.1;
    }
    .summary-currency { font-size: 15px; font-weight: 500; color: var(--muted); margin-left: 4px; }
    .summary-note { font-size: 13px; color: var(--muted); margin-top: 8px; }

    .unpaid-summary {
        align-items: center; background: #fff7ed; border: 1px solid #fed7aa;
        border-radius: var(--radius); display: flex; gap: 14px; justify-content: flex-end;
        margin: 16px 0; padding: 14px 18px; box-shadow: var(--shadow);
    }
    .unpaid-summary span {
        color: #9a3412; font-size: 12px; font-weight: 800;
        letter-spacing: 0.04em; text-transform: uppercase;
    }
    .unpaid-summary strong { color: #111827; font-size: 22px; font-weight: 900; }
    .unpaid-summary small { color: #9a3412; font-size: 12px; font-weight: 700; }

    .selected-export-summary {
        align-items: center; background: #f8fafc; border: 1px solid var(--border);
        border-radius: var(--radius); display: flex; justify-content: space-between;
        margin-top: 18px; padding: 16px 20px; box-shadow: var(--shadow);
    }
    .selected-export-summary span {
        color: var(--text); display: block; font-size: 13px; font-weight: 800;
        letter-spacing: 0.04em; text-transform: uppercase;
    }
    .selected-export-summary small {
        color: var(--muted); display: block; font-size: 12px; font-weight: 600; margin-top: 3px;
    }
    .selected-export-summary strong {
        color: var(--green); font-size: 24px; font-weight: 900;
        font-family: 'SF Mono', ui-monospace, monospace;
    }

    .report-metrics {
        display: grid; gap: 16px; grid-template-columns: repeat(5, minmax(0, 1fr));
        margin-bottom: 16px;
    }
    .report-metrics > div {
        background: var(--surface); border: 1px solid var(--border);
        border-radius: var(--radius); box-shadow: var(--shadow); padding: 22px 24px;
    }
    .report-metrics span {
        color: var(--muted); display: block; font-size: 12px; font-weight: 800;
        letter-spacing: .08em; margin-bottom: 18px; text-transform: uppercase;
    }
    .report-metrics strong {
        color: var(--text); font-family: 'SF Mono', ui-monospace, monospace;
        font-size: 26px; font-weight: 900;
    }
    .report-metrics strong.thu { color: var(--green); }
    .report-metrics strong.chi { color: var(--red); }

    /* ─── Filter Bar ─── */
    .st-key-filter_bar > div[data-testid="stVerticalBlockBorderWrapper"] > div {
        border: 1px solid var(--border) !important; border-radius: var(--radius) !important;
        box-shadow: var(--shadow);
    }

    /* ─── Section Header ─── */
    .section-header {
        display: flex; justify-content: space-between; align-items: center;
        padding-bottom: 16px; border-bottom: 1px solid var(--border); margin-bottom: 16px;
    }
    .section-header span {
        font-size: 15px; font-weight: 800; color: var(--text);
        letter-spacing: 0.03em; text-transform: uppercase;
    }
    .section-header small { font-size: 12px; color: var(--muted); font-weight: 600; }

    /* ─── Table Card ─── */
    .st-key-table_card > div[data-testid="stVerticalBlockBorderWrapper"] > div {
        border: 1px solid var(--border) !important; border-radius: var(--radius) !important;
        box-shadow: var(--shadow);
    }

    /* ─── Table Styles ─── */
    .table-divider { border-top: 1px solid var(--border-light); margin: 0; }
    .table-header {
        font-size: 11px; font-weight: 700; color: var(--muted);
        letter-spacing: 0.06em; text-transform: uppercase; line-height: 2.8;
    }
    .table-muted { color: var(--muted); font-size: 13px; line-height: 2.2; }
    .table-date {
        color: var(--muted); display: flex; flex-direction: column; gap: 2px;
        font-size: 13px; line-height: 1.25;
    }
    .table-date span { font-weight: 650; }
    .table-date small {
        color: #9ca3af; font-family: 'SF Mono', ui-monospace, monospace;
        font-size: 11px; font-weight: 750;
    }
    .table-text {
        color: var(--text); font-size: 13px; font-weight: 500;
        overflow: hidden; text-overflow: ellipsis; white-space: nowrap; line-height: 2.2;
    }
    .table-text.strong { font-weight: 700; }
    .table-number {
        font-size: 13px; font-family: 'SF Mono', ui-monospace, monospace;
        text-align: right; white-space: nowrap; line-height: 2.2; color: var(--text);
    }
    .table-total { font-weight: 700; }
    .table-total.thu { color: var(--green); }
    .table-total.chi { color: var(--red); }
    .table-note {
        color: var(--muted); font-size: 11px; overflow: hidden;
        text-overflow: ellipsis; white-space: nowrap; margin-top: -4px;
    }
    .table-action-header {
        font-size: 11px; font-weight: 700; color: var(--muted);
        letter-spacing: 0.05em; text-transform: uppercase; text-align: center; line-height: 2.8;
    }
    .st-key-mobile_card_list { display: none; }
    .mobile-card-head {
        align-items: flex-start; display: flex; justify-content: space-between; gap: 12px;
    }
    .mobile-card-date {
        color: var(--muted); font-size: 12px; font-weight: 700; margin-bottom: 5px;
    }
    .mobile-card-time {
        color: #9ca3af; font-family: 'SF Mono', ui-monospace, monospace;
        font-size: 12px; font-weight: 800; margin: -2px 0 6px;
    }
    .mobile-card-partner {
        color: var(--text); font-size: 16px; font-weight: 900; line-height: 1.25;
    }
    .mobile-card-total {
        font-family: 'SF Mono', ui-monospace, monospace; font-size: 17px;
        font-weight: 900; line-height: 1.2; text-align: right; white-space: nowrap;
    }
    .mobile-card-total.thu { color: var(--green); }
    .mobile-card-total.chi { color: var(--red); }
    .mobile-card-badges {
        display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0 12px;
    }
    .mobile-card-item {
        color: var(--text); font-size: 14px; font-weight: 750; line-height: 1.35;
    }
    .mobile-card-note {
        color: var(--muted); font-size: 12px; line-height: 1.35;
        margin-top: 4px; overflow-wrap: anywhere;
    }
    .mobile-card-metrics {
        display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 14px;
    }
    .mobile-card-metrics div {
        background: #f8fafc; border: 1px solid var(--border-light);
        border-radius: var(--radius-sm); padding: 9px 10px;
    }
    .mobile-card-metrics span {
        color: var(--muted); display: block; font-size: 10px; font-weight: 800;
        letter-spacing: 0.05em; text-transform: uppercase;
    }
    .mobile-card-metrics strong {
        color: var(--text); display: block; font-size: 14px; font-weight: 850; margin-top: 3px;
    }

    /* ─── Badges ─── */
    .badge-thu, .badge-chi, .badge-paid, .badge-unpaid, .badge-settled, .badge-open {
        border-radius: 6px; display: inline-block; font-size: 11px;
        font-weight: 700; padding: 4px 12px; text-align: center; white-space: nowrap;
    }
    .badge-thu { background: var(--green-bg); color: var(--green-text); }
    .badge-chi { background: var(--red-bg); color: var(--red-text); }
    .badge-paid { background: var(--green-bg); color: var(--green-text); }
    .badge-unpaid { background: var(--orange-bg); color: var(--orange); }
    .badge-settled { background: var(--blue-bg); color: #1d4ed8; }
    .badge-open { background: #f3f4f6; color: var(--muted); }

    /* ─── Pagination ─── */
    .pagination-label {
        color: var(--muted); font-size: 13px; font-weight: 600;
        text-align: center; line-height: 44px;
    }

    /* ─── Form Card ─── */
    .st-key-form_card > div[data-testid="stVerticalBlockBorderWrapper"] > div {
        border: 1px solid var(--border) !important; border-radius: var(--radius) !important;
        box-shadow: var(--shadow);
    }
    div[data-testid="stForm"] {
        background: var(--surface); border: 1px solid var(--border);
        border-radius: var(--radius); padding: 24px; box-shadow: var(--shadow);
    }
    .form-head {
        border-bottom: 1px solid var(--border); margin-bottom: 20px; padding-bottom: 14px;
    }
    .form-title {
        font-size: 16px; font-weight: 800; color: var(--text);
        letter-spacing: 0.02em; text-transform: uppercase;
    }
    .form-hint { font-size: 12px; color: var(--muted); font-weight: 500; margin-top: 4px; }

    .form-total {
        display: flex; justify-content: space-between; align-items: center;
        background: var(--primary); border-radius: var(--radius-sm);
        padding: 0 20px; min-height: 56px; margin: 16px 0 18px;
        position: relative; overflow: hidden;
    }
    .form-total::before {
        content: ""; position: absolute; right: -30px; top: -20px;
        width: 100px; height: 100px; background: rgba(255,255,255,0.06);
        border-radius: 50%;
    }
    .form-total span {
        color: rgba(255,255,255,0.7); font-size: 12px; font-weight: 700;
        text-transform: uppercase; letter-spacing: 0.05em; z-index: 1;
    }
    .form-total strong { color: #fff; font-size: 20px; font-weight: 800; z-index: 1; }

    /* ─── Input Styles ─── */
    div[data-testid="stSelectbox"] label, div[data-testid="stTextInput"] label,
    div[data-testid="stDateInput"] label, div[data-testid="stNumberInput"] label,
    div[data-testid="stCheckbox"] label {
        color: var(--muted); font-size: 12px; font-weight: 700;
        letter-spacing: 0.04em; text-transform: uppercase;
    }
    /* Keep form radio label styling but NOT sidebar */
    .block-container div[data-testid="stRadio"] label {
        color: var(--muted); font-size: 12px; font-weight: 700;
        letter-spacing: 0.04em; text-transform: uppercase;
    }

    div[data-baseweb="select"] > div, div[data-testid="stTextInput"] input,
    div[data-testid="stNumberInput"] input, div[data-testid="stDateInput"] input {
        background: var(--surface); border: 1px solid var(--border);
        border-radius: var(--radius-sm); color: var(--text); min-height: 42px;
    }
    div[data-baseweb="select"] > div:focus-within, div[data-testid="stTextInput"] input:focus,
    div[data-testid="stNumberInput"] input:focus, div[data-testid="stDateInput"] input:focus {
        border-color: var(--blue); box-shadow: 0 0 0 3px rgba(59,130,246,0.1);
    }
    input[type=number]::-webkit-inner-spin-button,
    input[type=number]::-webkit-outer-spin-button {
        -webkit-appearance: none; margin: 0;
    }
    input[type=number] { -moz-appearance: textfield; }

    /* Transaction type toggle — ONLY inside forms, NOT sidebar */
    .block-container div[data-testid="stRadio"] div[role="radiogroup"] {
        display: grid !important; grid-template-columns: 1fr 1fr !important; gap: 0 !important;
    }
    .block-container div[data-testid="stRadio"] div[role="radiogroup"] label {
        align-items: center; background: var(--surface);
        border: 1px solid var(--border) !important; border-radius: 0 !important;
        justify-content: center; min-height: 40px; padding: 0 10px;
        box-shadow: none !important;
    }
    .block-container div[data-testid="stRadio"] div[role="radiogroup"] label:first-child {
        border-radius: var(--radius-sm) 0 0 var(--radius-sm) !important; color: var(--green);
    }
    .block-container div[data-testid="stRadio"] div[role="radiogroup"] label:nth-child(2) {
        border-radius: 0 var(--radius-sm) var(--radius-sm) 0 !important;
        color: var(--red); margin-left: -1px;
    }
    .block-container div[data-testid="stRadio"] div[role="radiogroup"] label p {
        font-size: 13px; font-weight: 700; text-transform: uppercase;
    }
    .block-container div[data-testid="stRadio"] div[role="radiogroup"] label:first-child:has(input:checked) {
        background: #f0fdf4; box-shadow: inset 0 0 0 2px var(--green) !important;
    }
    .block-container div[data-testid="stRadio"] div[role="radiogroup"] label:nth-child(2):has(input:checked) {
        background: #fef2f2; box-shadow: inset 0 0 0 2px var(--red) !important;
    }

    /* ─── Buttons ─── */
    div[data-testid="stButton"] button, div[data-testid="stForm"] button {
        background: var(--surface); border: 1px solid var(--border);
        border-radius: var(--radius-sm); color: var(--text);
        font-size: 13px; font-weight: 600; min-height: 40px;
    }
    div[data-testid="stButton"] button:hover, div[data-testid="stForm"] button:hover {
        background: var(--border-light); border-color: #d1d5db;
    }
    div[data-testid="stButton"] button[kind="primary"],
    div[data-testid="stForm"] button[kind="primaryFormSubmit"] {
        background: var(--primary); border-color: var(--primary);
        color: #fff; font-weight: 700; min-height: 44px;
    }
    div[data-testid="stButton"] button[kind="primary"]:hover,
    div[data-testid="stForm"] button[kind="primaryFormSubmit"]:hover {
        background: #1f2937; border-color: #1f2937;
    }

    /* Filter preset buttons */
    .st-key-filter_bar div[data-testid="stButton"] button {
        border-radius: 20px; min-height: 36px;
    }
    .st-key-filter_bar div[data-testid="stButton"] button[kind="primary"] { min-height: 36px; }

    /* Popover actions */
    div[data-testid="stPopover"] button { min-height: 36px; border-radius: var(--radius-sm); }
    div[data-testid="stPopover"] div[data-testid="stButton"] button { justify-content: flex-start; }
    div[data-testid="stPopover"] div[data-testid="stButton"] button[kind="primary"] {
        background: var(--red); border-color: var(--red); min-height: 36px;
    }
    div[data-testid="stPopover"] div[data-testid="stButton"] button[kind="primary"]:hover {
        background: #b91c1c; border-color: #b91c1c;
    }

    /* ─── Dialog ─── */
    div[data-testid="stDialog"] { border-radius: var(--radius) !important; }
    div[data-testid="stDialog"] div[data-testid="stForm"] { box-shadow: none; padding: 8px 0 0; }

    div[data-testid="stAlert"] { border-radius: var(--radius-sm); }
    hr { border-color: var(--border-light); margin: 0; }
    .stButton > button { width: 100%; }

    @media (max-width: 980px) {
        .block-container { max-width: 100%; padding: 0 12px 32px; }
        .st-key-app_toolbar {
            margin: 0 -12px 18px; padding: 12px 12px 0;
        }
        .st-key-app_toolbar div[data-testid="stHorizontalBlock"] {
            flex-wrap: wrap; gap: 8px;
        }
        .st-key-app_toolbar div[data-testid="column"] {
            flex: 1 1 44% !important; min-width: 138px !important;
        }
        .topbar-brand {
            font-size: 18px; padding-top: 2px; overflow-wrap: anywhere;
        }
        .topbar-icons { display: none; }
        .topbar-divider { margin: 10px -12px 0; }

        .page-title { font-size: 22px; margin-bottom: 16px; }
        .summary-card { min-height: 96px; padding: 16px; }
        .summary-icon { height: 34px; width: 34px; }
        .summary-amount { font-size: 21px; margin-top: 12px; }
        .summary-currency { font-size: 12px; }

        .st-key-filter_bar div[data-testid="stHorizontalBlock"],
        .st-key-table_card div[data-testid="stHorizontalBlock"],
        .st-key-form_card div[data-testid="stHorizontalBlock"] {
            flex-wrap: wrap; gap: 8px;
        }
        .st-key-filter_bar div[data-testid="column"] {
            flex: 1 1 30% !important; min-width: 96px !important;
        }
        .st-key-form_card div[data-testid="column"],
        .st-key-table_card div[data-testid="column"] {
            min-width: 0 !important;
        }

        .st-key-desktop_table_view { display: none !important; }
        .st-key-mobile_card_list { display: block; }
        [class*="st-key-mobile_tx_"] {
            margin-bottom: 12px;
        }
        [class*="st-key-mobile_tx_"] > div[data-testid="stVerticalBlockBorderWrapper"] > div {
            border: 1px solid var(--border) !important;
            border-radius: var(--radius) !important;
            box-shadow: var(--shadow);
            padding: 12px !important;
        }
        .st-key-table_card > div[data-testid="stVerticalBlockBorderWrapper"] > div,
        .st-key-form_card > div[data-testid="stVerticalBlockBorderWrapper"] > div,
        .st-key-filter_bar > div[data-testid="stVerticalBlockBorderWrapper"] > div {
            padding: 12px !important;
        }
        .section-header { margin-bottom: 12px; padding-bottom: 12px; }
        .section-header span { font-size: 13px; }
        .section-header small { font-size: 11px; }

        .unpaid-summary,
        .selected-export-summary {
            align-items: flex-start; flex-direction: column; gap: 6px;
            margin: 12px 0; padding: 12px;
        }
        .unpaid-summary strong,
        .selected-export-summary strong { font-size: 20px; }
        .report-metrics {
            grid-template-columns: 1fr; gap: 10px; margin-bottom: 12px;
        }
        .report-metrics > div { padding: 16px; }
        .report-metrics span { margin-bottom: 10px; }
        .report-metrics strong { font-size: 21px; }

        .form-title { font-size: 15px; }
        .form-total { min-height: 52px; padding: 0 14px; }
        .form-total strong { font-size: 18px; }

        div[data-testid="stDialog"] > div {
            width: calc(100vw - 20px) !important;
        }
    }
</style>
"""
