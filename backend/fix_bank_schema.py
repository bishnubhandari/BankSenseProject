import sqlite3
import os

DB_PATH = "banksense.db"
if not os.path.exists(DB_PATH):
    if os.path.exists("../banksense.db"):
        DB_PATH = "../banksense.db"

print(f"Checking schema at: {DB_PATH}")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

try:
    # Check User columns
    print("--- Users Table ---")
    cursor.execute("PRAGMA table_info(users)")
    user_cols = [info[1] for info in cursor.fetchall()]
    print(user_cols)

    # Check Bank columns
    print("--- Banks Table ---")
    cursor.execute("PRAGMA table_info(banks)")
    bank_cols = [info[1] for info in cursor.fetchall()]
    print(bank_cols)
    
    # Needs config?
    if "config" not in bank_cols:
        print("Adding 'config' to banks...")
        cursor.execute("ALTER TABLE banks ADD COLUMN config JSON")

    # Double check bot info
    if "bot_name" not in bank_cols:
         print("Adding 'bot_name' to banks...")
         cursor.execute("ALTER TABLE banks ADD COLUMN bot_name VARCHAR(100) DEFAULT 'AI Assistant'")
         
    if "bot_avatar_url" not in bank_cols:
         print("Adding 'bot_avatar_url' to banks...")
         cursor.execute("ALTER TABLE banks ADD COLUMN bot_avatar_url TEXT")
         
    if "welcome_message" not in bank_cols:
         print("Adding 'welcome_message' to banks...")
         cursor.execute("ALTER TABLE banks ADD COLUMN welcome_message TEXT DEFAULT 'How can I help you today?'")

    conn.commit()
    print("Schema fix complete.")

except Exception as e:
    print(f"Error: {e}")

finally:
    conn.close()
