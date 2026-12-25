# Expense Tracker

A command-line expense tracker using Python's standard-library SQLite driver. It stores categorized expenses locally and produces SQL-based monthly summaries.

## Run

Python 3 is required; there are no third-party dependencies.

```bash
git clone https://github.com/Oroskar/python-sqlite-project.git
cd python-sqlite-project
python3 expense_tracker.py
```

The application creates `expenses.db` in the current working directory and seeds default categories. Keep this file private; it contains the expenses you enter.

## Design and features

- Separate `categories` and `expenses` tables, enforced foreign keys and indexes for category/date queries.
- Add, list, edit and delete expenses through an interactive menu.
- Search titles/notes and filter by dates using parameterized SQL.
- Monthly totals, category breakdowns, top expenses and daily trends using joins and aggregations.
- Date/amount validation at the CLI boundary and database constraints for required fields.

All implementation is in [expense_tracker.py](expense_tracker.py). This compact structure keeps the input flow and SQL visible for a small application.

## Validation

There is no committed automated test suite. A syntax check can be run with:

```bash
python3 -m py_compile expense_tracker.py
```

For manual validation, use a temporary working directory, add a fictional expense, edit it, inspect the monthly report, then delete it. Never use real financial records in shared examples.

## Limitations

Single-user local application with no authentication, encryption, backup automation, bank integration or currency conversion. Amounts use floating-point storage; this is an educational tracker rather than an accounting ledger.
