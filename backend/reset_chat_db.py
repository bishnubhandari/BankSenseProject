from sqlalchemy import create_engine, text

# Use direct SQLite URL as per app/database.py
DATABASE_URL = "sqlite:///./banksense.db"
engine = create_engine(DATABASE_URL)

def reset_chat_history():
    with engine.connect() as conn:
        try:
            print("Truncating chat_logs...")
            conn.execute(text("DELETE FROM chat_logs"))
            
            print("Truncating chat_sessions...")
            conn.execute(text("DELETE FROM chat_sessions"))
            
            conn.commit()
            print("✅ Successfully cleared all chat history and sessions.")
        except Exception as e:
            print(f"❌ Error: {e}")
            conn.rollback()

if __name__ == "__main__":
    confirm = input("Are you sure you want to DELETE ALL CHAT HISTORY? (yes/no): ")
    if confirm.lower() == "yes":
        reset_chat_history()
    else:
        print("Aborted.")
