from sqlalchemy import create_engine, text
from app.config import settings

# Force SQLite for this update as we saw banksense.db in the directory
DATABASE_URL = "sqlite:///./banksense.db"

def update_schema():
    print(f"🔌 Connecting to {DATABASE_URL}...")
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        # Add is_mobank_subscribed to customer_accounts if not exists
        try:
            conn.execute(text("ALTER TABLE customer_accounts ADD COLUMN is_mobank_subscribed BOOLEAN DEFAULT 0;"))
            print("✅ Added 'is_mobank_subscribed' column to 'customer_accounts'")
        except Exception as e:
            if "duplicate column" in str(e) or "duplicate name" in str(e):
                print("ℹ️ Column 'is_mobank_subscribed' already exists (or table issue).")
            else:
                print(f"⚠️ Warning: {e}")
        
        # Add is_mobank_blocked to customer_accounts if not exists
        try:
            conn.execute(text("ALTER TABLE customer_accounts ADD COLUMN is_mobank_blocked BOOLEAN DEFAULT 0;"))
            print("✅ Added 'is_mobank_blocked' column to 'customer_accounts'")
        except Exception as e:
            if "duplicate column" in str(e) or "duplicate name" in str(e):
                print("ℹ️ Column 'is_mobank_blocked' already exists.")
            else:
                print(f"⚠️ Warning: {e}")

        conn.commit()

if __name__ == "__main__":
    update_schema()
