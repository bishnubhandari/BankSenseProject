"""
Create initial admin user
Run this script once to create the first admin user
"""
import sqlite3
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Admin credentials
ADMIN_EMAIL = "admin@banksense.com"
ADMIN_PASSWORD = "admin123"  # Change this in production!

# Hash password
hashed_password = pwd_context.hash(ADMIN_PASSWORD)

# Connect to database
conn = sqlite3.connect('banksense.db')
cursor = conn.cursor()

# Check if admin exists
cursor.execute("SELECT id FROM users WHERE email = ?", (ADMIN_EMAIL,))
if cursor.fetchone():
    print(f"❌ Admin user {ADMIN_EMAIL} already exists!")
else:
    # Create admin user
    cursor.execute("""
        INSERT INTO users (email, hashed_password, role, is_active, created_at)
        VALUES (?, ?, 'admin', 1, datetime('now'))
    """, (ADMIN_EMAIL, hashed_password))
    
    conn.commit()
    print(f"✅ Admin user created successfully!")
    print(f"   Email: {ADMIN_EMAIL}")
    print(f"   Password: {ADMIN_PASSWORD}")
    print(f"\n⚠️  IMPORTANT: Change the password after first login!")

conn.close()
