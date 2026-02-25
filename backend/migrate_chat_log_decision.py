from sqlalchemy import create_engine, text
from app.config import settings
import json

def add_decision_metadata_column():
    # Use SQLite directly as per app/database.py
    DATABASE_URL = "sqlite:///./banksense.db"
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        try:
            # Check if column exists
            result = conn.execute(text("PRAGMA table_info(chat_logs)"))
            columns = [row[1] for row in result.fetchall()]
            
            if 'decision_metadata' not in columns:
                print("Adding decision_metadata column to chat_logs...")
                conn.execute(text("ALTER TABLE chat_logs ADD COLUMN decision_metadata JSON"))
                print("✅ Column added successfully.")
            else:
                print("ℹ️ Column decision_metadata already exists.")
                
        except Exception as e:
            print(f"❌ Error adding column: {e}")

if __name__ == "__main__":
    add_decision_metadata_column()
