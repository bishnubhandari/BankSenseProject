from sqlalchemy import create_engine, text
from app.config import settings

# Force SQLite
DATABASE_URL = "sqlite:///./banksense.db"

def update_schema():
    print(f"🔌 Connecting to {DATABASE_URL}...")
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        # 1. Verification Config
        try:
            conn.execute(text("ALTER TABLE bank_tools ADD COLUMN requires_verification BOOLEAN DEFAULT 0;"))
            print("✅ Added 'requires_verification'")
        except: pass
        
        try:
            conn.execute(text("ALTER TABLE bank_tools ADD COLUMN verification_api TEXT;"))
            print("✅ Added 'verification_api'")
        except: pass

        # 2. OTP Config
        try:
            conn.execute(text("ALTER TABLE bank_tools ADD COLUMN requires_otp BOOLEAN DEFAULT 0;"))
            print("✅ Added 'requires_otp'")
        except: pass

        try:
            conn.execute(text("ALTER TABLE bank_tools ADD COLUMN otp_channel VARCHAR(20) DEFAULT 'mobile';")) # mobile, email, both
            print("✅ Added 'otp_channel'")
        except: pass

        try:
            conn.execute(text("ALTER TABLE bank_tools ADD COLUMN otp_gen_api TEXT;"))
            print("✅ Added 'otp_gen_api'")
        except: pass

        try:
            conn.execute(text("ALTER TABLE bank_tools ADD COLUMN otp_verify_api TEXT;"))
            print("✅ Added 'otp_verify_api'")
        except: pass

        conn.commit()

if __name__ == "__main__":
    update_schema()
