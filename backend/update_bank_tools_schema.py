from sqlalchemy import create_engine, text
import os

# Force SQLite for this update as we saw banksense.db in the directory
DATABASE_URL = "sqlite:///./banksense.db"

def update_schema():
    print(f"🔌 Connecting to {DATABASE_URL}...")
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        # Add parameter_mapping to bank_tools if not exists
        try:
            conn.execute(text("ALTER TABLE bank_tools ADD COLUMN parameter_mapping TEXT;"))
            print("✅ Added 'parameter_mapping' column to 'bank_tools'")
        except Exception as e:
            if "duplicate column" in str(e) or "duplicate name" in str(e):
                print("ℹ️ Column 'parameter_mapping' already exists (or table issue).")
            else:
                print(f"⚠️ Warning (bank_tools): {e}")
        
        # Add response_mapping to bank_tools if not exists
        try:
            conn.execute(text("ALTER TABLE bank_tools ADD COLUMN response_mapping TEXT;"))
            print("✅ Added 'response_mapping' column to 'bank_tools'")
        except Exception as e:
            if "duplicate column" in str(e) or "duplicate name" in str(e):
                print("ℹ️ Column 'response_mapping' already exists.")
            else:
                print(f"⚠️ Warning (bank_tools): {e}")

        conn.commit()

if __name__ == "__main__":
    update_schema()
