# Expense Tracker (Python + SQLite)

This is a simple expense tracker I built in Python using SQLite as a local database.

The goal of the project was to practice:
• building a small program with a clear menu and flow  
• working with SQLite (tables, queries, joins, grouping)  
• writing safe SQL queries using parameterized statements (to avoid SQL injection)  

## Main Features
• Create the database and tables automatically on first run  
• Categories table + Expenses table with a foreign key relationship  
• Add / View / Update / Delete expenses (CRUD)  
• View expenses with category names (JOIN)  
• Search expenses by title or notes  
• Filter expenses by a date range  
• Monthly reports:
  • total spent, number of expenses, average expense  
  • totals by category  
  • top N largest expenses  
  • daily totals trend  

## Database Structure

### `categories`
• `id` (primary key)  
• `name` (unique)  

### `expenses`
• `id` (primary key)  
• `title`  
• `amount` (non-negative)  
• `expense_date` (YYYY-MM-DD)  
• `notes`  
• `category_id` (foreign key → categories.id)  
• `created_at`  

## Technologies
• Python  
• SQLite (`sqlite3`)  
