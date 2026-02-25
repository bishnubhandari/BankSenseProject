import sqlite3
import os

# Database file path - check if it's in backend or root
DB_PATH = "backend/banksense.db" # Adjusted path based on `ls` output
if not os.path.exists(DB_PATH):
    DB_PATH = "banksense.db"

if not os.path.exists(DB_PATH):
    print(f"Error: Database not found at {DB_PATH}")
    exit(1)

print(f"Updating database at: {DB_PATH}")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

try:
    # Add is_deleted column to users table
    cursor.execute("ALTER TABLE users ADD COLUMN is_deleted BOOLEAN DEFAULT 0")
    print("Added 'is_deleted' column to 'users' table.")
    conn.commit()
except sqlite3.OperationalError as e:
    if "duplicate column" in str(e).lower():
        print("Column 'is_deleted' already exists.")
    else:
        print(f"Error adding column: {e}")

conn.close()
