import sqlite3
from datetime import datetime

DB_NAME = "expenses.db"

DEFAULT_CATEGORIES = [
    "Food", "Transport", "Shopping", "Bills", "Health",
    "Entertainment", "Studies", "Other"
]


#Database: connection + setup
def connect_db():
    """
    Open a connection to SQLite and make sure foreign keys are enforced.
    """
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_tables():
    """
    Create tables (categories + expenses) if they don't exist.
    Includes basic constraints to keep data clean.
    """
    conn = connect_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            expense_date TEXT NOT NULL,  -- stored as YYYY-MM-DD
            notes TEXT,
            category_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
        );
    """)

    #indexes make filtering/searching faster (nice bonus for a DB project)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(expense_date);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category_id);")

    conn.commit()
    conn.close()


def seed_categories():
    """
    Insert default categories, but don't duplicate existing ones.
    """
    conn = connect_db()
    cur = conn.cursor()

    for name in DEFAULT_CATEGORIES:
        cur.execute("INSERT OR IGNORE INTO categories (name) VALUES (?);", (name,))

    conn.commit()
    conn.close()


#Validation helpers
def parse_amount(text):
    """
    Convert input string to a non-negative float (money).
    Returns float or None if invalid.
    """
    try:
        value = float(text)
        if value < 0:
            return None
        return value
    except ValueError:
        return None


def parse_date(text):
    """
    Expect YYYY-MM-DD. Return normalized string or None if invalid.
    """
    try:
        dt = datetime.strptime(text, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return None


def parse_year_month(text):
    """
    Expect YYYY-MM (for monthly reports).
    """
    try:
        dt = datetime.strptime(text, "%Y-%m")
        return dt.strftime("%Y-%m")
    except ValueError:
        return None


# Category functions
def list_categories():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM categories ORDER BY name ASC;")
    rows = cur.fetchall()
    conn.close()
    return rows


def ensure_category(category_name):
    """
    Create category if it doesn't exist (optional feature).
    Returns the category_id or None.
    """
    category_name = category_name.strip()
    if not category_name:
        return None

    conn = connect_db()
    cur = conn.cursor()

    # Parameterized query => safe against SQL injection
    cur.execute("INSERT OR IGNORE INTO categories (name) VALUES (?);", (category_name,))
    conn.commit()

    cur.execute("SELECT id FROM categories WHERE name = ?;", (category_name,))
    row = cur.fetchone()

    conn.close()
    return row[0] if row else None


def choose_category():
    """
    Let user pick a category or create a new one.
    Returns category_id or None if canceled/invalid.
    """
    categories = list_categories()

    print("\n--- Categories ---")
    for cid, name in categories:
        print(f"{cid}. {name}")
    print("0. Add new category")

    choice = input("Choose category number (or 0): ").strip()

    if choice == "0":
        new_name = input("Enter new category name: ").strip()
        cid = ensure_category(new_name)
        if cid is None:
            print("Invalid category name.\n")
        return cid

    try:
        cid = int(choice)
    except ValueError:
        print("Invalid choice.\n")
        return None

    for existing_id, _ in categories:
        if existing_id == cid:
            return cid

    print("Category not found.\n")
    return None


#Expense CRUD (queries)
def add_expense(title, amount, date_str, notes, category_id):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO expenses (title, amount, expense_date, notes, category_id)
        VALUES (?, ?, ?, ?, ?);
    """, (title, amount, date_str, notes, category_id))
    conn.commit()
    conn.close()


def get_all_expenses():
    """
    JOIN to show category name (instead of only category_id).
    """
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT e.id, e.title, c.name AS category, e.amount, e.expense_date, COALESCE(e.notes, '')
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        ORDER BY e.expense_date DESC, e.id DESC;
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def delete_expense(expense_id):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM expenses WHERE id = ?;", (expense_id,))
    conn.commit()
    affected = cur.rowcount
    conn.close()
    return affected > 0


def update_expense(expense_id, title, amount, date_str, notes, category_id):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        UPDATE expenses
        SET title = ?, amount = ?, expense_date = ?, notes = ?, category_id = ?
        WHERE id = ?;
    """, (title, amount, date_str, notes, category_id, expense_id))
    conn.commit()
    affected = cur.rowcount
    conn.close()
    return affected > 0


def get_total_spent():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(SUM(amount), 0) FROM expenses;")
    total = cur.fetchone()[0]
    conn.close()
    return float(total)


def get_totals_by_category():
    """
    Total spending per category across all time.
    """
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.name, COALESCE(SUM(e.amount), 0) AS total
        FROM categories c
        LEFT JOIN expenses e ON e.category_id = c.id
        GROUP BY c.id
        ORDER BY total DESC, c.name ASC;
    """)
    rows = cur.fetchall()
    conn.close()
    return [(r[0], float(r[1])) for r in rows]


def search_expenses(keyword):
    """
    Search in title or notes using LIKE (parameterized).
    """
    pattern = f"%{keyword.strip()}%"
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT e.id, e.title, c.name AS category, e.amount, e.expense_date, COALESCE(e.notes, '')
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        WHERE e.title LIKE ? OR e.notes LIKE ?
        ORDER BY e.expense_date DESC, e.id DESC;
    """, (pattern, pattern))
    rows = cur.fetchall()
    conn.close()
    return rows


def filter_expenses_by_date(start_date, end_date):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT e.id, e.title, c.name AS category, e.amount, e.expense_date, COALESCE(e.notes, '')
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        WHERE e.expense_date BETWEEN ? AND ?
        ORDER BY e.expense_date DESC, e.id DESC;
    """, (start_date, end_date))
    rows = cur.fetchall()
    conn.close()
    return rows


# -----------------------------
# Monthly Reports (SQL heavy part)
# -----------------------------

def monthly_summary(year_month):
    """
    Basic monthly stats:
    - total
    - count
    - avg
    """
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            COALESCE(SUM(amount), 0) AS total,
            COUNT(*) AS count_expenses,
            COALESCE(AVG(amount), 0) AS avg_expense
        FROM expenses
        WHERE strftime('%Y-%m', expense_date) = ?;
    """, (year_month,))
    row = cur.fetchone()
    conn.close()
    return float(row[0]), int(row[1]), float(row[2])


def monthly_totals_by_category(year_month):
    """
    Monthly spending per category (JOIN + GROUP BY + HAVING).
    """
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            c.name AS category,
            COALESCE(SUM(e.amount), 0) AS total
        FROM categories c
        LEFT JOIN expenses e 
            ON e.category_id = c.id
           AND strftime('%Y-%m', e.expense_date) = ?
        GROUP BY c.id
        HAVING total > 0
        ORDER BY total DESC, category ASC;
    """, (year_month,))
    rows = cur.fetchall()
    conn.close()
    return [(r[0], float(r[1])) for r in rows]


def top_expenses_in_month(year_month, limit_n=10):
    """
    Top N largest expenses in the month (ORDER BY + LIMIT).
    """
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            e.id, e.title, c.name AS category, e.amount, e.expense_date, COALESCE(e.notes, '')
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        WHERE strftime('%Y-%m', e.expense_date) = ?
        ORDER BY e.amount DESC, e.expense_date DESC
        LIMIT ?;
    """, (year_month, limit_n))
    rows = cur.fetchall()
    conn.close()
    return rows


def daily_totals_in_month(year_month):
    """
    Daily totals for a month (GROUP BY date).
    """
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            expense_date,
            COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE strftime('%Y-%m', expense_date) = ?
        GROUP BY expense_date
        ORDER BY expense_date ASC;
    """, (year_month,))
    rows = cur.fetchall()
    conn.close()
    return [(r[0], float(r[1])) for r in rows]


#Printing helpers (Terminal UI)

def print_expenses(rows):
    if not rows:
        print("No expenses found.\n")
        return

    print("\n--- Expenses ---")
    for (eid, title, category, amount, date_str, notes) in rows:
        notes_part = f" | Notes: {notes}" if notes else ""
        print(f"ID: {eid} | {date_str} | {category} | {title} | ₪{amount:.2f}{notes_part}")
    print()


def print_monthly_reports():
    raw = input("Enter month (YYYY-MM), example 2026-03: ").strip()
    year_month = parse_year_month(raw)
    if year_month is None:
        print("Invalid month format. Use YYYY-MM.\n")
        return

    total, count_exp, avg_exp = monthly_summary(year_month)
    print(f"\n=== Monthly Report: {year_month} ===")
    print(f"Total spent: ₪{total:.2f}")
    print(f"Number of expenses: {count_exp}")
    print(f"Average expense: ₪{avg_exp:.2f}")

    cat_rows = monthly_totals_by_category(year_month)
    print("\n--- Totals by Category ---")
    if not cat_rows:
        print("No expenses in this month.\n")
    else:
        for cat, tot in cat_rows:
            print(f"{cat}: ₪{tot:.2f}")

    try:
        limit_n = int(input("\nHow many top expenses to show? (default 10): ").strip() or "10")
        if limit_n <= 0:
            limit_n = 10
    except ValueError:
        limit_n = 10

    top_rows = top_expenses_in_month(year_month, limit_n)
    print(f"\n--- Top {limit_n} Expenses ---")
    print_expenses(top_rows)

    daily_rows = daily_totals_in_month(year_month)
    print("--- Daily Totals (Trend) ---")
    if not daily_rows:
        print("No daily totals.\n")
    else:
        for day, tot in daily_rows:
            print(f"{day}: ₪{tot:.2f}")
        print()


# -----------------------------
# Menu actions
# -----------------------------

def handle_add():
    title = input("Title: ").strip()
    if not title:
        print("Title is required.\n")
        return

    amount = parse_amount(input("Amount (e.g. 19.90): ").strip())
    if amount is None:
        print("Invalid amount.\n")
        return

    date_str = parse_date(input("Date (YYYY-MM-DD): ").strip())
    if date_str is None:
        print("Invalid date format.\n")
        return

    notes = input("Notes (optional): ").strip()

    category_id = choose_category()
    if category_id is None:
        return

    add_expense(title, amount, date_str, notes, category_id)
    print("✅ Expense added.\n")


def handle_view_all():
    rows = get_all_expenses()
    print_expenses(rows)


def handle_update():
    try:
        expense_id = int(input("Enter expense ID to update: ").strip())
    except ValueError:
        print("Invalid ID.\n")
        return

    title = input("New title: ").strip()
    if not title:
        print("Title is required.\n")
        return

    amount = parse_amount(input("New amount: ").strip())
    if amount is None:
        print("Invalid amount.\n")
        return

    date_str = parse_date(input("New date (YYYY-MM-DD): ").strip())
    if date_str is None:
        print("Invalid date.\n")
        return

    notes = input("New notes (optional): ").strip()

    category_id = choose_category()
    if category_id is None:
        return

    ok = update_expense(expense_id, title, amount, date_str, notes, category_id)
    print("✅ Updated.\n" if ok else "Expense ID not found.\n")


def handle_delete():
    try:
        expense_id = int(input("Enter expense ID to delete: ").strip())
    except ValueError:
        print("Invalid ID.\n")
        return

    ok = delete_expense(expense_id)
    print("Deleted.\n" if ok else "Expense ID not found.\n")


def handle_total():
    total = get_total_spent()
    print(f"Total spent: ₪{total:.2f}\n")


def handle_totals_by_category():
    rows = get_totals_by_category()
    print("\n--- Totals by Category (All Time) ---")
    for name, total in rows:
        print(f"{name}: ₪{total:.2f}")
    print()


def handle_search():
    keyword = input("Enter keyword to search (title/notes): ").strip()
    if not keyword:
        print("Keyword required.\n")
        return
    rows = search_expenses(keyword)
    print_expenses(rows)


def handle_filter_by_date():
    start = parse_date(input("Start date (YYYY-MM-DD): ").strip())
    if start is None:
        print("Invalid start date.\n")
        return

    end = parse_date(input("End date (YYYY-MM-DD): ").strip())
    if end is None:
        print("Invalid end date.\n")
        return

    if start > end:
        print("Start date must be <= end date.\n")
        return

    rows = filter_expenses_by_date(start, end)
    print_expenses(rows)

#Main loop
def menu():
    print("=== Expense Tracker (Python + SQLite) ===")
    print("1. Add expense")
    print("2. View all expenses")
    print("3. Update expense")
    print("4. Delete expense")
    print("5. Total spent")
    print("6. Totals by category (all time)")
    print("7. Search (title/notes)")
    print("8. Filter by date range")
    print("9. Monthly reports (SQL)")
    print("10. Exit")


def main():
    # Setup DB on first run
    create_tables()
    seed_categories()

    while True:
        menu()
        choice = input("Choose (1-10): ").strip()
        print()

        if choice == "1":
            handle_add()
        elif choice == "2":
            handle_view_all()
        elif choice == "3":
            handle_update()
        elif choice == "4":
            handle_delete()
        elif choice == "5":
            handle_total()
        elif choice == "6":
            handle_totals_by_category()
        elif choice == "7":
            handle_search()
        elif choice == "8":
            handle_filter_by_date()
        elif choice == "9":
            print_monthly_reports()
        elif choice == "10":
            print("Bye")
            break
        else:
            print("Invalid choice.\n")

if __name__ == "__main__":
    main()