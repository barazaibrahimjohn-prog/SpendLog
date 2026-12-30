import os
import sqlite3
from datetime import date
from pathlib import Path


def default_db_path():
    override = os.environ.get("SPENDLOG_DB")
    if override:
        return override
    folder = Path.home() / ".spendlog"
    folder.mkdir(exist_ok=True)
    return str(folder / "spendlog.db")
    
    
DB_PATH = default_db_path()    

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    spent_on TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount > 0),
    category_id INTEGER NOT NULL REFERENCES categories(id),
    note TEXT
);
CREATE TABLE IF NOT EXISTS budgets (
    category_id INTEGER PRIMARY KEY REFERENCES categories(id),
    monthly_limit REAL NOT NULL CHECK (monthly_limit > 0)
);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
    
    
def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    
    
def get_or_create_category(name):
    name = name.strip().lower()    
    if not name:
        raise ValueError("Category name cannot be empty")
    conn = get_conn()
    conn.execute("INSERT OR IGNORE INTO categories (name) VALUES (?)", (name,))
    row = conn.execute("SELECT id FROM categories WHERE name = ?", (name,)).fetchone()
    conn.commit()
    conn.close()
    return row["id"]
    
    
def list_categories():
    conn = get_conn()
    rows = conn.execute("SELECT id, name FROM categories ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]
    
    
def add_expense(spent_on, amount, category, note=""):
    amount = float(amount)    
    if amount <= 0:
        raise ValueError("Amount must be greater than 0")
    try:
        spent_on = date.fromisoformat(str(spent_on)).isoformat()
    except ValueError:
        raise ValueError("Date must be YYYY-MM-DD")
    category_id = get_or_create_category(category)
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO expenses (spent_on, amount, category_id, note) "
        "VALUES (?, ?, ?, ?)",
        (spent_on, amount, category_id, note),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id
    
    
def list_expenses(month=None, category=None):
    sql = (
        "SELECT e.id, e.spent_on, e.amount, c.name AS category, e.note "
        "FROM expenses e JOIN categories c ON c.id = e.category_id "
        "WHERE 1 = 1 "
    )
    params = []
    if month:
        sql += "AND substr(e.spent_on, 1, 7) = ? "
        params.append(month)
    if category:
        sql += "AND c.name = ? "
        params.append(category.strip().lower())
    sql += "ORDER BY e.spent_on DESC, e.id DESC"
    conn = get_conn()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]
    
    
def delete_expense(expense_id):
    conn = get_conn()    
    cur = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    deleted = cur.rowcount
    conn.close()
    return deleted == 1
    
    
def set_budget(category, monthly_limit):
    monthly_limit = float(monthly_limit)    
    if monthly_limit <= 0:
        raise ValueError("Budget must be greater than 0")
    category_id = get_or_create_category(category)
    conn = get_conn()
    conn.execute(
        "INSERT INTO budgets (category_id, monthly_limit) VALUES (?, ?) "
        "ON CONFLICT(category_id) DO UPDATE "
        "SET monthly_limit = excluded.monthly_limit",
        (category_id, monthly_limit),
    )
    conn.commit()
    conn.close()
    
    
def month_summary(month):
    conn = get_conn()    
    rows = conn.execute(
        "SELECT c.name AS category, "
        "COALESCE(SUM(e.amount), 0) AS spent, "
        "b.monthly_limit AS budget "
        "FROM categories c "
        "LEFT JOIN expenses e ON e.category_id = c.id "
        "AND substr(e.spent_on, 1, 7) = ? "
        "LEFT JOIN budgets b ON b.category_id = c.id "
        "GROUP BY c.id, c.name, b.monthly_limit "
        "HAVING spent > 0 OR b.monthly_limit IS NOT NULL "
        "ORDER BY spent DESC",
        (month,),
    ).fetchall()
    conn.close()
    result = []
    for r in rows:
        row = dict(r)
        row["over_budget"] = (
            row["budget"] is not None and row["spent"] > row["budget"]
        )
        result.append(row)
    return result
    
    
def update_expense(expense_id, amount=None, category=None, note=None, spent_on=None):
    fields = []
    params = []
    if amount is not None:
        amount = float(amount)
        if amount <= 0:
            raise ValueError("Amount must be greater than 0")
        fields.append("amount = ?")
        params.append(amount)
    if category is not None:
        fields.append("category_id = ?")
        params.append(get_or_create_category(category))
    if note is not None:
        fields.append("note = ?")
        params.append(note)
    if spent_on is not None:    
        try:
            spent_on = date.fromisoformat(str(spent_on)).isoformat()
        except ValueError:
            raise ValueError("Date must be YYYY-MM-DD")
        fields.append("spent_on = ?")
        params.append(spent_on)
    if not fields:
        raise ValueError("Nothing to update")
    params.append(expense_id)
    conn = get_conn()
    cur = conn.execute(
        "UPDATE expenses SET " + ", ".join(fields) + " WHERE id = ?",
        params,
    )
    conn.commit()
    updated = cur.rowcount
    conn.close()
    return updated == 1