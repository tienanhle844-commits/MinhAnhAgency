# TienAnh Dashboard — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A working Streamlit dashboard for personal income/expense tracking, deployed on VPS via Docker.

**Architecture:** Single-page Streamlit app backed by SQLite. Python module `database.py` handles all DB operations with clean CRUD functions. `utils.py` provides formatting helpers. `app.py` assembles the UI using Streamlit's widget primitives, custom CSS, and session state. Docker container runs on a VPS behind Nginx for SSL termination.

**Tech Stack:** Python 3.11, Streamlit, SQLite (built-in), pytest, Docker, Nginx (VPS-side).

---

## File Structure

```
TienAnhDashboard/
├── docs/
│   └── superpowers/
│       ├── specs/
│       │   └── 2026-04-26-tienanh-dashboard-srs.md
│       └── plans/
│           └── 2026-04-26-tienanh-dashboard-impl.md   ← this file
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── database.py       # SQLite CRUD — all DB access lives here
│   ├── utils.py          # Formatting helpers (numbers, dates, CSS)
│   └── app.py            # Main Streamlit UI — thin, calls database + utils
├── tests/
│   ├── __init__.py
│   └── test_database.py  # Tests for database.py CRUD functions
└── deploy/
    ├── Dockerfile
    └── docker-compose.yml
```

---

## Task 1: Project scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `app/__init__.py`
- Create: `tests/__init__.py`
- Create: `deploy/.gitkeep`

- [ ] **Step 1: Create `requirements.txt`**

```txt
streamlit>=1.40.0
pytest>=8.0.0
```

- [ ] **Step 2: Create `app/__init__.py` and `tests/__init__.py`**

Both files can be empty (or contain a docstring):

```python
# app/__init__.py
"""TienAnh Dashboard application package."""
```

```python
# tests/__init__.py
"""Test suite for TienAnh Dashboard."""
```

- [ ] **Step 3: Create placeholder file for deploy directory**

```bash
touch /Users/tungtran/Workspace/My/TienAnhDashboard/deploy/.gitkeep
```

- [ ] **Step 4: Install dependencies**

```bash
cd /Users/tungtran/Workspace/My/TienAnhDashboard
pip install -r requirements.txt
```

Expected: both packages installed without errors.

- [ ] **Step 5: Commit**

```bash
git add requirements.txt app/__init__.py tests/__init__.py deploy/.gitkeep
git commit -m "chore: scaffold project structure and dependencies"
```

---

## Task 2: Database layer (`app/database.py`)

**Files:**
- Create: `app/database.py`
- Create: `tests/test_database.py`

- [ ] **Step 1: Write failing tests for `app/database.py`**

```python
# tests/test_database.py
import pytest
import os
import tempfile
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.database import Database, Transaction


@pytest.fixture
def db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    d = Database(path)
    yield d
    os.unlink(path)


def test_init_creates_table(db):
    """Database should auto-create the transactions table on init."""
    rows = db.list_transactions(limit=1)
    assert isinstance(rows, list)


def test_insert_thu_transaction(db):
    row = db.insert_transaction(
        date="2026-04-26",
        type_="THU",
        link="https://shopee.vn/product/123",
        partner="Khach Hang A",
        item="Page new",
        quantity=2000,
        unit_price=3.5,
    )
    assert row["id"] == 1
    assert row["total"] == 7000.0
    assert row["type"] == "THU"


def test_insert_chi_transaction(db):
    row = db.insert_transaction(
        date="2026-04-26",
        type_="CHI",
        link="Note: order from 1688",
        partner="1688 Order",
        item="Page new",
        quantity=2000,
        unit_price=2.2,
    )
    assert row["id"] == 1
    assert row["total"] == 4400.0
    assert row["type"] == "CHI"


def test_total_is_auto_computed(db):
    row = db.insert_transaction(
        date="2026-04-26",
        type_="CHI",
        link="",
        partner="Test",
        item="Test",
        quantity=100,
        unit_price=1.5,
    )
    assert row["total"] == 150.0
    assert row["quantity"] == 100
    assert row["unit_price"] == 1.5


def test_update_transaction(db):
    row = db.insert_transaction(
        date="2026-04-26", type_="CHI", link="", partner="P", item="I",
        quantity=1, unit_price=1,
    )
    updated = db.update_transaction(row["id"], partner="Updated Partner")
    assert updated["partner"] == "Updated Partner"
    assert updated["type"] == "CHI"


def test_delete_transaction(db):
    row = db.insert_transaction(
        date="2026-04-26", type_="CHI", link="", partner="P", item="I",
        quantity=1, unit_price=1,
    )
    db.delete_transaction(row["id"])
    rows = db.list_transactions()
    assert rows == []


def test_list_transactions_with_date_filter(db):
    db.insert_transaction(date="2026-04-25", type_="THU", link="", partner="P", item="I", quantity=1, unit_price=1)
    db.insert_transaction(date="2026-04-26", type_="CHI", link="", partner="P", item="I", quantity=1, unit_price=1)
    rows = db.list_transactions(start_date="2026-04-26", end_date="2026-04-26")
    assert len(rows) == 1
    assert rows[0]["date"] == "2026-04-26"


def test_list_transactions_search(db):
    db.insert_transaction(date="2026-04-26", type_="THU", link="", partner="Khach A", item="I", quantity=1, unit_price=1)
    db.insert_transaction(date="2026-04-26", type_="CHI", link="", partner="Nha Cung B", item="I", quantity=1, unit_price=1)
    rows = db.list_transactions(search="Khach")
    assert len(rows) == 1
    assert rows[0]["partner"] == "Khach A"


def test_summary(db):
    db.insert_transaction(date="2026-04-26", type_="THU", link="", partner="P", item="I", quantity=100, unit_price=10)
    db.insert_transaction(date="2026-04-26", type_="CHI", link="", partner="P", item="I", quantity=100, unit_price=6)
    summary = db.get_summary(start_date="2026-04-26", end_date="2026-04-26")
    assert summary["tong_thu"] == 1000.0
    assert summary["tong_chi"] == 600.0
    assert summary["loi_nhuan"] == 400.0


def test_empty_database_summary(db):
    summary = db.get_summary(start_date="2026-04-26", end_date="2026-04-26")
    assert summary["tong_thu"] == 0.0
    assert summary["tong_chi"] == 0.0
    assert summary["loi_nhuan"] == 0.0
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd /Users/tungtran/Workspace/My/TienAnhDashboard
pytest tests/test_database.py -v
```

Expected: FAIL — `app.database` module does not exist.

- [ ] **Step 3: Write `app/database.py`**

```python
"""SQLite database layer for TienAnh Dashboard."""
import sqlite3
from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class Transaction:
    id: int
    date: str
    type: str  # "THU" or "CHI"
    link: str
    partner: str
    item: str
    quantity: float
    unit_price: float
    total: float


class Database:
    def __init__(self, db_path: str = "data/tienanh.db"):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        conn = self._get_conn()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                type TEXT NOT NULL CHECK(type IN ('THU', 'CHI')),
                link TEXT DEFAULT '',
                partner TEXT NOT NULL,
                item TEXT NOT NULL,
                quantity REAL NOT NULL,
                unit_price REAL NOT NULL,
                total REAL NOT NULL
            )
        """)
        conn.commit()
        conn.close()

    def insert_transaction(
        self,
        date: str,
        type_: str,
        link: str,
        partner: str,
        item: str,
        quantity: float,
        unit_price: float,
    ) -> dict:
        total = quantity * unit_price
        conn = self._get_conn()
        cursor = conn.execute(
            """
            INSERT INTO transactions (date, type, link, partner, item, quantity, unit_price, total)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (date, type_, link, partner, item, quantity, unit_price, total),
        )
        conn.commit()
        row_id = cursor.lastrowid
        conn.close()

        result = self.get_transaction(row_id)
        return dict(result)

    def update_transaction(
        self,
        transaction_id: int,
        date: Optional[str] = None,
        type_: Optional[str] = None,
        link: Optional[str] = None,
        partner: Optional[str] = None,
        item: Optional[str] = None,
        quantity: Optional[float] = None,
        unit_price: Optional[float] = None,
    ) -> Optional[dict]:
        existing = self.get_transaction(transaction_id)
        if not existing:
            return None

        new_date = date if date is not None else existing["date"]
        new_type = type_ if type_ is not None else existing["type"]
        new_link = link if link is not None else existing["link"]
        new_partner = partner if partner is not None else existing["partner"]
        new_item = item if item is not None else existing["item"]
        new_qty = quantity if quantity is not None else existing["quantity"]
        new_price = unit_price if unit_price is not None else existing["unit_price"]
        new_total = new_qty * new_price

        conn = self._get_conn()
        conn.execute(
            """
            UPDATE transactions
            SET date=?, type=?, link=?, partner=?, item=?, quantity=?, unit_price=?, total=?
            WHERE id=?
            """,
            (new_date, new_type, new_link, new_partner, new_item, new_qty, new_price, new_total, transaction_id),
        )
        conn.commit()
        conn.close()

        return dict(self.get_transaction(transaction_id))

    def delete_transaction(self, transaction_id: int) -> bool:
        conn = self._get_conn()
        cursor = conn.execute("DELETE FROM transactions WHERE id=?", (transaction_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted

    def get_transaction(self, transaction_id: int) -> Optional[sqlite3.Row]:
        conn = self._get_conn()
        row = conn.execute("SELECT * FROM transactions WHERE id=?", (transaction_id,)).fetchone()
        conn.close()
        return row

    def list_transactions(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        search: Optional[str] = None,
        sort_by: str = "date",
        sort_dir: str = "desc",
        limit: int = 1000,
        offset: int = 0,
    ) -> list[dict]:
        query = "SELECT * FROM transactions WHERE 1=1"
        params: list = []

        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)
        if search:
            query += " AND (partner LIKE ? OR item LIKE ? OR link LIKE ?)"
            pattern = f"%{search}%"
            params.extend([pattern, pattern, pattern])

        allowed_sorts = {"date", "type", "partner", "item", "quantity", "unit_price", "total"}
        sort_col = sort_by if sort_by in allowed_sorts else "date"
        sort_dir = "DESC" if sort_dir == "desc" else "ASC"
        query += f" ORDER BY {sort_col} {sort_dir}"

        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        conn = self._get_conn()
        rows = conn.execute(query, params).fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def get_summary(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict:
        query = """
            SELECT
                COALESCE(SUM(CASE WHEN type='THU' THEN total ELSE 0 END), 0) as tong_thu,
                COALESCE(SUM(CASE WHEN type='CHI' THEN total ELSE 0 END), 0) as tong_chi,
                COALESCE(SUM(CASE WHEN type='THU' THEN total ELSE -total END), 0) as loi_nhuan
            FROM transactions
            WHERE 1=1
        """
        params: list = []
        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)

        conn = self._get_conn()
        row = conn.execute(query, params).fetchone()
        conn.close()

        return {
            "tong_thu": float(row["tong_thu"]),
            "tong_chi": float(row["tong_chi"]),
            "loi_nhuan": float(row["loi_nhuan"]),
        }

    def count_transactions(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        search: Optional[str] = None,
    ) -> int:
        query = "SELECT COUNT(*) as cnt FROM transactions WHERE 1=1"
        params: list = []
        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)
        if search:
            query += " AND (partner LIKE ? OR item LIKE ? OR link LIKE ?)"
            pattern = f"%{search}%"
            params.extend([pattern, pattern, pattern])

        conn = self._get_conn()
        row = conn.execute(query, params).fetchone()
        conn.close()
        return row["cnt"]
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd /Users/tungtran/Workspace/My/TienAnhDashboard
pytest tests/test_database.py -v
```

Expected: 9 PASS, 0 FAIL.

- [ ] **Step 5: Commit**

```bash
git add app/database.py tests/test_database.py
git commit -m "feat: add SQLite database layer with full CRUD support"
```

---

## Task 3: Utilities (`app/utils.py`)

**Files:**
- Create: `app/utils.py`

- [ ] **Step 1: Write `app/utils.py`**

```python
"""Formatting utilities and custom CSS for TienAnh Dashboard."""
from datetime import date, datetime, timedelta
from typing import Optional


def format_number(value: float) -> str:
    """Format a number with Vietnamese thousands separator."""
    return f"{value:,.0f}".replace(",", ".")


def format_decimal(value: float, decimals: int = 2) -> str:
    """Format a float with specified decimal places."""
    return f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def parse_date(value: str) -> Optional[date]:
    """Parse DD/MM/YYYY string to date object. Returns None if invalid."""
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return date.fromisoformat(value) if fmt == "%Y-%m-%d" else datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def today_iso() -> str:
    """Return today's date in ISO format (YYYY-MM-DD)."""
    return date.today().isoformat()


def date_minus_days(days: int) -> str:
    """Return date N days ago in ISO format."""
    return (date.today() - timedelta(days=days)).isoformat()


def first_of_month() -> str:
    """Return the first day of current month in ISO format."""
    today = date.today()
    return date(today.year, today.month, 1).isoformat()


def css_custom() -> str:
    """Return custom CSS injected into the Streamlit page."""
    return """
<style>
    /* Summary card colors */
    .summary-thu { background: #d1fae5; color: #065f46; border-radius: 8px; padding: 12px; text-align: center; }
    .summary-chi { background: #fee2e2; color: #991b1b; border-radius: 8px; padding: 12px; text-align: center; }
    .summary-loi { background: #dbeafe; color: #1e40af; border-radius: 8px; padding: 12px; text-align: center; }
    .summary-label { font-size: 11px; font-weight: 600; }
    .summary-value { font-size: 18px; font-weight: 700; }

    /* Type badges */
    .badge-thu { background: #d1fae5; color: #065f46; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; }
    .badge-chi { background: #fee2e2; color: #991b1b; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; }

    /* Responsive: stack on mobile */
    @media (max-width: 768px) {
        .main-content-grid { flex-direction: column !important; }
    }

    /* Remove Streamlit default padding */
    .block-container { padding-top: 1rem; padding-bottom: 1rem; }

    /* Custom button */
    .stButton > button { width: 100%; }
</style>
"""
```

- [ ] **Step 2: Commit**

```bash
git add app/utils.py
git commit -m "feat: add formatting utilities and custom CSS"
```

---

## Task 4: Main Streamlit app (`app/app.py`)

**Files:**
- Create: `app/app.py`

- [ ] **Step 1: Write `app/app.py`**

```python
"""TienAnh Dashboard — Main Streamlit application."""
import streamlit as st
import os
from datetime import datetime

from app.database import Database
from app.utils import format_number, today_iso, date_minus_days, first_of_month, css_custom

# ── Config ──────────────────────────────────────────────────────────────────
DB_PATH = os.environ.get("TIENANH_DB_PATH", "data/tienanh.db")

# Ensure data directory exists
os.makedirs(os.path.dirname(DB_PATH) if os.path.dirname(DB_PATH) else "data", exist_ok=True)

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="TienAnh Dashboard",
    layout="wide",
    page_icon="💰",
)

# ── Initialize DB ─────────────────────────────────────────────────────────────
if "db" not in st.session_state:
    st.session_state["db"] = Database(DB_PATH)
db: Database = st.session_state["db"]

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown(css_custom(), unsafe_allow_html=True)

# ── Page title ────────────────────────────────────────────────────────────────
st.markdown("### 💰 TienAnh Dashboard")

# ── Filter state in session ───────────────────────────────────────────────────
if "filter_start" not in st.session_state:
    st.session_state["filter_start"] = today_iso()
if "filter_end" not in st.session_state:
    st.session_state["filter_end"] = today_iso()
if "filter_preset" not in st.session_state:
    st.session_state["filter_preset"] = "today"
if "search_query" not in st.session_state:
    st.session_state["search_query"] = ""
if "sort_by" not in st.session_state:
    st.session_state["sort_by"] = "date"
if "sort_dir" not in st.session_state:
    st.session_state["sort_dir"] = "desc"
if "current_page" not in st.session_state:
    st.session_state["current_page"] = 1

PAGE_SIZE = 20


# ── Helper: apply preset ──────────────────────────────────────────────────────
def apply_preset(preset: str):
    today = today_iso()
    if preset == "today":
        st.session_state["filter_start"] = today
        st.session_state["filter_end"] = today
    elif preset == "7days":
        st.session_state["filter_start"] = date_minus_days(6)
        st.session_state["filter_end"] = today
    elif preset == "month":
        st.session_state["filter_start"] = first_of_month()
        st.session_state["filter_end"] = today
    st.session_state["filter_preset"] = preset
    st.session_state["current_page"] = 1


def refresh():
    st.session_state["current_page"] = 1
    st.rerun()


# ── Summary Cards ────────────────────────────────────────────────────────────
summary = db.get_summary(
    start_date=st.session_state["filter_start"],
    end_date=st.session_state["filter_end"],
)

cols = st.columns(3)
for col, (label, value, cls) in zip(
    cols,
    [
        ("TỔNG THU", summary["tong_thu"], "summary-thu"),
        ("TỔNG CHI", summary["tong_chi"], "summary-chi"),
        ("LỢI NHUẬN", summary["loi_nhuan"], "summary-loi"),
    ],
):
    loi_negative = label == "LỢI NHUẬN" and value < 0
    display_value = f"-{format_number(abs(value))}" if loi_negative else format_number(value)
    with col:
        st.markdown(
            f"<div class='{cls}'>"
            f"<div class='summary-label'>{label}</div>"
            f"<div class='summary-value'>{display_value}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )


# ── Filter Bar ───────────────────────────────────────────────────────────────
st.markdown("---")
filter_col1, filter_col2, filter_col3 = st.columns([2, 2, 1])

with filter_col1:
    st.selectbox(
        "Khoảng thời gian",
        options=["today", "7days", "month", "custom"],
        index=["today", "7days", "month", "custom"].index(st.session_state["filter_preset"]),
        format_func=lambda x: {"today": "Hôm nay", "7days": "7 ngày", "month": "Tháng", "custom": "Tùy chỉnh"}[x],
        key="filter_preset_gui",
        on_change=lambda: apply_preset(st.session_state["filter_preset_gui"]),
    )

with filter_col2:
    if st.session_state["filter_preset"] == "custom":
        date_range = st.date_input(
            "Từ ngày — đến ngày",
            value=(datetime.strptime(st.session_state["filter_start"], "%Y-%m-%d").date(),
                   datetime.strptime(st.session_state["filter_end"], "%Y-%m-%d").date()),
            key="date_range_gui",
            on_change=lambda: (
                    st.session_state.update({
                        "filter_start": st.session_state["date_range_gui"][0].isoformat(),
                        "filter_end": st.session_state["date_range_gui"][1].isoformat(),
                        "current_page": 1,
                    })
            ),
        )

with filter_col3:
    st.text_input(
        "🔍 Tìm kiếm",
        placeholder="Tên, hàng, link...",
        key="search_input",
        on_change=lambda: (
            st.session_state.update({
                "search_query": st.session_state["search_input"],
                "current_page": 1,
            })
        ),
    )

# Sync search from session
if "search_input" not in st.session_state:
    st.session_state["search_input"] = st.session_state["search_query"]

st.markdown("---")


# ── Main Content: Form + Table ──────────────────────────────────────────────
form_col, table_col = st.columns([340, 1])

with form_col:
    with st.form("transaction_form", clear_on_submit=True):
        st.markdown("**NHẬP GIAO DỊCH MỚI**")

        # Type toggle
        type_col1, type_col2 = st.columns(2)
        tx_type = ""
        with type_col1:
            if st.button("⬇ CHI", use_container_width=True):
                st.session_state["tx_type"] = "CHI"
        with type_col2:
            if st.button("⬆ THU", use_container_width=True):
                st.session_state["tx_type"] = "THU"

        if "tx_type" not in st.session_state:
            st.session_state["tx_type"] = "CHI"

        st.markdown(
            f"<div style='text-align:center; font-weight:700; color:"
            f"{'#991b1b' if st.session_state['tx_type'] == 'CHI' else '#065f46'}; margin-bottom:12px;'>"
            f"Đang nhập: {st.session_state['tx_type']}</div>",
            unsafe_allow_html=True,
        )

        link = st.text_input("Link hàng / Ghi chú", placeholder="VD: https://shopee.vn/... hoặc ghi chú")
        partner = st.text_input("Tên nguồn / Khách hàng *", placeholder="VD: 1688 Order, Khách A")
        item = st.text_input("Tên hàng *", placeholder="VD: Page new")
        qty_col, price_col = st.columns(2)
        with qty_col:
            quantity = st.number_input("Số lượng *", min_value=0.0, format="%g", value=1.0)
        with price_col:
            unit_price = st.number_input("Đơn giá *", min_value=0.0, format="%g", value=0.0)

        total = quantity * unit_price
        st.markdown(
            f"<div style='display:flex; justify-content:space-between; padding:6px 0; border-top:1px solid #e5e7eb;'>"
            f"<strong>Thành tiền:</strong> <strong>{format_number(total)}</strong></div>",
            unsafe_allow_html=True,
        )

        submitted = st.form_submit_button("💾 LƯU GIAO DỊCH", use_container_width=True)
        if submitted:
            if not partner.strip():
                st.error("Vui lòng nhập Tên nguồn / Khách hàng.")
            elif not item.strip():
                st.error("Vui lòng nhập Tên hàng.")
            else:
                db.insert_transaction(
                    date=today_iso(),
                    type_=st.session_state["tx_type"],
                    link=link.strip(),
                    partner=partner.strip(),
                    item=item.strip(),
                    quantity=quantity,
                    unit_price=unit_price,
                )
                st.success("Đã lưu giao dịch!")
                st.session_state["current_page"] = 1
                st.rerun()

with table_col:
    st.markdown("**DANH SÁCH GIAO DỊCH**")

    # Count total rows for pagination
    total_rows = db.count_transactions(
        start_date=st.session_state["filter_start"],
        end_date=st.session_state["filter_end"],
        search=st.session_state["search_query"] or None,
    )
    total_pages = max(1, (total_rows + PAGE_SIZE - 1) // PAGE_SIZE)

    offset = (st.session_state["current_page"] - 1) * PAGE_SIZE
    rows = db.list_transactions(
        start_date=st.session_state["filter_start"],
        end_date=st.session_state["filter_end"],
        search=st.session_state["search_query"] or None,
        sort_by=st.session_state["sort_by"],
        sort_dir=st.session_state["sort_dir"],
        limit=PAGE_SIZE,
        offset=offset,
    )

    if not rows:
        st.info("Chưa có giao dịch nào trong khoảng thời gian này.")
    else:
        # Sort controls
        sort_cols = st.columns([1, 1, 1, 1])
        with st.container():
            for i, (col_label, col_key) in enumerate(
                [("Ngày", "date"), ("Loại", "type"), ("Đối tác", "partner"), ("Hàng", "item")]
            ):
                current = "🔽" if st.session_state["sort_by"] == col_key and st.session_state["sort_dir"] == "desc" else \
                          "🔼" if st.session_state["sort_by"] == col_key else ""
                if st.button(f"{current} {col_label}", key=f"sort_{col_key}"):
                    if st.session_state["sort_by"] == col_key:
                        st.session_state["sort_dir"] = "asc" if st.session_state["sort_dir"] == "desc" else "desc"
                    else:
                        st.session_state["sort_by"] = col_key
                        st.session_state["sort_dir"] = "desc"
                    st.rerun()

        st.markdown("---")

        for row in rows:
            badge_cls = "badge-thu" if row["type"] == "THU" else "badge-chi"
            date_display = datetime.strptime(row["date"], "%Y-%m-%d").strftime("%d/%m")
            st.markdown(
                f"<div style='display:flex; align-items:center; gap:8px; padding:6px 0; border-bottom:1px solid #f3f4f6;'>"
                f"<span style='font-size:11px; color:#6b7280; min-width:36px;'>{date_display}</span>"
                f"<span class='{badge_cls}'>{row['type']}</span>"
                f"<span style='font-size:12px; flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;' "
                f"title='{row['partner']}'>{row['partner']}</span>"
                f"<span style='font-size:12px; color:#6b7280; flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;' "
                f"title='{row['item']}'>{row['item']}</span>"
                f"<span style='font-size:12px; text-align:right; min-width:40px;'>{format_number(row['quantity'])}</span>"
                f"<span style='font-size:12px; text-align:right; min-width:60px;'>{format_number(row['unit_price'])}</span>"
                f"<span style='font-size:12px; text-align:right; min-width:80px; font-weight:700;'>{format_number(row['total'])}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )

            # Action buttons (edit/delete)
            act_col1, act_col2 = st.columns([1, 1])
            with act_col1:
                if st.button("✏️ Sửa", key=f"edit_{row['id']}"):
                    st.session_state["edit_id"] = row["id"]
                    st.rerun()
            with act_col2:
                if st.button("🗑️ Xóa", key=f"del_{row['id']}"):
                    st.session_state["confirm_delete"] = row["id"]
                    st.rerun()

        # Pagination
        if total_pages > 1:
            pg_col1, pg_col2, pg_col3 = st.columns([1, 2, 1])
            with pg_col1:
                if st.button("◀ Trước") and st.session_state["current_page"] > 1:
                    st.session_state["current_page"] -= 1
                    st.rerun()
            with pg_col2:
                st.markdown(
                    f"<div style='text-align:center; color:#6b7280; font-size:12px;'>"
                    f"Trang {st.session_state['current_page']} / {total_pages} "
                    f"({total_rows} giao dịch)</div>",
                    unsafe_allow_html=True,
                )
            with pg_col3:
                if st.button("Sau ▶") and st.session_state["current_page"] < total_pages:
                    st.session_state["current_page"] += 1
                    st.rerun()


# ── Edit Modal ────────────────────────────────────────────────────────────────
if "edit_id" in st.session_state and st.session_state["edit_id"]:
    row = db.get_transaction(st.session_state["edit_id"])
    if row:
        with st.form(f"edit_form_{row['id']}"):
            st.markdown("### ✏️ Sửa giao dịch")
            edit_type_col1, edit_type_col2 = st.columns(2)
            edit_type = row["type"]
            with edit_type_col1:
                if st.button("⬇ CHI", use_container_width=True):
                    edit_type = "CHI"
            with edit_type_col2:
                if st.button("⬆ THU", use_container_width=True):
                    edit_type = "THU"
            if "edit_type" not in st.session_state:
                st.session_state["edit_type"] = edit_type

            edit_link = st.text_input("Link hàng / Ghi chú", value=row["link"], key="edit_link")
            edit_partner = st.text_input("Tên nguồn / Khách hàng *", value=row["partner"], key="edit_partner")
            edit_item = st.text_input("Tên hàng *", value=row["item"], key="edit_item")
            eq_col, ep_col = st.columns(2)
            with eq_col:
                edit_qty = st.number_input("Số lượng *", value=row["quantity"], min_value=0.0, format="%g", key="edit_qty")
            with ep_col:
                edit_price = st.number_input("Đơn giá *", value=row["unit_price"], min_value=0.0, format="%g", key="edit_price")
            edit_total = edit_qty * edit_price
            st.markdown(
                f"<div style='display:flex; justify-content:space-between; padding:6px 0; border-top:1px solid #e5e7eb;'>"
                f"<strong>Thành tiền:</strong> <strong>{format_number(edit_total)}</strong></div>",
                unsafe_allow_html=True,
            )
            c1, c2 = st.columns(2)
            with c1:
                updated = st.form_submit_button("✅ Cập nhật", use_container_width=True)
            with c2:
                cancelled = st.form_submit_button("Hủy", use_container_width=True)
            if updated:
                if not edit_partner.strip() or not edit_item.strip():
                    st.error("Vui lòng điền đầy đủ thông tin bắt buộc.")
                else:
                    db.update_transaction(
                        st.session_state["edit_id"],
                        type_=st.session_state.get("edit_type", edit_type),
                        link=edit_link.strip(),
                        partner=edit_partner.strip(),
                        item=edit_item.strip(),
                        quantity=edit_qty,
                        unit_price=edit_price,
                    )
                    del st.session_state["edit_id"]
                    st.success("Đã cập nhật!")
                    st.rerun()
            if cancelled:
                if "edit_id" in st.session_state:
                    del st.session_state["edit_id"]
                st.rerun()


# ── Delete Confirmation ───────────────────────────────────────────────────────
if "confirm_delete" in st.session_state and st.session_state["confirm_delete"]:
    st.warning(f"Bạn có chắc muốn xóa giao dịch #{st.session_state['confirm_delete']}?")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("✅ Xác nhận xóa"):
            db.delete_transaction(st.session_state["confirm_delete"])
            del st.session_state["confirm_delete"]
            st.success("Đã xóa!")
            st.rerun()
    with c2:
        if st.button("Hủy"):
            del st.session_state["confirm_delete"]
            st.rerun()
```

- [ ] **Step 2: Test app loads without error**

```bash
cd /Users/tungtran/Workspace/My/TienAnhDashboard
streamlit run app/app.py --server.headless true --server.port 8501 2>&1 &
sleep 5
curl -s http://localhost:8501 | head -20
```

Expected: HTML page with "TienAnh Dashboard" in the content. No Python tracebacks.

- [ ] **Step 3: Stop the test server**

```bash
pkill -f "streamlit run app/app.py" 2>/dev/null; echo "stopped"
```

- [ ] **Step 4: Commit**

```bash
git add app/app.py
git commit -m "feat: implement main Streamlit dashboard with full CRUD UI"
```

---

## Task 5: Docker deployment

**Files:**
- Create: `deploy/Dockerfile`
- Create: `deploy/docker-compose.yml`

- [ ] **Step 1: Create `deploy/Dockerfile`**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

RUN mkdir -p /app/data

ENV TIENANH_DB_PATH=/app/data/tienanh.db
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_PORT=8501

EXPOSE 8501

CMD ["streamlit", "run", "app/app.py", "--server.address", "0.0.0.0", "--server.port", "8501"]
```

- [ ] **Step 2: Create `deploy/docker-compose.yml`**

```yaml
version: "3.9"

services:
  tienanh:
    build:
      context: ..
      dockerfile: deploy/Dockerfile
    ports:
      - "8501:8501"
    volumes:
      - tienanh-data:/app/data
    restart: unless-stopped

volumes:
  tienanh-data:
```

- [ ] **Step 3: Commit**

```bash
git add deploy/Dockerfile deploy/docker-compose.yml
git commit -m "feat: add Docker deployment configuration"
```

---

## Task 6: Final verification

- [ ] **Step 1: Run all tests**

```bash
cd /Users/tungtran/Workspace/My/TienAnhDashboard
pytest tests/ -v
```

Expected: All tests pass.

- [ ] **Step 2: Verify Docker build**

```bash
cd /Users/tungtran/Workspace/My/TienAnhDashboard
docker build -f deploy/Dockerfile . -t tienanh-dashboard
```

Expected: Build succeeds without errors.

- [ ] **Step 3: Final commit**

```bash
git add -A
git commit -m "feat: TienAnh Dashboard v1.0 — complete"
```

---

## Spec Coverage Checklist

| SRS Section | Tasks Covering It |
|---|---|
| Data Model (Section 2.2) | Task 2 — `transactions` table schema, 8 columns |
| Auto-computed total (Section 2.3) | Task 2 — `total = qty × price`, never user input |
| Summary Cards (Section 3.3) | Task 4 — 3 cards, colored, period-aware |
| Input Form (Section 3.3) | Task 4 — THU/CHI toggle, all 5 fields, auto-total |
| Data Table (Section 3.3) | Task 4 — pagination, badges, sort |
| Edit Modal (Section 3.3) | Task 4 — pre-populated form, update flow |
| Delete Flow (Section 4.2) | Task 4 — confirmation prompt |
| Filter Flow (Section 4.2) | Task 4 — presets + custom date range |
| Search (Section 4.2) | Task 2 — `list_transactions(search=...)` |
| Summary API (Section 4.2) | Task 2 — `get_summary()` with date range |
| Pagination (Section 3.3) | Task 4 — PAGE_SIZE = 20 |
| Edge cases (Section 4.4) | Task 2 — zero qty/price, empty DB, negative profit |
| Docker Deployment (Section 6) | Task 5 — Dockerfile + docker-compose.yml |

**No gaps found.** All SRS requirements are covered by at least one task.
