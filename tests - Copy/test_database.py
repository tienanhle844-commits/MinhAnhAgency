# tests/test_database.py
import pytest
import os
import sqlite3
import tempfile
import sys
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.database import Database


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
    assert row["payment_status"] == "CHUA_THANH_TOAN"
    datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S")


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


def test_insert_transaction_with_payment_status(db):
    row = db.insert_transaction(
        date="2026-04-26",
        type_="THU",
        link="",
        partner="Khach Hang A",
        item="Page new",
        quantity=2,
        unit_price=500,
        payment_status="DA_THANH_TOAN",
        created_at="2026-04-26 12:34:00",
    )
    assert row["payment_status"] == "DA_THANH_TOAN"
    assert row["created_at"] == "2026-04-26 12:34:00"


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


def test_update_payment_status(db):
    row = db.insert_transaction(
        date="2026-04-26", type_="CHI", link="", partner="P", item="I",
        quantity=1, unit_price=1,
    )
    updated = db.update_transaction(row["id"], payment_status="DA_THANH_TOAN")
    assert updated["payment_status"] == "DA_THANH_TOAN"


def test_mark_transactions_paid(db):
    first = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Khach A", item="I",
        quantity=2, unit_price=100,
    )
    second = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Khach A", item="I",
        quantity=1, unit_price=50,
    )

    updated_count = db.mark_transactions_paid([first["id"], second["id"]])

    assert updated_count == 2
    assert db.get_transaction(first["id"])["payment_status"] == "DA_THANH_TOAN"
    assert db.get_transaction(second["id"])["payment_status"] == "DA_THANH_TOAN"


def test_create_settlement_uses_paid_unsettled_transactions(db):
    sale = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Khach A", item="I",
        quantity=10, unit_price=100, payment_status="DA_THANH_TOAN",
    )
    cost = db.insert_transaction(
        date="2026-04-25", type_="CHI", link="", partner="Nha Cung Cap", item="I",
        quantity=4, unit_price=100, payment_status="DA_THANH_TOAN",
    )
    unpaid = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Khach B", item="I",
        quantity=5, unit_price=100,
    )

    settlement = db.create_settlement(
        [sale["id"], cost["id"], unpaid["id"]],
        settled_at="2026-04-29 12:30:00",
    )

    assert settlement["created"] is True
    assert settlement["invoice_count"] == 2
    assert settlement["sales_total"] == 1000.0
    assert settlement["purchase_total"] == 400.0
    assert settlement["profit_total"] == 600.0
    assert settlement["total_amount"] == 600.0
    assert settlement["skipped_unpaid"] == 1
    assert db.get_transaction(sale["id"])["settlement_id"] == settlement["id"]
    assert db.get_transaction(cost["id"])["settled_at"] == "2026-04-29 12:30:00"
    assert db.get_transaction(unpaid["id"])["settlement_id"] is None

    rows = db.list_settlements()
    assert len(rows) == 1
    assert rows[0]["invoice_count"] == 2
    assert rows[0]["sales_total"] == 1000.0
    assert rows[0]["purchase_total"] == 400.0
    assert rows[0]["profit_total"] == 600.0
    assert rows[0]["total_amount"] == 600.0

    summary = db.get_settlement_summary()
    assert summary["settlement_count"] == 1
    assert summary["invoice_count"] == 2
    assert summary["sales_total"] == 1000.0
    assert summary["purchase_total"] == 400.0
    assert summary["profit_total"] == 600.0
    assert summary["total_amount"] == 600.0


def test_create_settlement_skips_already_settled_transactions(db):
    sale = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Khach A", item="I",
        quantity=1, unit_price=100, payment_status="DA_THANH_TOAN",
    )
    first = db.create_settlement([sale["id"]], settled_at="2026-04-29 12:30:00")
    second = db.create_settlement([sale["id"]], settled_at="2026-04-29 13:30:00")

    assert first["created"] is True
    assert second["created"] is False
    assert second["invoice_count"] == 0
    assert second["skipped_settled"] == 1
    assert db.get_settlement_summary()["settlement_count"] == 1


def test_undo_settlement_marks_invoices_unsettled(db):
    sale = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Khach A", item="I",
        quantity=1, unit_price=100, payment_status="DA_THANH_TOAN",
    )
    cost = db.insert_transaction(
        date="2026-04-26", type_="CHI", link="", partner="Nha Cung Cap", item="I",
        quantity=1, unit_price=40, payment_status="DA_THANH_TOAN",
    )
    settlement = db.create_settlement([sale["id"], cost["id"]], settled_at="2026-04-29 12:30:00")

    rows = db.list_settlement_transactions(settlement["id"])
    assert [row["id"] for row in rows] == [cost["id"], sale["id"]]
    assert db.get_settlement(settlement["id"])["profit_total"] == 60.0

    result = db.undo_settlement(settlement["id"])

    assert result == {"removed": True, "invoice_count": 2}
    assert db.get_settlement(settlement["id"]) is None
    assert db.list_settlement_transactions(settlement["id"]) == []
    assert db.get_transaction(sale["id"])["settlement_id"] is None
    assert db.get_transaction(cost["id"])["settled_at"] is None
    assert db.get_settlement_summary()["settlement_count"] == 0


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


def test_list_transactions_orders_newest_first_by_default(db):
    older = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Older", item="I",
        quantity=1, unit_price=1, created_at="2026-04-26 09:00:00",
    )
    newer = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Newer", item="I",
        quantity=1, unit_price=1, created_at="2026-04-26 10:00:00",
    )
    same_time_later_id = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Same Time Later ID", item="I",
        quantity=1, unit_price=1, created_at="2026-04-26 10:00:00",
    )

    rows = db.list_transactions()

    assert [row["id"] for row in rows] == [same_time_later_id["id"], newer["id"], older["id"]]


def test_get_transactions_by_ids_returns_existing_rows_newest_first(db):
    older = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Older", item="I",
        quantity=1, unit_price=1, created_at="2026-04-26 09:00:00",
    )
    newer = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Newer", item="I",
        quantity=1, unit_price=1, created_at="2026-04-26 10:00:00",
    )

    rows = db.get_transactions_by_ids([older["id"], 9999, newer["id"], older["id"]])

    assert [row["id"] for row in rows] == [newer["id"], older["id"]]


def test_summary(db):
    db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="P", item="I",
        quantity=100, unit_price=10, payment_status="DA_THANH_TOAN",
    )
    db.insert_transaction(
        date="2026-04-26", type_="CHI", link="", partner="P", item="I",
        quantity=100, unit_price=6, payment_status="DA_THANH_TOAN",
    )
    db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="P", item="I",
        quantity=999, unit_price=999,
    )
    db.insert_transaction(
        date="2026-04-26", type_="CHI", link="", partner="P", item="I",
        quantity=888, unit_price=888,
    )
    summary = db.get_summary(start_date="2026-04-26", end_date="2026-04-26")
    assert summary["tong_thu"] == 1000.0
    assert summary["tong_chi"] == 600.0
    assert summary["loi_nhuan"] == 400.0


def test_get_unpaid_customer_total(db):
    db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Khach A", item="I",
        quantity=2, unit_price=100,
    )
    db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Khach A", item="I",
        quantity=1, unit_price=50, payment_status="DA_THANH_TOAN",
    )
    db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Khach B", item="I",
        quantity=5, unit_price=100,
    )
    db.insert_transaction(
        date="2026-04-26", type_="CHI", link="", partner="Khach A", item="I",
        quantity=10, unit_price=100,
    )

    result = db.get_unpaid_customer_total(
        search="Khach A",
        start_date="2026-04-26",
        end_date="2026-04-26",
    )

    assert result["unpaid_total"] == 200.0
    assert result["unpaid_count"] == 1


def test_empty_database_summary(db):
    summary = db.get_summary(start_date="2026-04-26", end_date="2026-04-26")
    assert summary["tong_thu"] == 0.0
    assert summary["tong_chi"] == 0.0
    assert summary["loi_nhuan"] == 0.0


def test_count_transactions(db):
    db.insert_transaction(date="2026-04-26", type_="THU", link="", partner="P", item="I", quantity=1, unit_price=1)
    db.insert_transaction(date="2026-04-26", type_="CHI", link="", partner="P", item="I", quantity=1, unit_price=1)
    db.insert_transaction(date="2026-04-27", type_="THU", link="", partner="P", item="I", quantity=1, unit_price=1)
    assert db.count_transactions() == 3
    assert db.count_transactions(start_date="2026-04-26", end_date="2026-04-26") == 2
    assert db.count_transactions(search="P") == 3


def test_list_and_count_transactions_with_type_filter(db):
    db.insert_transaction(date="2026-04-26", type_="THU", link="", partner="P", item="I", quantity=1, unit_price=1)
    db.insert_transaction(date="2026-04-26", type_="CHI", link="", partner="P", item="I", quantity=1, unit_price=1)

    thu_rows = db.list_transactions(type_filter="THU")
    chi_rows = db.list_transactions(type_filter="CHI")

    assert len(thu_rows) == 1
    assert thu_rows[0]["type"] == "THU"
    assert len(chi_rows) == 1
    assert chi_rows[0]["type"] == "CHI"
    assert db.count_transactions(type_filter="THU") == 1
    assert db.count_transactions(type_filter="CHI") == 1


def test_list_and_count_transactions_with_status_filter(db):
    paid_open = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Paid Open", item="I",
        quantity=1, unit_price=100, payment_status="DA_THANH_TOAN",
    )
    paid_settled = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Paid Settled", item="I",
        quantity=1, unit_price=200, payment_status="DA_THANH_TOAN",
    )
    unpaid = db.insert_transaction(
        date="2026-04-26", type_="THU", link="", partner="Unpaid", item="I",
        quantity=1, unit_price=300,
    )
    db.create_settlement([paid_settled["id"]], settled_at="2026-04-29 12:30:00")

    paid_open_rows = db.list_transactions(status_filter="paid_unsettled")
    unpaid_rows = db.list_transactions(status_filter="unpaid")

    assert [row["id"] for row in paid_open_rows] == [paid_open["id"]]
    assert [row["id"] for row in unpaid_rows] == [unpaid["id"]]
    assert db.count_transactions(status_filter="paid_unsettled") == 1
    assert db.count_transactions(status_filter="unpaid") == 1


def test_migrates_legacy_database_without_payment_status():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        conn = sqlite3.connect(path)
        conn.execute(
            """
            CREATE TABLE transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                type TEXT NOT NULL CHECK (type IN ('THU', 'CHI')),
                link TEXT DEFAULT '',
                partner TEXT NOT NULL,
                item TEXT NOT NULL,
                quantity REAL NOT NULL,
                unit_price REAL NOT NULL,
                total REAL NOT NULL
            )
            """
        )
        conn.execute(
            """
            INSERT INTO transactions (date, type, link, partner, item, quantity, unit_price, total)
            VALUES ('2026-04-26', 'THU', '', 'P', 'I', 1, 1, 1)
            """
        )
        conn.commit()
        conn.close()

        migrated = Database(path)
        rows = migrated.list_transactions()
        assert rows[0]["payment_status"] == "CHUA_THANH_TOAN"
        assert rows[0]["settlement_id"] is None
        assert rows[0]["created_at"] == "2026-04-26 00:00:00"
        assert migrated.list_settlements() == []
    finally:
        os.unlink(path)
