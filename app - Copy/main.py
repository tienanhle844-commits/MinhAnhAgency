"""TienAnh Dashboard - Streamlit application."""
import hashlib
import hmac
import os
import sys
import time
from datetime import datetime
from html import escape
from io import BytesIO

_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)

import streamlit as st

from app.database import Database
from app.utils import css_custom, date_minus_days, format_number, today_iso

DB_PATH = os.environ.get("TIENANH_DB_PATH", "data/tienanh.db")
PAGE_SIZE = 50
APP_NAME = "Quản Lý Thu Chi Minh Anh"
LOGIN_APP_NAME = "Minh Anh Shop"
APP_USER = os.environ.get("TIENANH_APP_USER", "MinhAnhShop")
APP_PASSWORD = os.environ.get("TIENANH_APP_PASSWORD", "")
APP_PASSWORD_HASH = os.environ.get("TIENANH_APP_PASSWORD_HASH", "").strip().lower()
AUTH_TOKEN_PARAM = "auth"
AUTH_TOKEN_TTL_SECONDS = 60 * 60 * 24 * 30
PAGE_PARAM = "page"
PAGE_KEYS = ("Dashboard", "Transactions", "Reports", "Settings")
SELECTED_IDS_KEY = "selected_transaction_ids"

TYPE_LABELS = {"THU": "Bán Hàng", "CHI": "Nhập Hàng"}
PAY_LABELS = {
    "CHUA_THANH_TOAN": "Chưa thanh toán",
    "DA_THANH_TOAN": "Đã thanh toán",
}
SETTLEMENT_LABELS = {
    True: "Đã tất toán",
    False: "Chưa tất toán",
}
STATUS_FILTER_LABELS = {
    "all": "Tất cả hóa đơn",
    "paid_unsettled": "Đã thanh toán chưa tất toán",
    "unpaid": "Chưa thanh toán",
}

os.makedirs(os.path.dirname(DB_PATH) if os.path.dirname(DB_PATH) else "data", exist_ok=True)
st.set_page_config(page_title=APP_NAME, layout="wide", page_icon="💰", initial_sidebar_state="collapsed")
st.markdown(css_custom(), unsafe_allow_html=True)

if "db" not in st.session_state:
    st.session_state["db"] = Database(DB_PATH)
db: Database = st.session_state["db"]


def _password_matches(password: str) -> bool:
    if APP_PASSWORD_HASH:
        digest = hashlib.sha256(password.encode("utf-8")).hexdigest()
        return hmac.compare_digest(digest, APP_PASSWORD_HASH)
    if APP_PASSWORD:
        return hmac.compare_digest(password, APP_PASSWORD)
    return False


def _username_matches(username: str) -> bool:
    return hmac.compare_digest(username.strip().casefold(), APP_USER.casefold())


def _auth_secret() -> bytes:
    if APP_PASSWORD_HASH:
        return APP_PASSWORD_HASH.encode("utf-8")
    return hashlib.sha256(APP_PASSWORD.encode("utf-8")).hexdigest().encode("utf-8")


def _make_auth_token() -> str:
    expires_at = int(time.time()) + AUTH_TOKEN_TTL_SECONDS
    payload = f"{APP_USER}:{expires_at}"
    signature = hmac.new(_auth_secret(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}:{signature}"


def _read_query_value(name: str, default: str = "") -> str:
    value = st.query_params.get(name, default)
    if isinstance(value, list):
        return value[0] if value else default
    return value or default


def _read_auth_token() -> str:
    return _read_query_value(AUTH_TOKEN_PARAM)


def _valid_auth_token(token: str) -> bool:
    try:
        username, expires_at, signature = token.rsplit(":", 2)
        expires_at_int = int(expires_at)
    except (ValueError, TypeError):
        return False

    if expires_at_int < int(time.time()):
        return False
    if not _username_matches(username):
        return False

    payload = f"{username}:{expires_at}"
    expected = hmac.new(_auth_secret(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)


def _store_auth_token() -> None:
    st.query_params[AUTH_TOKEN_PARAM] = _make_auth_token()


def _clear_auth_token() -> None:
    if AUTH_TOKEN_PARAM in st.query_params:
        del st.query_params[AUTH_TOKEN_PARAM]


def _initial_page() -> str:
    page_key = _read_query_value(PAGE_PARAM, "Dashboard")
    return page_key if page_key in PAGE_KEYS else "Dashboard"


def _set_active_page(page_key: str) -> None:
    if page_key not in PAGE_KEYS:
        page_key = "Dashboard"
    st.session_state["active_page"] = page_key
    st.session_state["current_page"] = 1
    st.query_params[PAGE_PARAM] = page_key


def _require_login() -> None:
    if st.session_state.get("authenticated", False):
        return

    if _valid_auth_token(_read_auth_token()):
        st.session_state["authenticated"] = True
        st.session_state["login_error"] = ""
        return

    st.markdown(
        f"""
        <div class="login-shell">
            <div class="login-brand">{LOGIN_APP_NAME}</div>
            <div class="login-subtitle">Đăng nhập để quản lý hóa đơn</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not APP_PASSWORD and not APP_PASSWORD_HASH:
        st.error("Chưa cấu hình mật khẩu đăng nhập cho ứng dụng.")
        st.info("Cần đặt biến môi trường TIENANH_APP_PASSWORD_HASH hoặc TIENANH_APP_PASSWORD.")
        st.stop()

    with st.container(border=True, key="login_card"):
        with st.form("login_form"):
            st.markdown(
                f"""
                <div class="login-account">
                    <span>Tài khoản</span>
                    <strong>{APP_USER}</strong>
                </div>
                """,
                unsafe_allow_html=True,
            )
            password = st.text_input("Mật khẩu", value="", type="password")
            submitted = st.form_submit_button("Đăng nhập", type="primary", use_container_width=True)

        if submitted:
            if _password_matches(password):
                st.session_state["authenticated"] = True
                st.session_state["login_error"] = ""
                _store_auth_token()
                st.rerun()
            st.session_state["login_error"] = "Sai mật khẩu."

        if st.session_state.get("login_error"):
            st.error(st.session_state["login_error"])

    st.stop()


def _h(value) -> str:
    return escape("" if value is None else str(value), quote=True)


def _is_settled(row: dict) -> bool:
    return bool(row.get("settlement_id"))


def _settlement_class(row: dict) -> str:
    return "badge-settled" if _is_settled(row) else "badge-open"


def _settlement_label(row: dict) -> str:
    return SETTLEMENT_LABELS[_is_settled(row)]


def _d(value: str):
    return datetime.strptime(value, "%Y-%m-%d").date()


def _date_text(value: str | None) -> str:
    return _d(value or today_iso()).strftime("%Y/%m/%d")


def _parse_date_text(value: str) -> tuple[str, str | None]:
    text = (value or "").strip()
    if not text:
        return today_iso(), "Vui lòng nhập ngày."
    normalized = text.replace(".", "/").replace("-", "/")
    for date_format in ("%Y/%m/%d", "%d/%m/%Y"):
        try:
            parsed = datetime.strptime(normalized, date_format).date()
            return parsed.isoformat(), None
        except ValueError:
            pass
    return today_iso(), "Ngày không hợp lệ. Nhập theo dạng YYYY/MM/DD."


def _sel(transaction_id: int) -> str:
    return f"sel_{transaction_id}"


def _mobile_sel(transaction_id: int) -> str:
    return f"mobile_sel_{transaction_id}"


def _store_selected_transaction_ids(transaction_ids) -> None:
    st.session_state[SELECTED_IDS_KEY] = sorted({int(transaction_id) for transaction_id in transaction_ids})


def _selected_transaction_ids() -> list[int]:
    selected: set[int] = set()
    for transaction_id in st.session_state.get(SELECTED_IDS_KEY, []):
        try:
            selected.add(int(transaction_id))
        except (TypeError, ValueError):
            continue
    _store_selected_transaction_ids(selected)
    return st.session_state[SELECTED_IDS_KEY]


def _clear_selected_transactions(transaction_ids: list[int] | None = None) -> None:
    if transaction_ids is None:
        ids = _selected_transaction_ids()
        _store_selected_transaction_ids([])
    else:
        ids = [int(transaction_id) for transaction_id in transaction_ids]
        selected = set(_selected_transaction_ids())
        selected.difference_update(ids)
        _store_selected_transaction_ids(selected)
    for transaction_id in ids:
        st.session_state.pop(_sel(int(transaction_id)), None)
        st.session_state.pop(_mobile_sel(int(transaction_id)), None)


def _sync_transaction_selection(transaction_id: int, key: str) -> None:
    transaction_id = int(transaction_id)
    selected = set(_selected_transaction_ids())
    checked = bool(st.session_state.get(key, False))
    if checked:
        selected.add(transaction_id)
    else:
        selected.discard(transaction_id)
    _store_selected_transaction_ids(selected)
    st.session_state[_sel(transaction_id)] = checked
    st.session_state[_mobile_sel(transaction_id)] = checked


for key, value in {
    "filter_start": today_iso(),
    "filter_end": today_iso(),
    "filter_preset": "today",
    "search_query": "",
    "search_input": "",
    "active_page": _initial_page(),
    "sort_by": "created_at",
    "sort_dir": "desc",
    "current_page": 1,
    "edit_id": None,
    "confirm_delete": None,
    "confirm_undo_settlement": None,
    "show_new_dialog": False,
    "flash": "",
    "type_filter": "all",
    "status_filter": "all",
    SELECTED_IDS_KEY: [],
}.items():
    st.session_state.setdefault(key, value)

if st.session_state["active_page"] not in PAGE_KEYS:
    _set_active_page("Dashboard")

_require_login()


def _preset(preset: str) -> None:
    today = today_iso()
    if preset == "today":
        st.session_state.update(filter_start=today, filter_end=today)
    elif preset in {"week", "3days"}:
        preset = "week"
        st.session_state.update(filter_start=date_minus_days(6), filter_end=today)
    _clear_selected_transactions()
    st.session_state.update(filter_preset=preset, current_page=1)


if st.session_state["filter_preset"] == "3days":
    _preset("week")
elif st.session_state["filter_preset"] not in {"today", "week", "all", "custom"}:
    _preset("today")


def _start() -> str | None:
    return None if st.session_state["filter_preset"] == "all" else st.session_state["filter_start"]


def _end() -> str | None:
    return None if st.session_state["filter_preset"] == "all" else st.session_state["filter_end"]


def _type_filter() -> str | None:
    value = st.session_state.get("type_filter", "all")
    return None if value == "all" else value


def _status_filter() -> str | None:
    value = st.session_state.get("status_filter", "all")
    return None if value == "all" else value


def _sync_search() -> None:
    st.session_state["search_query"] = st.session_state.get("search_input", "")
    _clear_selected_transactions()
    st.session_state["current_page"] = 1


def _select_all(ids: list[int], key: str) -> None:
    checked = bool(st.session_state.get(key, False))
    selected = set(_selected_transaction_ids())
    for transaction_id in ids:
        transaction_id = int(transaction_id)
        if checked:
            selected.add(transaction_id)
        else:
            selected.discard(transaction_id)
        st.session_state[_sel(transaction_id)] = checked
        st.session_state[_mobile_sel(transaction_id)] = checked
    _store_selected_transaction_ids(selected)


def _input_number(value: float) -> str:
    numeric = float(value or 0)
    return str(int(numeric)) if numeric.is_integer() else str(numeric).replace(".", ",")


def _parse_number(raw: str, *, thousand_shortcut: bool = False) -> tuple[float, str | None]:
    text = (raw or "").strip().lower()
    if not text:
        return 0.0, None

    compact = (
        text.replace("vnd", "")
        .replace("đ", "")
        .replace("d", "")
        .replace(" ", "")
    )
    multiplier = 1
    if compact.endswith("k"):
        multiplier = 1000
        compact = compact[:-1]

    if "." in compact and "," in compact:
        if compact.rfind(",") > compact.rfind("."):
            compact = compact.replace(".", "").replace(",", ".")
        else:
            compact = compact.replace(",", "")
    elif "," in compact:
        parts = compact.split(",")
        if len(parts) > 1 and all(len(part) == 3 for part in parts[1:]):
            compact = "".join(parts)
        else:
            compact = compact.replace(",", ".")
    elif "." in compact:
        parts = compact.split(".")
        if len(parts) > 1 and all(len(part) == 3 for part in parts[1:]):
            compact = "".join(parts)

    try:
        value = float(compact) * multiplier
    except ValueError:
        return 0.0, "Vui lòng nhập số hợp lệ."

    if value < 0:
        return 0.0, "Không nhập số âm."
    if thousand_shortcut and multiplier == 1 and 0 < value < 1000:
        value *= 1000
    return value, None


def _clear_form_state(form_key: str) -> None:
    for suffix in "date type payment_status link partner item quantity unit_price".split():
        st.session_state.pop(f"{form_key}_{suffix}", None)


page = st.session_state["active_page"]
if _read_query_value(PAGE_PARAM) != page:
    st.query_params[PAGE_PARAM] = page

with st.container(key="app_toolbar"):
    if page == "Transactions":
        top_col, search_col, icon_col = st.columns([2, 1.2, 0.3], vertical_alignment="center")
        with top_col:
            st.markdown(f"<div class='topbar-brand'>{APP_NAME}</div>", unsafe_allow_html=True)
        with search_col:
            st.text_input(
                "Search",
                placeholder="🔍 Tìm khách hàng, hàng hóa, ghi chú...",
                key="search_input",
                label_visibility="collapsed",
                on_change=_sync_search,
            )
        with icon_col:
            st.markdown("<div class='topbar-icons'>🔔  👤</div>", unsafe_allow_html=True)
    else:
        top_col, icon_col = st.columns([2.7, 0.3], vertical_alignment="center")
        with top_col:
            st.markdown(f"<div class='topbar-brand'>{APP_NAME}</div>", unsafe_allow_html=True)
        with icon_col:
            st.markdown("<div class='topbar-icons'>🔔  👤</div>", unsafe_allow_html=True)

    nav_items = [
        ("Dashboard", "Dashboard"),
        ("Transactions", "Transactions"),
        ("Reports", "Reports"),
        ("Settings", "Settings"),
    ]
    nav_cols = st.columns([0.9, 1.05, 0.85, 0.85, 2.2, 0.9], vertical_alignment="center")
    for nav_col, (page_key, label) in zip(nav_cols[:4], nav_items):
        with nav_col:
            if st.button(
                label,
                key=f"top_nav_{page_key}",
                type="primary" if page == page_key else "secondary",
                use_container_width=True,
            ):
                _set_active_page(page_key)
                st.rerun()
    with nav_cols[-1]:
        if st.button("Đăng xuất", key="top_logout_button", use_container_width=True):
            st.session_state["authenticated"] = False
            st.session_state["login_error"] = ""
            _clear_auth_token()
            st.rerun()

    st.markdown("<div class='topbar-divider'></div>", unsafe_allow_html=True)


def _render_transaction_form(
    form_key: str,
    title: str,
    submit_label: str,
    *,
    init_type: str = "CHI",
    init_link: str = "",
    init_partner: str = "",
    init_item: str = "",
    init_qty: float = 1.0,
    init_price: float = 0.0,
    init_pay: str = "CHUA_THANH_TOAN",
    init_date: str | None = None,
    cancel: bool = False,
) -> dict | None:
    if st.session_state.pop(f"{form_key}_rst", False):
        _clear_form_state(form_key)

    st.markdown(
        f"""
        <div class='form-head'>
            <div class='form-title'>{_h(title)}</div>
            <div class='form-hint'>Tổng tiền cập nhật ngay khi nhập số lượng và đơn giá</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    date_value = st.text_input(
        "Ngày",
        value=_date_text(init_date),
        placeholder="2026/04/29",
        key=f"{form_key}_date",
    )
    transaction_type = st.radio(
        "Loại giao dịch",
        ["THU", "CHI"],
        index=["THU", "CHI"].index(init_type),
        format_func=lambda value: TYPE_LABELS[value],
        horizontal=True,
        key=f"{form_key}_type",
    )
    payment_status = st.selectbox(
        "Thanh toán",
        ["CHUA_THANH_TOAN", "DA_THANH_TOAN"],
        index=0 if init_pay == "CHUA_THANH_TOAN" else 1,
        format_func=lambda value: PAY_LABELS[value],
        key=f"{form_key}_payment_status",
    )
    link = st.text_input(
        "Link hàng / Ghi chú",
        value=init_link,
        placeholder="Nhập ghi chú...",
        key=f"{form_key}_link",
    )
    partner = st.text_input(
        "Tên nguồn / Khách hàng *",
        value=init_partner,
        placeholder="Khách hàng A",
        key=f"{form_key}_partner",
    )
    item = st.text_input(
        "Tên hàng *",
        value=init_item,
        placeholder="Sản phẩm X",
        key=f"{form_key}_item",
    )

    qty_col, price_col = st.columns(2)
    with qty_col:
        qty_text = st.text_input(
            "Số lượng *",
            value=_input_number(init_qty),
            placeholder="1",
            key=f"{form_key}_quantity",
        )
    with price_col:
        price_text = st.text_input(
            "Đơn giá *",
            value=_input_number(init_price),
            placeholder="19 = 19.000",
            key=f"{form_key}_unit_price",
        )

    selected_date, date_error = _parse_date_text(date_value)
    quantity, quantity_error = _parse_number(qty_text)
    unit_price, price_error = _parse_number(price_text, thousand_shortcut=True)
    total = 0 if quantity_error or price_error else quantity * unit_price
    st.markdown(
        f"<div class='form-total'><span>Thành tiền</span><strong>{format_number(total)} đ</strong></div>",
        unsafe_allow_html=True,
    )

    if cancel:
        submit_col, cancel_col = st.columns([2, 1])
        with submit_col:
            submitted = st.button(submit_label, type="primary", use_container_width=True, key=f"{form_key}_submit")
        with cancel_col:
            cancelled = st.button("Hủy", use_container_width=True, key=f"{form_key}_cancel")
    else:
        submitted = st.button(submit_label, type="primary", use_container_width=True, key=f"{form_key}_submit")
        cancelled = False

    if cancelled:
        return {"action": "cancel"}
    if not submitted:
        return None

    return {
        "action": "submit",
        "date": selected_date,
        "type": transaction_type,
        "link": link.strip(),
        "partner": partner.strip(),
        "item": item.strip(),
        "quantity": quantity,
        "unit_price": unit_price,
        "payment_status": payment_status,
        "date_error": date_error,
        "quantity_error": quantity_error,
        "price_error": price_error,
        "form_key": form_key,
    }


def _valid_form_result(result: dict) -> bool:
    if result.get("date_error"):
        st.error(f"Ngày: {result['date_error']}")
        return False
    if result.get("quantity_error"):
        st.error(f"Số lượng: {result['quantity_error']}")
        return False
    if result.get("price_error"):
        st.error(f"Đơn giá: {result['price_error']}")
        return False
    if not result["partner"]:
        st.error("Vui lòng nhập Tên đối tác.")
        return False
    if not result["item"]:
        st.error("Vui lòng nhập Tên hàng.")
        return False
    return True


def _save_new_transaction(result: dict | None) -> None:
    if not result or result["action"] != "submit":
        return
    if not _valid_form_result(result):
        return
    db.insert_transaction(
        date=result["date"],
        type_=result["type"],
        link=result["link"],
        partner=result["partner"],
        item=result["item"],
        quantity=result["quantity"],
        unit_price=result["unit_price"],
        payment_status=result["payment_status"],
    )
    st.session_state[f"{result['form_key']}_rst"] = True
    st.session_state["show_new_dialog"] = False
    st.session_state["flash"] = "✅ Đã lưu hóa đơn."
    st.rerun()


def _dismiss_new() -> None:
    st.session_state["show_new_dialog"] = False


def _dismiss_edit() -> None:
    st.session_state["edit_id"] = None


def _dismiss_delete() -> None:
    st.session_state["confirm_delete"] = None


def _dismiss_undo_settlement() -> None:
    st.session_state["confirm_undo_settlement"] = None


@st.dialog("Thêm giao dịch mới", width="large", on_dismiss=_dismiss_new)
def _new_dialog() -> None:
    result = _render_transaction_form(
        "new_dialog",
        "Giao dịch mới",
        "💾 Lưu giao dịch",
        init_date=today_iso(),
        cancel=True,
    )
    if result and result["action"] == "cancel":
        st.session_state["show_new_dialog"] = False
        st.rerun()
    _save_new_transaction(result)


@st.dialog("Sửa giao dịch", width="large", on_dismiss=_dismiss_edit)
def _edit_dialog(row: dict) -> None:
    result = _render_transaction_form(
        f"edit_{row['id']}",
        f"Sửa giao dịch #{row['id']}",
        "Cập nhật",
        init_date=row["date"],
        init_type=row["type"],
        init_link=row["link"],
        init_partner=row["partner"],
        init_item=row["item"],
        init_qty=row["quantity"],
        init_price=row["unit_price"],
        init_pay=row.get("payment_status", "CHUA_THANH_TOAN"),
        cancel=True,
    )
    if not result:
        return
    if result["action"] == "cancel":
        st.session_state["edit_id"] = None
        st.rerun()
    if not _valid_form_result(result):
        return
    db.update_transaction(
        row["id"],
        date=result["date"],
        type_=result["type"],
        link=result["link"],
        partner=result["partner"],
        item=result["item"],
        quantity=result["quantity"],
        unit_price=result["unit_price"],
        payment_status=result["payment_status"],
    )
    st.session_state["edit_id"] = None
    st.session_state["flash"] = "✅ Đã cập nhật."
    st.rerun()


@st.dialog("Xóa giao dịch", on_dismiss=_dismiss_delete)
def _delete_dialog(transaction_id: int) -> None:
    st.warning(f"Bạn có chắc muốn xóa giao dịch #{transaction_id}?")
    confirm_col, cancel_col = st.columns(2)
    with confirm_col:
        if st.button("Xác nhận xóa", type="primary", use_container_width=True):
            db.delete_transaction(transaction_id)
            st.session_state["confirm_delete"] = None
            st.session_state["flash"] = "✅ Đã xóa."
            st.rerun()
    with cancel_col:
        if st.button("Hủy", use_container_width=True):
            st.session_state["confirm_delete"] = None
            st.rerun()


@st.dialog("Hủy tất toán", on_dismiss=_dismiss_undo_settlement)
def _undo_settlement_dialog(settlement_id: int) -> None:
    settlement = db.get_settlement(settlement_id)
    if not settlement:
        st.warning("Lần tất toán này không còn tồn tại.")
        st.session_state["confirm_undo_settlement"] = None
        if st.button("Đóng", use_container_width=True):
            st.rerun()
        return

    invoice_count = int(settlement["invoice_count"] or 0)
    profit = float(settlement.get("profit_total", settlement.get("total_amount", 0)) or 0)
    st.warning(
        f"Hủy tất toán lần #{settlement_id}? "
        f"{invoice_count} hóa đơn sẽ chuyển về trạng thái Chưa tất toán."
    )
    st.markdown(
        f"""
        <div class="selected-export-summary">
            <div>
                <span>Lợi nhuận đã ghi nhận</span>
                <small>{_format_settlement_time(settlement.get("settled_at"))}</small>
            </div>
            <strong>{format_number(profit)} đ</strong>
        </div>
        """,
        unsafe_allow_html=True,
    )
    confirm_col, cancel_col = st.columns(2)
    with confirm_col:
        if st.button("Xác nhận hủy", type="primary", use_container_width=True):
            result = db.undo_settlement(settlement_id)
            st.session_state["confirm_undo_settlement"] = None
            if result["removed"]:
                st.session_state["flash"] = (
                    f"Đã hủy tất toán lần #{settlement_id}. "
                    f"{result['invoice_count']} hóa đơn đã về Chưa tất toán."
                )
            else:
                st.session_state["flash"] = "Lần tất toán này không còn tồn tại."
            st.rerun()
    with cancel_col:
        if st.button("Giữ lại", use_container_width=True):
            st.session_state["confirm_undo_settlement"] = None
            st.rerun()


def _sort_header(label: str, sort_key: str, key: str) -> None:
    active = st.session_state["sort_by"] == sort_key
    arrow = " ↓" if st.session_state["sort_dir"] == "desc" else " ↑"
    if st.button(f"{label}{arrow if active else ''}", key=key, use_container_width=True):
        if active:
            st.session_state["sort_dir"] = "asc" if st.session_state["sort_dir"] == "desc" else "desc"
        else:
            st.session_state["sort_by"] = sort_key
            st.session_state["sort_dir"] = "desc"
        st.session_state["current_page"] = 1
        st.rerun()


def _render_table_header(columns, headers: list[tuple[str, str | None]], *, sortable: bool) -> None:
    header_cols = st.columns(columns, vertical_alignment="center")
    for col, (label, sort_key) in zip(header_cols, headers):
        with col:
            if sortable and sort_key:
                _sort_header(label, sort_key, f"sort_{sort_key}_{len(headers)}")
            else:
                st.markdown(f"<div class='table-header'>{_h(label)}</div>", unsafe_allow_html=True)
    st.markdown("<div class='table-divider'></div>", unsafe_allow_html=True)


def _excel_export_filename() -> str:
    return f"hoa-don-minh-anh-{datetime.now().strftime('%Y%m%d-%H%M%S')}.xlsx"


def _build_excel_export(rows: list[dict]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Hoa don"

    header_fill = PatternFill("solid", fgColor="111827")
    header_font = Font(color="FFFFFF", bold=True)
    title_font = Font(color="111827", bold=True, size=16)
    muted_font = Font(color="6B7280")
    total_fill = PatternFill("solid", fgColor="F3F4F6")
    border = Border(bottom=Side(style="thin", color="E5E7EB"))

    columns = [
        "STT",
        "Ngày",
        "Loại",
        "Thanh toán",
        "Đối tác",
        "Hàng",
        "Ghi chú / Link",
        "SL",
        "Đơn giá",
        "Thành tiền",
    ]

    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(columns))
    sheet.cell(row=1, column=1).value = "Xuất Hóa Đơn"
    sheet.cell(row=1, column=1).font = title_font
    sheet.cell(row=1, column=1).alignment = Alignment(horizontal="center")

    sheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(columns))
    sheet.cell(row=2, column=1).value = f"Ngày xuất: {datetime.now().strftime('%d/%m/%Y %H:%M')} | Số hóa đơn: {len(rows)}"
    sheet.cell(row=2, column=1).font = muted_font
    sheet.cell(row=2, column=1).alignment = Alignment(horizontal="center")

    for column_index, title in enumerate(columns, start=1):
        cell = sheet.cell(row=4, column=column_index)
        cell.value = title
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
        cell.border = border

    total_amount = 0.0
    for row_index, row in enumerate(rows, start=1):
        total = float(row["total"] or 0)
        total_amount += total
        values = [
            row_index,
            _d(row["date"]).strftime("%d/%m/%Y"),
            TYPE_LABELS[row["type"]],
            PAY_LABELS[row.get("payment_status", "CHUA_THANH_TOAN")],
            row["partner"],
            row["item"],
            row.get("link", ""),
            float(row["quantity"] or 0),
            float(row["unit_price"] or 0),
            total,
        ]
        sheet.append(values)

    first_data_row = 5
    last_data_row = sheet.max_row
    for row in sheet.iter_rows(min_row=first_data_row, max_row=last_data_row):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(vertical="center")
        row[7].alignment = Alignment(horizontal="right")
        row[8].number_format = '#,##0'
        row[8].alignment = Alignment(horizontal="right")
        row[9].number_format = '#,##0'
        row[9].alignment = Alignment(horizontal="right")
        row[9].font = Font(bold=True, color="059669")

    total_row = sheet.max_row + 2
    sheet.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=9)
    label_cell = sheet.cell(row=total_row, column=1)
    label_cell.value = f"Tổng cộng {len(rows)} hóa đơn"
    label_cell.fill = total_fill
    label_cell.font = Font(bold=True, color="111827")
    label_cell.alignment = Alignment(horizontal="right")

    amount_cell = sheet.cell(row=total_row, column=10)
    amount_cell.value = total_amount
    amount_cell.number_format = '#,##0'
    amount_cell.fill = total_fill
    amount_cell.font = Font(bold=True, color="111827", size=13)
    amount_cell.alignment = Alignment(horizontal="right")

    widths = [8, 14, 14, 18, 26, 26, 34, 10, 14, 16]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width

    sheet.freeze_panes = "A5"
    sheet.sheet_view.showGridLines = False

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return output.getvalue()


def _render_desktop_transactions(
    rows: list[dict],
    columns: list[float],
    headers: list[tuple[str, str | None]],
    *,
    sortable: bool,
    allow_bulk: bool,
    allow_actions: bool,
) -> None:
    with st.container(key="desktop_table_view"):
        _render_desktop_transactions(
            rows,
            columns,
            headers,
            sortable=sortable,
            allow_bulk=allow_bulk,
            allow_actions=allow_actions,
        )

    with st.container(key="mobile_card_list"):
        _render_mobile_transactions(rows, allow_bulk=allow_bulk, allow_actions=allow_actions)


def _render_mobile_transactions(rows: list[dict], *, allow_bulk: bool, allow_actions: bool) -> None:
    for row in rows:
        can_select = allow_bulk and not _is_settled(row)
        badge_class = "badge-thu" if row["type"] == "THU" else "badge-chi"
        total_class = "thu" if row["type"] == "THU" else "chi"
        payment_status = row.get("payment_status", "CHUA_THANH_TOAN")
        payment_class = "badge-paid" if payment_status == "DA_THANH_TOAN" else "badge-unpaid"
        display_date = _d(row["date"]).strftime("%d/%m/%Y")
        display_time = _format_transaction_time(row)
        note_html = f"<div class='mobile-card-note'>{_h(row['link'])}</div>" if row.get("link") else ""

        with st.container(border=True, key=f"mobile_tx_{row['id']}"):
            head_cols = st.columns([0.16, 0.84], vertical_alignment="top") if can_select else [None, st.container()]
            if can_select:
                with head_cols[0]:
                    st.checkbox(
                        "select",
                        key=_mobile_sel(row["id"]),
                        label_visibility="collapsed",
                        on_change=_sync_transaction_selection,
                        args=(row["id"], _mobile_sel(row["id"])),
                    )
            with head_cols[1]:
                st.markdown(
                    f"""
                    <div class="mobile-card-head">
                        <div>
                            <div class="mobile-card-date">{display_date}</div>
                            <div class="mobile-card-time">{display_time}</div>
                            <div class="mobile-card-partner">{_h(row['partner'])}</div>
                        </div>
                        <div class="mobile-card-total {total_class}">{format_number(row['total'])} đ</div>
                    </div>
                    <div class="mobile-card-badges">
                        <span class="{badge_class}">{TYPE_LABELS[row['type']]}</span>
                        <span class="{payment_class}">{PAY_LABELS[payment_status]}</span>
                        <span class="{_settlement_class(row)}">{_settlement_label(row)}</span>
                    </div>
                    <div class="mobile-card-item">{_h(row['item'])}</div>
                    {note_html}
                    <div class="mobile-card-metrics">
                        <div><span>SL</span><strong>{format_number(row['quantity'])}</strong></div>
                        <div><span>Đơn giá</span><strong>{format_number(row['unit_price'])} đ</strong></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            if allow_actions:
                action_cols = st.columns(2)
                with action_cols[0]:
                    if st.button("Sửa", key=f"mobile_edit_{row['id']}", use_container_width=True):
                        st.session_state["edit_id"] = row["id"]
                        st.rerun()
                with action_cols[1]:
                    if st.button("Xóa", key=f"mobile_delete_{row['id']}", type="primary", use_container_width=True):
                        st.session_state["confirm_delete"] = row["id"]
                        st.rerun()


def _render_transactions_table(
    *,
    use_type_filter: bool = False,
    use_search: bool = True,
    allow_bulk: bool = True,
    allow_actions: bool = True,
    sortable: bool = True,
    title: str = "Danh sách giao dịch",
) -> None:
    type_filter = _type_filter() if use_type_filter else None
    status_filter = _status_filter() if use_type_filter else None
    search_term = (st.session_state["search_query"] or None) if use_search else None
    total_rows = db.count_transactions(
        start_date=_start(),
        end_date=_end(),
        search=search_term,
        type_filter=type_filter,
        status_filter=status_filter,
    )
    total_pages = max(1, (total_rows + PAGE_SIZE - 1) // PAGE_SIZE)
    if st.session_state["current_page"] > total_pages:
        st.session_state["current_page"] = total_pages
    offset = (st.session_state["current_page"] - 1) * PAGE_SIZE
    rows = db.list_transactions(
        start_date=_start(),
        end_date=_end(),
        search=search_term,
        type_filter=type_filter,
        status_filter=status_filter,
        sort_by=st.session_state["sort_by"],
        sort_dir=st.session_state["sort_dir"],
        limit=PAGE_SIZE,
        offset=offset,
    )

    st.markdown(
        f"<div class='section-header'><span>{_h(title)}</span><small>{total_rows} hóa đơn</small></div>",
        unsafe_allow_html=True,
    )
    if not rows:
        st.info("Chưa có giao dịch nào.")
        return

    all_ids = [row["id"] for row in rows]
    selectable_ids = [row["id"] for row in rows if not _is_settled(row)]
    selected: list[int] = []
    selected_rows: list[dict] = []
    selected_existing_ids: list[int] = []
    if allow_bulk:
        locked_ids = [row["id"] for row in rows if _is_settled(row)]
        _clear_selected_transactions(locked_ids)
        current_selected = set(_selected_transaction_ids())
        for transaction_id in selectable_ids:
            checked = transaction_id in current_selected
            st.session_state[_sel(transaction_id)] = checked
            st.session_state[_mobile_sel(transaction_id)] = checked
        selected = _selected_transaction_ids()
        loaded_selected_rows = db.get_transactions_by_ids(selected)
        locked_selected_ids = [row["id"] for row in loaded_selected_rows if _is_settled(row)]
        if locked_selected_ids:
            _clear_selected_transactions(locked_selected_ids)
            selected = [transaction_id for transaction_id in selected if transaction_id not in locked_selected_ids]
        selected_rows = [row for row in loaded_selected_rows if not _is_settled(row)]
        selected_existing_ids = [row["id"] for row in selected_rows]
        select_key = f"select_all_{hash(tuple(selectable_ids))}"
        st.session_state[select_key] = bool(selectable_ids) and all(
            transaction_id in set(selected_existing_ids) for transaction_id in selectable_ids
        )
        bulk_label_col, export_col, settle_col, paid_col, delete_col = st.columns(
            [1.2, 0.8, 0.9, 0.85, 0.7],
            vertical_alignment="center",
        )
        with bulk_label_col:
            st.checkbox(
                "Chọn tất cả trang này",
                key=select_key,
                on_change=_select_all,
                args=(selectable_ids, select_key),
                disabled=not selectable_ids,
            )
        with export_col:
            st.download_button(
                f"📤 Xuất Excel ({len(selected_rows)})",
                data=_build_excel_export(selected_rows) if selected_rows else b"",
                file_name=_excel_export_filename(),
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
                disabled=not selected_rows,
            )
        with settle_col:
            if st.button(
                f"Tất Toán ({len(selected_rows)})",
                type="primary",
                use_container_width=True,
                disabled=not selected_rows,
            ):
                settlement = db.create_settlement(selected_existing_ids)
                _clear_selected_transactions(selected)
                if settlement["created"]:
                    skipped = settlement["skipped_unpaid"] + settlement["skipped_settled"]
                    extra = f" Bỏ qua {skipped} hóa đơn không đủ điều kiện." if skipped else ""
                    st.session_state["flash"] = (
                        f"✅ Đã tất toán {settlement['invoice_count']} hóa đơn: "
                        f"{format_number(settlement['total_amount'])} đ.{extra}"
                    )
                else:
                    st.session_state["flash"] = (
                        "Chưa có hóa đơn đủ điều kiện để tất toán. "
                        "Chỉ tất toán hóa đơn đã thanh toán và chưa từng tất toán."
                    )
                st.rerun()
        with paid_col:
            if st.button(
                f"✅ Đã thanh toán ({len(selected_rows)})",
                type="primary",
                use_container_width=True,
                disabled=not selected_rows,
            ):
                db.mark_transactions_paid(selected_existing_ids)
                _clear_selected_transactions(selected)
                st.session_state["flash"] = f"✅ Đã cập nhật {len(selected_rows)} đơn."
                st.rerun()
        with delete_col:
            if st.button(
                f"🗑 Xóa ({len(selected_rows)})",
                type="primary",
                use_container_width=True,
                disabled=not selected_rows,
            ):
                deleted_count = db.delete_transactions_bulk(selected_existing_ids)
                _clear_selected_transactions(selected)
                st.session_state["flash"] = f"🗑 Đã xóa {deleted_count} giao dịch."
                st.rerun()

    if allow_bulk and allow_actions:
        columns = [0.3, 0.65, 0.62, 0.78, 0.78, 1.05, 1.2, 0.42, 0.65, 0.8, 0.36]
        headers = [
            ("Chọn", None),
            ("Ngày", "created_at"),
            ("Loại", "type"),
            ("Thanh toán", "payment_status"),
            ("Tất toán", "settled_at"),
            ("Đối tác", "partner"),
            ("Hàng", "item"),
            ("SL", "quantity"),
            ("Đơn giá", "unit_price"),
            ("Thành tiền", "total"),
            ("Thao tác", None),
        ]
    else:
        columns = [0.72, 0.65, 0.85, 0.85, 1.15, 1.42, 0.45, 0.75, 0.85]
        headers = [
            ("Ngày", "created_at"),
            ("Loại", "type"),
            ("Thanh toán", "payment_status"),
            ("Tất toán", "settled_at"),
            ("Đối tác", "partner"),
            ("Hàng", "item"),
            ("SL", "quantity"),
            ("Đơn giá", "unit_price"),
            ("Thành tiền", "total"),
        ]
    _render_table_header(columns, headers, sortable=sortable)

    for row in rows:
        badge_class = "badge-thu" if row["type"] == "THU" else "badge-chi"
        total_class = "thu" if row["type"] == "THU" else "chi"
        payment_status = row.get("payment_status", "CHUA_THANH_TOAN")
        payment_class = "badge-paid" if payment_status == "DA_THANH_TOAN" else "badge-unpaid"
        display_date = _d(row["date"]).strftime("%d/%m/%Y")
        display_time = _format_transaction_time(row)
        row_cols = st.columns(columns, vertical_alignment="center")
        col_index = 0

        if allow_bulk:
            with row_cols[col_index]:
                if _is_settled(row):
                    _clear_selected_transactions([row["id"]])
                    st.empty()
                else:
                    st.checkbox(
                        "select",
                        key=_sel(row["id"]),
                        label_visibility="collapsed",
                        on_change=_sync_transaction_selection,
                        args=(row["id"], _sel(row["id"])),
                    )
            col_index += 1

        with row_cols[col_index]:
            st.markdown(
                f"""
                <div class="table-date">
                    <span>{display_date}</span>
                    <small>{display_time}</small>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with row_cols[col_index + 1]:
            st.markdown(f"<span class='{badge_class}'>{TYPE_LABELS[row['type']]}</span>", unsafe_allow_html=True)
        with row_cols[col_index + 2]:
            st.markdown(f"<span class='{payment_class}'>{PAY_LABELS[payment_status]}</span>", unsafe_allow_html=True)
        with row_cols[col_index + 3]:
            st.markdown(f"<span class='{_settlement_class(row)}'>{_settlement_label(row)}</span>", unsafe_allow_html=True)
        with row_cols[col_index + 4]:
            st.markdown(f"<div class='table-text strong'>{_h(row['partner'])}</div>", unsafe_allow_html=True)
        with row_cols[col_index + 5]:
            note = f"<div class='table-note'>{_h(row['link'])}</div>" if row["link"] else ""
            st.markdown(f"<div class='table-text'>{_h(row['item'])}</div>{note}", unsafe_allow_html=True)
        with row_cols[col_index + 6]:
            st.markdown(f"<div class='table-number'>{format_number(row['quantity'])}</div>", unsafe_allow_html=True)
        with row_cols[col_index + 7]:
            st.markdown(f"<div class='table-number'>{format_number(row['unit_price'])}</div>", unsafe_allow_html=True)
        with row_cols[col_index + 8]:
            st.markdown(
                f"<div class='table-number table-total {total_class}'>{format_number(row['total'])}</div>",
                unsafe_allow_html=True,
            )

        if allow_actions:
            with row_cols[-1]:
                with st.popover("⋯", use_container_width=True):
                    if st.button("Sửa", key=f"edit_{row['id']}", use_container_width=True):
                        st.session_state["edit_id"] = row["id"]
                        st.rerun()
                    if st.button("Xóa", key=f"delete_{row['id']}", type="primary", use_container_width=True):
                        st.session_state["confirm_delete"] = row["id"]
                        st.rerun()
        st.markdown("<div class='table-divider'></div>", unsafe_allow_html=True)

    if allow_bulk and selected_rows:
        selected_total = sum(float(row["total"] or 0) for row in selected_rows)
        st.markdown(
            f"""
            <div class="selected-export-summary">
                <div>
                    <span>Đã chọn {len(selected_rows)} hóa đơn</span>
                    <small>Sẵn sàng xuất Excel hoặc tất toán</small>
                </div>
                <strong>{format_number(selected_total)} đ</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if total_pages > 1:
        prev_col, label_col, next_col = st.columns([1, 2, 1], vertical_alignment="center")
        with prev_col:
            if st.button("◀ Trước", use_container_width=True) and st.session_state["current_page"] > 1:
                st.session_state["current_page"] -= 1
                st.rerun()
        with label_col:
            start_row = offset + 1
            end_row = min(offset + PAGE_SIZE, total_rows)
            st.markdown(
                f"<div class='pagination-label'>Hiển thị {start_row}-{end_row} trong {total_rows}</div>",
                unsafe_allow_html=True,
            )
        with next_col:
            if st.button("Sau ▶", use_container_width=True) and st.session_state["current_page"] < total_pages:
                st.session_state["current_page"] += 1
                st.rerun()


def _render_summary_cards() -> None:
    summary = db.get_summary(start_date=_start(), end_date=_end())
    cards = [
        ("Tổng thu", "+", summary["tong_thu"], "green", "↓"),
        ("Tổng chi", "−", summary["tong_chi"], "red", "↑"),
        ("Lợi nhuận", "", summary["loi_nhuan"], "blue", "◆"),
    ]
    for col, (label, prefix, value, color, icon) in zip(st.columns(3), cards):
        sign = "-" if value < 0 else prefix
        with col:
            st.markdown(
                f"""
                <div class="summary-card">
                    <div class="summary-header">
                        <span class="summary-label">{_h(label)}</span>
                        <span class="summary-icon {color}">{icon}</span>
                    </div>
                    <div class="summary-amount">
                        {sign} {format_number(abs(value))}
                        <span class="summary-currency">VND</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_filter_bar(
    *,
    include_all: bool = False,
    include_type: bool = False,
    include_status: bool = False,
    key_prefix: str = "filter",
) -> None:
    preset_options = [("today", "Hôm nay"), ("week", "1 Tuần"), ("custom", "Tùy chọn")]
    if include_all:
        preset_options = [("today", "Hôm nay"), ("week", "1 Tuần"), ("all", "Tất cả"), ("custom", "Tùy chọn")]
    show_custom_range = st.session_state["filter_preset"] == "custom"
    column_weights = [0.55] * len(preset_options)
    if show_custom_range:
        column_weights.append(1.55)
    if include_type:
        column_weights.append(1.1)
    if include_status:
        column_weights.append(1.75)
    columns = st.columns(column_weights, vertical_alignment="center")

    for col, (preset, label) in zip(columns, preset_options):
        with col:
            if st.button(
                label,
                key=f"{key_prefix}_{preset}",
                use_container_width=True,
                type="primary" if st.session_state["filter_preset"] == preset else "secondary",
            ):
                _preset(preset)
                st.rerun()

    custom_column_index = len(preset_options)
    if show_custom_range:
        with columns[custom_column_index]:
            date_range = st.date_input(
                "Khoảng",
                value=(_d(st.session_state["filter_start"]), _d(st.session_state["filter_end"])),
                label_visibility="collapsed",
                key=f"{key_prefix}_date_range",
            )
            if isinstance(date_range, tuple) and len(date_range) == 2:
                start_date, end_date = sorted(date_range)
                start_iso, end_iso = start_date.isoformat(), end_date.isoformat()
                if start_iso != st.session_state["filter_start"] or end_iso != st.session_state["filter_end"]:
                    st.session_state.update(
                        filter_start=start_iso,
                        filter_end=end_iso,
                        filter_preset="custom",
                        current_page=1,
                    )
                    _clear_selected_transactions()
                    st.rerun()

    extra_column_index = len(preset_options) + (1 if show_custom_range else 0)

    if include_type:
        with columns[extra_column_index]:
            selected_type = st.selectbox(
                "Loại",
                ["all", "THU", "CHI"],
                index=["all", "THU", "CHI"].index(st.session_state.get("type_filter", "all")),
                format_func=lambda value: {"all": "Tất cả", "THU": "Bán Hàng", "CHI": "Nhập Hàng"}[value],
                label_visibility="collapsed",
                key=f"{key_prefix}_type",
            )
            if selected_type != st.session_state.get("type_filter", "all"):
                st.session_state["type_filter"] = selected_type
                st.session_state["current_page"] = 1
                _clear_selected_transactions()
                st.rerun()

    if include_status:
        status_column_index = extra_column_index + (1 if include_type else 0)
        with columns[status_column_index]:
            status_values = list(STATUS_FILTER_LABELS.keys())
            current_status = st.session_state.get("status_filter", "all")
            if current_status not in status_values:
                current_status = "all"
            selected_status = st.selectbox(
                "Trạng thái hóa đơn",
                status_values,
                index=status_values.index(current_status),
                format_func=lambda value: STATUS_FILTER_LABELS[value],
                label_visibility="collapsed",
                key=f"{key_prefix}_status",
            )
            if selected_status != st.session_state.get("status_filter", "all"):
                st.session_state["status_filter"] = selected_status
                st.session_state["current_page"] = 1
                _clear_selected_transactions()
                st.rerun()


def _render_flash() -> None:
    if st.session_state["flash"]:
        st.success(st.session_state["flash"])
        st.session_state["flash"] = ""


def _format_settlement_time(value: str | None) -> str:
    if not value:
        return "-"
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(value[:19], fmt).strftime("%d/%m/%Y %H:%M")
        except ValueError:
            continue
    return value


def _format_transaction_time(row: dict) -> str:
    value = row.get("created_at") or ""
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(value[:19], fmt).strftime("%H:%M")
        except ValueError:
            continue
    return "00:00"


def _render_settlement_detail(settlement_id: int) -> None:
    detail_rows = db.list_settlement_transactions(settlement_id)
    if not detail_rows:
        st.info("Lần tất toán này chưa có hóa đơn nào.")
    else:
        header_cols = st.columns([0.72, 0.66, 1.15, 1.2, 0.45, 0.72, 0.86], vertical_alignment="center")
        for col, label in zip(header_cols, ["Ngày", "Loại", "Đối tác", "Hàng", "SL", "Đơn giá", "Thành tiền"]):
            with col:
                st.markdown(f"<div class='table-header'>{label}</div>", unsafe_allow_html=True)
        st.markdown("<div class='table-divider'></div>", unsafe_allow_html=True)

        for item in detail_rows:
            total_class = "thu" if item["type"] == "THU" else "chi"
            row_cols = st.columns([0.72, 0.66, 1.15, 1.2, 0.45, 0.72, 0.86], vertical_alignment="center")
            with row_cols[0]:
                st.markdown(
                    f"""
                    <div class="table-date">
                        <span>{_d(item["date"]).strftime("%d/%m/%Y")}</span>
                        <small>{_format_transaction_time(item)}</small>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with row_cols[1]:
                badge_class = "badge-thu" if item["type"] == "THU" else "badge-chi"
                st.markdown(f"<span class='{badge_class}'>{TYPE_LABELS[item['type']]}</span>", unsafe_allow_html=True)
            with row_cols[2]:
                st.markdown(f"<div class='table-text strong'>{_h(item['partner'])}</div>", unsafe_allow_html=True)
            with row_cols[3]:
                note = f"<div class='table-note'>{_h(item['link'])}</div>" if item.get("link") else ""
                st.markdown(f"<div class='table-text'>{_h(item['item'])}</div>{note}", unsafe_allow_html=True)
            with row_cols[4]:
                st.markdown(f"<div class='table-number'>{format_number(item['quantity'])}</div>", unsafe_allow_html=True)
            with row_cols[5]:
                st.markdown(f"<div class='table-number'>{format_number(item['unit_price'])}</div>", unsafe_allow_html=True)
            with row_cols[6]:
                st.markdown(
                    f"<div class='table-number table-total {total_class}'>{format_number(item['total'])} đ</div>",
                    unsafe_allow_html=True,
                )
            st.markdown("<div class='table-divider'></div>", unsafe_allow_html=True)

    action_cols = st.columns([1, 2], vertical_alignment="center")
    with action_cols[0]:
        if st.button(f"Hủy tất toán #{settlement_id}", type="primary", key=f"undo_settlement_{settlement_id}", use_container_width=True):
            st.session_state["confirm_undo_settlement"] = settlement_id
            st.rerun()


def _render_reports() -> None:
    summary = db.get_settlement_summary()
    rows = db.list_settlements(limit=200)
    profit_total = float(summary.get("profit_total", summary.get("total_amount", 0)) or 0)
    profit_class = "thu" if profit_total >= 0 else "chi"

    st.markdown(
        f"""
        <div class="report-metrics">
            <div>
                <span>Tổng lần tất toán</span>
                <strong>{format_number(summary["settlement_count"])}</strong>
            </div>
            <div>
                <span>Tổng hóa đơn</span>
                <strong>{format_number(summary["invoice_count"])}</strong>
            </div>
            <div>
                <span>Tổng bán hàng</span>
                <strong class="thu">{format_number(summary.get("sales_total", 0))} đ</strong>
            </div>
            <div>
                <span>Tổng nhập hàng</span>
                <strong class="chi">{format_number(summary.get("purchase_total", 0))} đ</strong>
            </div>
            <div>
                <span>Lợi nhuận</span>
                <strong class="{profit_class}">{format_number(profit_total)} đ</strong>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True, key="reports_card"):
        st.markdown(
            "<div class='section-header'><span>Lịch sử tất toán</span><small>Bán Hàng - Nhập Hàng</small></div>",
            unsafe_allow_html=True,
        )
        if not rows:
            st.info("Chưa có lần tất toán nào.")
            return

        header_cols = st.columns([0.45, 0.72, 1.05, 1.05, 1.05, 1.2], vertical_alignment="center")
        for col, label in zip(
            header_cols,
            ["Lần", "Số hóa đơn", "Bán hàng", "Nhập hàng", "Lợi nhuận", "Thời gian"],
        ):
            with col:
                st.markdown(f"<div class='table-header'>{label}</div>", unsafe_allow_html=True)
        st.markdown("<div class='table-divider'></div>", unsafe_allow_html=True)

        for row in rows:
            sales_total = float(row.get("sales_total", 0) or 0)
            purchase_total = float(row.get("purchase_total", 0) or 0)
            profit = float(row.get("profit_total", row.get("total_amount", 0)) or 0)
            profit_class = "thu" if profit >= 0 else "chi"
            row_cols = st.columns([0.45, 0.72, 1.05, 1.05, 1.05, 1.2], vertical_alignment="center")
            with row_cols[0]:
                st.markdown(f"<div class='table-text strong'>#{row['id']}</div>", unsafe_allow_html=True)
            with row_cols[1]:
                st.markdown(f"<div class='table-number'>{format_number(row['invoice_count'])}</div>", unsafe_allow_html=True)
            with row_cols[2]:
                st.markdown(
                    f"<div class='table-number table-total thu'>{format_number(sales_total)} đ</div>",
                    unsafe_allow_html=True,
                )
            with row_cols[3]:
                st.markdown(
                    f"<div class='table-number table-total chi'>{format_number(purchase_total)} đ</div>",
                    unsafe_allow_html=True,
                )
            with row_cols[4]:
                st.markdown(
                    f"<div class='table-number table-total {profit_class}'>{format_number(profit)} đ</div>",
                    unsafe_allow_html=True,
                )
            with row_cols[5]:
                st.markdown(
                    f"<div class='table-muted'>{_format_settlement_time(row.get('settled_at'))}</div>",
                    unsafe_allow_html=True,
                )
            with st.expander(f"Chi tiết hóa đơn lần #{row['id']}", expanded=False):
                _render_settlement_detail(row["id"])
            st.markdown("<div class='table-divider'></div>", unsafe_allow_html=True)


if page == "Dashboard":
    st.markdown(f"<div class='page-title'>{APP_NAME}</div>", unsafe_allow_html=True)
    _render_summary_cards()
    st.write("")
    with st.container(border=True, key="filter_bar"):
        _render_filter_bar(include_all=True, key_prefix="dash_filter")
    _render_flash()
    form_col, table_col = st.columns([0.85, 1.65], gap="large")
    with form_col:
        with st.container(border=True, key="form_card"):
            result = _render_transaction_form(
                "dashboard_invoice",
                "Tạo hóa đơn",
                "💾 Lưu hóa đơn",
                init_date=today_iso(),
            )
            _save_new_transaction(result)
    with table_col:
        with st.container(border=True, key="table_card"):
            _render_transactions_table(
                use_search=False,
                allow_bulk=False,
                allow_actions=False,
                sortable=False,
                title="Hóa đơn gần đây",
            )

elif page == "Transactions":
    st.markdown("<div class='page-title'>Danh sách giao dịch</div>", unsafe_allow_html=True)

    with st.container(border=True, key="filter_bar"):
        _render_filter_bar(include_all=True, include_type=True, include_status=True, key_prefix="tx_filter")

    search_text = st.session_state["search_query"].strip()
    if search_text:
        unpaid = db.get_unpaid_customer_total(search_text, start_date=_start(), end_date=_end())
        st.markdown(
            f"""
            <div class="unpaid-summary">
                <span>Còn nợ theo tìm kiếm</span>
                <strong>{format_number(unpaid["unpaid_total"])} đ</strong>
                <small>{unpaid["unpaid_count"]} hóa đơn chưa thanh toán</small>
            </div>
            """,
            unsafe_allow_html=True,
        )

    _render_flash()
    with st.container(border=True, key="table_card"):
        _render_transactions_table(use_type_filter=True)

elif page == "Reports":
    st.markdown("<div class='page-title'>Reports</div>", unsafe_allow_html=True)
    _render_reports()

else:
    st.markdown(f"<div class='page-title'>{page}</div>", unsafe_allow_html=True)
    st.info(f"{page} sẽ được bổ sung sau.")


if st.session_state["show_new_dialog"]:
    _new_dialog()
if st.session_state["edit_id"]:
    edit_row = db.get_transaction(st.session_state["edit_id"])
    if edit_row:
        _edit_dialog(edit_row)
    else:
        st.session_state["edit_id"] = None
if st.session_state["confirm_delete"]:
    _delete_dialog(st.session_state["confirm_delete"])
if st.session_state["confirm_undo_settlement"]:
    _undo_settlement_dialog(st.session_state["confirm_undo_settlement"])
