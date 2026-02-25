
import sqlite3

db_path = "banksense.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE agent_workflows ADD COLUMN initial_message TEXT")
    print("Added initial_message column")
except Exception as e:
    print(f"Error adding initial_message: {e}")

try:
    cursor.execute("ALTER TABLE agent_workflows ADD COLUMN success_message TEXT")
    print("Added success_message column")
except Exception as e:
    print(f"Error adding success_message: {e}")

try:
    cursor.execute("ALTER TABLE agent_workflows ADD COLUMN failure_message TEXT")
    print("Added failure_message column")
except Exception as e:
    print(f"Error adding failure_message: {e}")

conn.commit()
conn.close()
