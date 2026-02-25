
import sqlite3

db_path = "banksense.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get columns for chat_sessions
try:
    cursor.execute("PRAGMA table_info(chat_sessions)")
    columns = cursor.fetchall()
    print("Columns in chat_sessions:")
    for col in columns:
        print(f"- {col[1]} ({col[2]})")
except Exception as e:
    print(f"Error getting table info: {e}")

conn.close()
