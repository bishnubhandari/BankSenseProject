import sqlite3
import os

DB_PATH = "banksense.db" # Valid path from root or backend depending on CWD, assuming running from backend dir where script is.
if not os.path.exists(DB_PATH):
    if os.path.exists("../banksense.db"):
        DB_PATH = "../banksense.db"

print(f"Checking schema at: {DB_PATH}")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

try:
    # Check users columns
    cursor.execute("PRAGMA table_info(users)")
    cols = [info[1] for info in cursor.fetchall()]
    print(f"Users columns: {cols}")
    
    if "bank_id" not in cols:
        print("Adding bank_id to users...")
        cursor.execute("ALTER TABLE users ADD COLUMN bank_id INTEGER REFERENCES banks(id)")
        
    if "full_name" not in cols:
        print("Adding full_name to users...")
        cursor.execute("ALTER TABLE users ADD COLUMN full_name VARCHAR(100)")
        
    if "mfa_enabled" not in cols:
        print("Adding mfa_enabled to users...")
        cursor.execute("ALTER TABLE users ADD COLUMN mfa_enabled BOOLEAN DEFAULT 0")
        
    if "mfa_secret" not in cols:
        print("Adding mfa_secret to users...")
        cursor.execute("ALTER TABLE users ADD COLUMN mfa_secret VARCHAR(255)")
    
    conn.commit()
    print("User schema check complete.")

except Exception as e:
    print(f"Error: {e}")

finally:
    conn.close()
