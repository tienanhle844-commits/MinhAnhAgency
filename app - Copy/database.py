# app/database.py
"""
SQLite CRUD layer for TienAnh Dashboard.
This is the only module that talks to the database.
"""
import sqlite3
from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

PAYMENT_STATUSES = ("DA_THANH_TOAN", "CHUA_THANH_TOAN")


def _now_vietnam() -> str:
    try:
        return datetime.now(ZoneInfo("Asia/Bangkok")).strftime("%Y-%m-%d %H:%M:%S")
    except ZoneInfoNotFoundError:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Transaction(dict):
    """Represents a transaction record."""
    pass


class Database:
    """SQLite database handler for transactions."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _get_conn(self) -> sqlite3.Connection:
        """Returns a SQLite connection with row_factory set."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_db(self) -> None:
        """Creates the transactions table if it doesn't exist."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    type TEXT NOT NULL CHECK (type IN ('THU', 'CHI')),
                    link TEXT DEFAULT '',
                    partner TEXT NOT NULL,
                    item TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    unit_price REAL NOT NULL,
                    total REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    payment_status TEXT NOT NULL DEFAULT 'CHUA_THANH_TOAN'
                        CHECK (payment_status IN ('DA_THANH_TOAN', 'CHUA_THANH_TOAN')),
                    settlement_id INTEGER,
                    settled_at TEXT
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS settlements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    settled_at TEXT NOT NULL,
                    invoice_count INTEGER NOT NULL,
                    total_amount REAL NOT NULL
                )
            """)
            cursor.execute("PRAGMA table_info(transactions)")
            columns = {row["name"] for row in cursor.fetchall()}
            if "payment_status" not in columns:
                cursor.execute(
                    """
                    ALTER TABLE transactions
                    ADD COLUMN payment_status TEXT NOT NULL DEFAULT 'CHUA_THANH_TOAN'
                        CHECK (payment_status IN ('DA_THANH_TOAN', 'CHUA_THANH_TOAN'))
                    """
                )
            if "settlement_id" not in columns:
                cursor.execute("ALTER TABLE transactions ADD COLUMN settlement_id INTEGER")
            if "settled_at" not in columns:
                cursor.execute("ALTER TABLE transactions ADD COLUMN settled_at TEXT")
            if "created_at" not in columns:
                cursor.execute("ALTER TABLE transactions ADD COLUMN created_at TEXT")
            cursor.execute(
                """
                UPDATE transactions
                SET created_at = date || ' 00:00:00'
                WHERE created_at IS NULL OR created_at = ''
                """
            )
            conn.commit()
        finally:
            conn.close()
    
    def insert_transaction(
        self,
        date: str,
        type_: str,
        partner: str,
        item: str,
        quantity: float,
        unit_price: float,
        link: str = "",
        payment_status: str = "CHUA_THANH_TOAN",
        created_at: Optional[str] = None,
    ) -> dict:
        """Inserts a new transaction and returns the inserted row."""
        if type_ not in ("THU", "CHI"):
            raise ValueError(f"type_ must be 'THU' or 'CHI', got '{type_}'")
        if payment_status not in PAYMENT_STATUSES:
            raise ValueError(f"payment_status must be one of {PAYMENT_STATUSES}, got '{payment_status}'")
        total = quantity * unit_price
        created_at_value = created_at or _now_vietnam()
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO transactions (
                    date, type, link, partner, item, quantity, unit_price, total, created_at, payment_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    date,
                    type_,
                    link,
                    partner,
                    item,
                    quantity,
                    unit_price,
                    total,
                    created_at_value,
                    payment_status,
                ),
            )
            conn.commit()
            transaction_id = cursor.lastrowid
            
            cursor.execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,))
            row = cursor.fetchone()
            return dict(row)
        finally:
            conn.close()
    
    def get_transaction(self, transaction_id: int) -> dict | None:
        """Returns a transaction by ID, or None if not found."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,))
            row = cursor.fetchone()
            if row is None:
                return None
            return dict(row)
        finally:
            conn.close()

    def get_transactions_by_ids(self, transaction_ids: list[int]) -> list[dict]:
        """Returns existing transactions from a list of IDs, newest first."""
        ids = list(dict.fromkeys(int(transaction_id) for transaction_id in transaction_ids))
        if not ids:
            return []

        placeholders = ", ".join("?" for _ in ids)
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                f"""
                SELECT * FROM transactions
                WHERE id IN ({placeholders})
                ORDER BY created_at DESC, id DESC
                """,
                ids,
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
    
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
        payment_status: Optional[str] = None,
    ) -> Optional[dict]:
        """Updates a transaction by ID and returns the updated row, or None if not found."""
        if type_ is not None and type_ not in ("THU", "CHI"):
            raise ValueError(f"type_ must be 'THU' or 'CHI', got '{type_}'")
        if payment_status is not None and payment_status not in PAYMENT_STATUSES:
            raise ValueError(f"payment_status must be one of {PAYMENT_STATUSES}, got '{payment_status}'")

        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,))
            row = cursor.fetchone()
            if row is None:
                return None
            
            updates = []
            params = []
            
            if date is not None:
                updates.append("date = ?")
                params.append(date)
            if type_ is not None:
                updates.append("type = ?")
                params.append(type_)
            if link is not None:
                updates.append("link = ?")
                params.append(link)
            if partner is not None:
                updates.append("partner = ?")
                params.append(partner)
            if item is not None:
                updates.append("item = ?")
                params.append(item)
            if quantity is not None:
                updates.append("quantity = ?")
                params.append(quantity)
            if unit_price is not None:
                updates.append("unit_price = ?")
                params.append(unit_price)
            if payment_status is not None:
                updates.append("payment_status = ?")
                params.append(payment_status)
            
            if quantity is not None or unit_price is not None:
                new_quantity = quantity if quantity is not None else row["quantity"]
                new_unit_price = unit_price if unit_price is not None else row["unit_price"]
                new_total = new_quantity * new_unit_price
                updates.append("total = ?")
                params.append(new_total)
            
            if not updates:
                return dict(row)
            
            params.append(transaction_id)
            query = f"UPDATE transactions SET {', '.join(updates)} WHERE id = ?"
            cursor.execute(query, params)
            conn.commit()
            
            cursor.execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,))
            updated_row = cursor.fetchone()
            return dict(updated_row) if updated_row else None
        finally:
            conn.close()
    
    def delete_transaction(self, transaction_id: int) -> bool:
        """Deletes a transaction by ID. Returns True if deleted, False if not found."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM transactions WHERE id = ?", (transaction_id,))
            if cursor.fetchone() is None:
                return False
            
            cursor.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
            conn.commit()
            return True
        finally:
            conn.close()

    def mark_transactions_paid(self, transaction_ids: list[int]) -> int:
        """Marks multiple transactions as paid. Returns the number of updated rows."""
        ids = [int(transaction_id) for transaction_id in transaction_ids]
        if not ids:
            return 0

        placeholders = ", ".join("?" for _ in ids)
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                f"""
                UPDATE transactions
                SET payment_status = 'DA_THANH_TOAN'
                WHERE id IN ({placeholders})
                    AND payment_status != 'DA_THANH_TOAN'
                """,
                ids,
            )
            conn.commit()
            return cursor.rowcount
        finally:
            conn.close()
    
    def delete_transactions_bulk(self, transaction_ids: list[int]) -> int:
        """Deletes multiple transactions at once. Returns the number of deleted rows."""
        ids = [int(tid) for tid in transaction_ids]
        if not ids:
            return 0
        placeholders = ", ".join("?" for _ in ids)
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                f"DELETE FROM transactions WHERE id IN ({placeholders})",
                ids,
            )
            conn.commit()
            return cursor.rowcount
        finally:
            conn.close()

    def create_settlement(self, transaction_ids: list[int], settled_at: Optional[str] = None) -> dict:
        """Creates a settlement batch from paid, unsettled transactions."""
        ids = list(dict.fromkeys(int(tid) for tid in transaction_ids))
        if not ids:
            return {
                "created": False,
                "id": None,
                "settled_at": settled_at or _now_vietnam(),
                "invoice_count": 0,
                "sales_total": 0.0,
                "purchase_total": 0.0,
                "profit_total": 0.0,
                "total_amount": 0.0,
                "skipped_unpaid": 0,
                "skipped_settled": 0,
            }

        placeholders = ", ".join("?" for _ in ids)
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                f"SELECT * FROM transactions WHERE id IN ({placeholders})",
                ids,
            )
            rows = [dict(row) for row in cursor.fetchall()]

            unpaid_rows = [row for row in rows if row.get("payment_status") != "DA_THANH_TOAN"]
            settled_rows = [row for row in rows if row.get("settlement_id")]
            eligible_rows = [
                row
                for row in rows
                if row.get("payment_status") == "DA_THANH_TOAN" and not row.get("settlement_id")
            ]

            if not eligible_rows:
                return {
                    "created": False,
                    "id": None,
                    "settled_at": settled_at or _now_vietnam(),
                    "invoice_count": 0,
                    "sales_total": 0.0,
                    "purchase_total": 0.0,
                    "profit_total": 0.0,
                    "total_amount": 0.0,
                    "skipped_unpaid": len(unpaid_rows),
                    "skipped_settled": len(settled_rows),
                }

            settled_at_value = settled_at or _now_vietnam()
            sales_total = sum(
                float(row["total"] or 0) for row in eligible_rows if row["type"] == "THU"
            )
            purchase_total = sum(
                float(row["total"] or 0) for row in eligible_rows if row["type"] == "CHI"
            )
            total_amount = sales_total - purchase_total
            cursor.execute(
                """
                INSERT INTO settlements (settled_at, invoice_count, total_amount)
                VALUES (?, ?, ?)
                """,
                (settled_at_value, len(eligible_rows), total_amount),
            )
            settlement_id = cursor.lastrowid

            eligible_ids = [row["id"] for row in eligible_rows]
            eligible_placeholders = ", ".join("?" for _ in eligible_ids)
            cursor.execute(
                f"""
                UPDATE transactions
                SET settlement_id = ?, settled_at = ?
                WHERE id IN ({eligible_placeholders})
                """,
                [settlement_id, settled_at_value, *eligible_ids],
            )
            conn.commit()

            return {
                "created": True,
                "id": settlement_id,
                "settled_at": settled_at_value,
                "invoice_count": len(eligible_rows),
                "sales_total": sales_total,
                "purchase_total": purchase_total,
                "profit_total": total_amount,
                "total_amount": total_amount,
                "skipped_unpaid": len(unpaid_rows),
                "skipped_settled": len(settled_rows),
            }
        finally:
            conn.close()

    def list_settlements(self, limit: int = 100, offset: int = 0) -> list[dict]:
        """Lists settlement batches newest first."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    s.id,
                    s.settled_at,
                    s.invoice_count,
                    CASE
                        WHEN COUNT(t.id) = 0 THEN 0
                        ELSE COALESCE(SUM(CASE WHEN t.type = 'THU' THEN t.total ELSE 0 END), 0)
                    END as sales_total,
                    CASE
                        WHEN COUNT(t.id) = 0 THEN 0
                        ELSE COALESCE(SUM(CASE WHEN t.type = 'CHI' THEN t.total ELSE 0 END), 0)
                    END as purchase_total,
                    CASE
                        WHEN COUNT(t.id) = 0 THEN s.total_amount
                        ELSE COALESCE(SUM(CASE
                            WHEN t.type = 'THU' THEN t.total
                            WHEN t.type = 'CHI' THEN -t.total
                            ELSE 0
                        END), 0)
                    END as profit_total,
                    CASE
                        WHEN COUNT(t.id) = 0 THEN s.total_amount
                        ELSE COALESCE(SUM(CASE
                            WHEN t.type = 'THU' THEN t.total
                            WHEN t.type = 'CHI' THEN -t.total
                            ELSE 0
                        END), 0)
                    END as total_amount
                FROM settlements s
                LEFT JOIN transactions t ON t.settlement_id = s.id
                GROUP BY s.id
                ORDER BY s.settled_at DESC, s.id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_settlement(self, settlement_id: int) -> dict | None:
        """Returns one settlement batch, or None if it does not exist."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    s.id,
                    s.settled_at,
                    s.invoice_count,
                    CASE
                        WHEN COUNT(t.id) = 0 THEN 0
                        ELSE COALESCE(SUM(CASE WHEN t.type = 'THU' THEN t.total ELSE 0 END), 0)
                    END as sales_total,
                    CASE
                        WHEN COUNT(t.id) = 0 THEN 0
                        ELSE COALESCE(SUM(CASE WHEN t.type = 'CHI' THEN t.total ELSE 0 END), 0)
                    END as purchase_total,
                    CASE
                        WHEN COUNT(t.id) = 0 THEN s.total_amount
                        ELSE COALESCE(SUM(CASE
                            WHEN t.type = 'THU' THEN t.total
                            WHEN t.type = 'CHI' THEN -t.total
                            ELSE 0
                        END), 0)
                    END as profit_total,
                    CASE
                        WHEN COUNT(t.id) = 0 THEN s.total_amount
                        ELSE COALESCE(SUM(CASE
                            WHEN t.type = 'THU' THEN t.total
                            WHEN t.type = 'CHI' THEN -t.total
                            ELSE 0
                        END), 0)
                    END as total_amount
                FROM settlements s
                LEFT JOIN transactions t ON t.settlement_id = s.id
                WHERE s.id = ?
                GROUP BY s.id
                """,
                (int(settlement_id),),
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_settlement_transactions(self, settlement_id: int) -> list[dict]:
        """Lists all transactions inside one settlement batch."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM transactions
                WHERE settlement_id = ?
                ORDER BY created_at DESC, id DESC
                """,
                (int(settlement_id),),
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def undo_settlement(self, settlement_id: int) -> dict:
        """Removes a settlement batch and marks its invoices as unsettled."""
        settlement_id = int(settlement_id)
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM settlements WHERE id = ?", (settlement_id,))
            if cursor.fetchone() is None:
                return {"removed": False, "invoice_count": 0}

            cursor.execute(
                """
                UPDATE transactions
                SET settlement_id = NULL, settled_at = NULL
                WHERE settlement_id = ?
                """,
                (settlement_id,),
            )
            invoice_count = cursor.rowcount
            cursor.execute("DELETE FROM settlements WHERE id = ?", (settlement_id,))
            conn.commit()
            return {"removed": True, "invoice_count": invoice_count}
        finally:
            conn.close()

    def get_settlement_summary(self) -> dict:
        """Returns aggregate settlement report metrics."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    COUNT(*) as settlement_count,
                    COALESCE(SUM(invoice_count), 0) as invoice_count,
                    COALESCE(SUM(sales_total), 0) as sales_total,
                    COALESCE(SUM(purchase_total), 0) as purchase_total,
                    COALESCE(SUM(profit_total), 0) as profit_total,
                    COALESCE(SUM(profit_total), 0) as total_amount
                FROM (
                    SELECT
                        s.id,
                        s.invoice_count,
                        CASE
                            WHEN COUNT(t.id) = 0 THEN 0
                            ELSE COALESCE(SUM(CASE WHEN t.type = 'THU' THEN t.total ELSE 0 END), 0)
                        END as sales_total,
                        CASE
                            WHEN COUNT(t.id) = 0 THEN 0
                            ELSE COALESCE(SUM(CASE WHEN t.type = 'CHI' THEN t.total ELSE 0 END), 0)
                        END as purchase_total,
                        CASE
                            WHEN COUNT(t.id) = 0 THEN s.total_amount
                            ELSE COALESCE(SUM(CASE
                                WHEN t.type = 'THU' THEN t.total
                                WHEN t.type = 'CHI' THEN -t.total
                                ELSE 0
                            END), 0)
                        END as profit_total
                    FROM settlements s
                    LEFT JOIN transactions t ON t.settlement_id = s.id
                    GROUP BY s.id
                ) report
                """
            )
            row = cursor.fetchone()
            return {
                "settlement_count": int(row["settlement_count"]) if row else 0,
                "invoice_count": int(row["invoice_count"]) if row else 0,
                "sales_total": float(row["sales_total"]) if row and row["sales_total"] else 0.0,
                "purchase_total": float(row["purchase_total"]) if row and row["purchase_total"] else 0.0,
                "profit_total": float(row["profit_total"]) if row and row["profit_total"] else 0.0,
                "total_amount": float(row["total_amount"]) if row and row["total_amount"] else 0.0,
            }
        finally:
            conn.close()

    def list_transactions(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        search: Optional[str] = None,
        type_filter: Optional[str] = None,
        status_filter: Optional[str] = None,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
        limit: int = 1000,
        offset: int = 0,
    ) -> list[dict]:
        """Lists transactions with optional filters."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            
            where_clauses = []
            params = []
            
            if start_date:
                where_clauses.append("date >= ?")
                params.append(start_date)
            if end_date:
                where_clauses.append("date <= ?")
                params.append(end_date)
            if type_filter:
                if type_filter not in ("THU", "CHI"):
                    raise ValueError(f"type_filter must be 'THU', 'CHI', or None, got '{type_filter}'")
                where_clauses.append("type = ?")
                params.append(type_filter)
            if status_filter:
                if status_filter == "paid_unsettled":
                    where_clauses.append("payment_status = 'DA_THANH_TOAN'")
                    where_clauses.append("settlement_id IS NULL")
                elif status_filter == "unpaid":
                    where_clauses.append("payment_status = 'CHUA_THANH_TOAN'")
                else:
                    raise ValueError(
                        "status_filter must be 'paid_unsettled', 'unpaid', or None, "
                        f"got '{status_filter}'"
                    )
            if search:
                where_clauses.append("(partner LIKE ? OR item LIKE ? OR link LIKE ?)")
                search_pattern = f"%{search}%"
                params.extend([search_pattern, search_pattern, search_pattern])
            
            where_sql = ""
            if where_clauses:
                where_sql = "WHERE " + " AND ".join(where_clauses)
            
            allowed_sort_columns = {
                "id",
                "date",
                "type",
                "partner",
                "item",
                "quantity",
                "unit_price",
                "total",
                "created_at",
                "payment_status",
                "settlement_id",
                "settled_at",
            }
            if sort_by not in allowed_sort_columns:
                sort_by = "created_at"
            sort_dir = "DESC" if sort_dir.lower() == "desc" else "ASC"

            if sort_by == "created_at":
                order_sql = f"created_at {sort_dir}, id {sort_dir}"
            elif sort_by == "date":
                order_sql = f"date {sort_dir}, created_at {sort_dir}, id {sort_dir}"
            else:
                order_sql = f"{sort_by} {sort_dir}, created_at DESC, id DESC"
            
            query = f"""
                SELECT * FROM transactions
                {where_sql}
                ORDER BY {order_sql}
                LIMIT ? OFFSET ?
            """
            params.extend([limit, offset])
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
    
    def get_summary(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict:
        """Returns paid-only summary with tong_thu, tong_chi, and loi_nhuan."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            
            where_clauses = ["payment_status = 'DA_THANH_TOAN'"]
            params = []
            
            if start_date:
                where_clauses.append("date >= ?")
                params.append(start_date)
            if end_date:
                where_clauses.append("date <= ?")
                params.append(end_date)
            
            where_sql = "WHERE " + " AND ".join(where_clauses)
            
            cursor.execute(
                f"""
                SELECT 
                    COALESCE(SUM(CASE WHEN type = 'THU' THEN total ELSE 0 END), 0) as tong_thu,
                    COALESCE(SUM(CASE WHEN type = 'CHI' THEN total ELSE 0 END), 0) as tong_chi
                FROM transactions
                {where_sql}
                """,
                params,
            )
            row = cursor.fetchone()
            tong_thu = float(row["tong_thu"]) if row["tong_thu"] else 0.0
            tong_chi = float(row["tong_chi"]) if row["tong_chi"] else 0.0
            loi_nhuan = tong_thu - tong_chi
            
            return {
                "tong_thu": tong_thu,
                "tong_chi": tong_chi,
                "loi_nhuan": loi_nhuan,
            }
        finally:
            conn.close()

    def get_unpaid_customer_total(
        self,
        search: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict:
        """Returns unpaid sales total and count for a customer-name search."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()

            where_clauses = [
                "type = 'THU'",
                "payment_status = 'CHUA_THANH_TOAN'",
            ]
            params = []

            if search:
                where_clauses.append("partner LIKE ?")
                params.append(f"%{search}%")
            if start_date:
                where_clauses.append("date >= ?")
                params.append(start_date)
            if end_date:
                where_clauses.append("date <= ?")
                params.append(end_date)

            where_sql = "WHERE " + " AND ".join(where_clauses)
            cursor.execute(
                f"""
                SELECT
                    COALESCE(SUM(total), 0) as unpaid_total,
                    COUNT(*) as unpaid_count
                FROM transactions
                {where_sql}
                """,
                params,
            )
            row = cursor.fetchone()
            return {
                "unpaid_total": float(row["unpaid_total"]) if row["unpaid_total"] else 0.0,
                "unpaid_count": int(row["unpaid_count"]) if row else 0,
            }
        finally:
            conn.close()
    
    def count_transactions(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        search: Optional[str] = None,
        type_filter: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> int:
        """Returns the count of transactions matching filters."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            
            where_clauses = []
            params = []
            
            if start_date:
                where_clauses.append("date >= ?")
                params.append(start_date)
            if end_date:
                where_clauses.append("date <= ?")
                params.append(end_date)
            if type_filter:
                if type_filter not in ("THU", "CHI"):
                    raise ValueError(f"type_filter must be 'THU', 'CHI', or None, got '{type_filter}'")
                where_clauses.append("type = ?")
                params.append(type_filter)
            if status_filter:
                if status_filter == "paid_unsettled":
                    where_clauses.append("payment_status = 'DA_THANH_TOAN'")
                    where_clauses.append("settlement_id IS NULL")
                elif status_filter == "unpaid":
                    where_clauses.append("payment_status = 'CHUA_THANH_TOAN'")
                else:
                    raise ValueError(
                        "status_filter must be 'paid_unsettled', 'unpaid', or None, "
                        f"got '{status_filter}'"
                    )
            if search:
                where_clauses.append("(partner LIKE ? OR item LIKE ? OR link LIKE ?)")
                search_pattern = f"%{search}%"
                params.extend([search_pattern, search_pattern, search_pattern])
            
            where_sql = ""
            if where_clauses:
                where_sql = "WHERE " + " AND ".join(where_clauses)
            
            cursor.execute(
                f"SELECT COUNT(*) as count FROM transactions {where_sql}",
                params,
            )
            row = cursor.fetchone()
            return row["count"] if row else 0
        finally:
            conn.close()
