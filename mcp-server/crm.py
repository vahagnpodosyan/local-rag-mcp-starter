"""Demo CRM stored in SQLite. Tools only ever open it read-only."""
import json
import os
import re
import sqlite3
from pathlib import Path

CRM_DB = Path(os.getenv("CRM_DB", "/app/data/crm.db"))

_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|vacuum|replace|trigger|reindex|analyze)\b",
    re.IGNORECASE,
)

SEED_SQL = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    company TEXT NOT NULL,
    email TEXT NOT NULL,
    plan TEXT NOT NULL,
    country TEXT NOT NULL,
    created_at DATE NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    product TEXT NOT NULL,
    amount_usd REAL NOT NULL,
    status TEXT NOT NULL,
    ordered_at DATE NOT NULL
);
INSERT INTO customers (id, name, company, email, plan, country, created_at) VALUES
    (1, 'Lilit Sargsyan', 'Ararat Analytics', 'lilit@ararat-analytics.am', 'Enterprise', 'Armenia', '2024-03-12'),
    (2, 'Mark Weber', 'Nordwind Logistics', 'm.weber@nordwind.de', 'Business', 'Germany', '2024-06-01'),
    (3, 'Sofia Rossi', 'Vento Retail', 'sofia@vento.it', 'Starter', 'Italy', '2025-01-20'),
    (4, 'James Carter', 'Blue Harbor Bank', 'jcarter@blueharbor.com', 'Enterprise', 'United States', '2023-11-05'),
    (5, 'Anna Petrosyan', 'Yerevan Tech Hub', 'anna@ytechtub.am', 'Business', 'Armenia', '2025-02-14'),
    (6, 'Lucas Martin', 'Atelier Lumen', 'lucas@atelierlumen.fr', 'Starter', 'France', '2025-04-08');
INSERT INTO orders (id, customer_id, product, amount_usd, status, ordered_at) VALUES
    (101, 1, 'Private AI Box - Annual License', 48000, 'paid', '2025-11-02'),
    (102, 1, 'On-Prem Deployment Workshop', 12000, 'paid', '2025-12-10'),
    (103, 2, 'Private AI Box - Annual License', 24000, 'paid', '2025-09-18'),
    (104, 2, 'Priority Support', 6000, 'pending', '2026-01-15'),
    (105, 3, 'Private AI Box - Monthly', 900, 'paid', '2026-01-04'),
    (106, 4, 'Private AI Box - Enterprise', 90000, 'paid', '2025-08-22'),
    (107, 4, 'Air-Gapped Audit', 15000, 'paid', '2025-12-01'),
    (108, 5, 'Private AI Box - Annual License', 24000, 'pending', '2026-01-28'),
    (109, 6, 'Private AI Box - Monthly', 900, 'cancelled', '2025-10-11');
"""


def ensure_seed() -> None:
    CRM_DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(CRM_DB)
    try:
        con.executescript(SEED_SQL)
        con.commit()
    finally:
        con.close()


def describe_schema() -> str:
    con = sqlite3.connect(f"file:{CRM_DB}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        return "\n\n".join(r[0] for r in rows if r[0])
    finally:
        con.close()


def _strip_literals(sql: str) -> str:
    return re.sub(r"'(?:''|[^'])*'", "''", sql)


def run_readonly_sql(sql: str, max_rows: int = 50) -> str:
    query = sql.strip().rstrip(";").strip()
    if not re.match(r"^(select|with)\b", query, re.IGNORECASE):
        raise ValueError("Only SELECT queries are allowed.")
    if ";" in _strip_literals(query):
        raise ValueError("Only a single statement is allowed.")
    if _FORBIDDEN.search(_strip_literals(query)):
        raise ValueError("Write/DDL/PRAGMA keywords are not allowed.")

    con = sqlite3.connect(f"file:{CRM_DB}?mode=ro", uri=True)
    try:
        cur = con.execute(query)
        columns = [d[0] for d in cur.description or []]
        rows = cur.fetchmany(max_rows)
    except sqlite3.Error as exc:
        raise ValueError(f"SQL error: {exc}") from exc
    finally:
        con.close()

    result = {
        "columns": columns,
        "rows": [dict(zip(columns, row)) for row in rows],
        "row_count": len(rows),
        "truncated": len(rows) == max_rows,
    }
    return json.dumps(result, ensure_ascii=False, indent=1)
