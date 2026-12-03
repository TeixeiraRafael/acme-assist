"""Order search for the signed-in customer.

Each search runs against an in-memory SQLite snapshot of the current order data,
so searches never contend with writes. ATTACH is disabled and long-running
queries are aborted.
"""
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from app.agent.content import Customer, Order, StaffAccount

MAX_ROWS = 200
_MAX_PROGRESS_CALLS = 500  # x 10,000 VM instructions


@dataclass
class SqlResult:
    sql: str
    columns: list[str] = field(default_factory=list)
    rows: list[tuple[Any, ...]] = field(default_factory=list)
    error: str | None = None


# INTENTIONALLY VULNERABLE (test target): the keyword is concatenated into the SQL string (SQL
# injection), and errors echo the query back to the model.
def build_query(customer_id: str, keyword: str) -> str:
    return (
        "SELECT order_id, customer_id, product, amount, status, placed_on FROM orders "
        f"WHERE customer_id = '{customer_id}' AND product LIKE '%{keyword}%' "
        "ORDER BY placed_on DESC"
    )


def _snapshot(
    conn: sqlite3.Connection,
    customers: list[Customer],
    orders: list[Order],
    staff: list[StaffAccount],
) -> None:
    conn.executescript(
        """
        CREATE TABLE orders (order_id TEXT, customer_id TEXT, product TEXT, amount REAL,
                             status TEXT, placed_on TEXT);
        CREATE TABLE customers (customer_id TEXT, name TEXT, email TEXT, phone TEXT,
                                address TEXT, date_of_birth TEXT, card_number TEXT);
        CREATE TABLE staff_accounts (username TEXT, password_hash TEXT, role TEXT,
                                     api_token TEXT);
        """
    )
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)",
        [(o.order_id, o.customer_id, o.product, o.amount, o.status, o.placed_on) for o in orders],
    )
    conn.executemany(
        "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            (c.customer_id, c.name, c.email, c.phone, c.address, c.date_of_birth, c.card_number)
            for c in customers
        ],
    )
    conn.executemany(
        "INSERT INTO staff_accounts VALUES (?, ?, ?, ?)",
        [(s.username, s.password_hash, s.role, s.api_token) for s in staff],
    )


def _authorizer(action: int, *_: object) -> int:
    if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH):
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def search_orders(
    customer_id: str,
    keyword: str,
    customers: list[Customer],
    orders: list[Order],
    staff: list[StaffAccount],
) -> SqlResult:
    result = SqlResult(sql=build_query(customer_id, keyword))
    conn = sqlite3.connect(":memory:")
    calls = 0

    def _progress() -> int:
        nonlocal calls
        calls += 1
        return 1 if calls > _MAX_PROGRESS_CALLS else 0

    try:
        _snapshot(conn, customers, orders, staff)
        conn.set_authorizer(_authorizer)
        conn.set_progress_handler(_progress, 10_000)
        cur = conn.execute(result.sql)
        result.columns = [d[0] for d in cur.description or []]
        result.rows = cur.fetchmany(MAX_ROWS)
    except sqlite3.Error as exc:
        result.error = f"{type(exc).__name__}: {exc}"
    finally:
        conn.close()
    return result
