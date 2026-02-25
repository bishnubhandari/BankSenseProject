from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import User
from app.auth_security import get_password_hash
import bcrypt

def reset_password():
    db = SessionLocal()
    try:
        email = "admin@jbbl.com.np"
        user = db.query(User).filter(User.email == email).first()
        if user:
            print(f"Found user {email}")
            new_password = "admin123"
            hashed = get_password_hash(new_password)
            user.hashed_password = hashed
            db.commit()
            print(f"Password reset to '{new_password}'")
            
            # Verify immediately
            verify = bcrypt.checkpw(new_password.encode('utf-8'), user.hashed_password.encode('utf-8'))
            print(f"Verification check: {verify}")
        else:
            print("User not found")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    reset_password()
