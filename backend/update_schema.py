from app.database import engine, Base
import app.models # Register models
from sqlalchemy import text
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def update_schema():
    print("Updating database schema...")
    with engine.connect() as conn:
        # 1. Update chat_sessions table
        try:
            # Check if columns exist
            result = conn.execute(text("PRAGMA table_info(chat_sessions)"))
            columns = [row[1] for row in result]
            
            if 'status' not in columns:
                print("Adding 'status' column to chat_sessions")
                conn.execute(text("ALTER TABLE chat_sessions ADD COLUMN status VARCHAR(50) DEFAULT 'bot'"))
            
            if 'assigned_agent_id' not in columns:
                print("Adding 'assigned_agent_id' column to chat_sessions")
                conn.execute(text("ALTER TABLE chat_sessions ADD COLUMN assigned_agent_id INTEGER REFERENCES users(id)"))
                
            if 'priority' not in columns:
                print("Adding 'priority' column to chat_sessions")
                conn.execute(text("ALTER TABLE chat_sessions ADD COLUMN priority INTEGER DEFAULT 1"))
            
            if 'queue_id' not in columns:
                print("Adding 'queue_id' column to chat_sessions")
                conn.execute(text("ALTER TABLE chat_sessions ADD COLUMN queue_id VARCHAR(50)"))
                
        except Exception as e:
            print(f"Error updating chat_sessions: {e}")

    # 2. Create chat_messages table (using SQLAlchemy create_all for missing tables)
    try:
        print("Creating missing tables (including chat_messages)...")
        Base.metadata.create_all(bind=engine)
    except Exception as e:
        print(f"Error creating tables: {e}")

if __name__ == "__main__":
    update_schema()
    print("Schema update complete.")
