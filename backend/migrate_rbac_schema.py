import sqlite3
import os

DB_PATH = "backend/banksense.db"
if not os.path.exists(DB_PATH):
    print(f"Error: Database not found at {DB_PATH}")
    # try root
    if os.path.exists("banksense.db"):
        DB_PATH = "banksense.db"
    else:
        exit(1)

print(f"Updating schema at: {DB_PATH}")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

try:
    # 1. Add bank_id to roles
    try:
        cursor.execute("ALTER TABLE roles ADD COLUMN bank_id INTEGER REFERENCES banks(id)")
        print("Added 'bank_id' to roles.")
    except Exception as e:
        print(f"Skipping roles.bank_id: {e}")

    # 2. Add is_system to roles
    try:
        cursor.execute("ALTER TABLE roles ADD COLUMN is_system BOOLEAN DEFAULT 0")
        print("Added 'is_system' to roles.")
    except Exception as e:
        print(f"Skipping roles.is_system: {e}")
        
    # 3. Add created_at to roles
    try:
        cursor.execute("ALTER TABLE roles ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        print("Added 'created_at' to roles.")
    except Exception as e:
        print(f"Skipping roles.created_at: {e}")

    # 4. Add branch_id to users
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN branch_id INTEGER REFERENCES branches(id)")
        print("Added 'branch_id' to users.")
    except Exception as e:
        print(f"Skipping users.branch_id: {e}")

    conn.commit()
    print("Schema update complete.")

except Exception as e:
    print(f"Migration Access Error: {e}")

finally:
    conn.close()
