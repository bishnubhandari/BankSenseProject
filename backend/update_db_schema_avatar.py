from sqlalchemy import create_engine, text
from app.database import DATABASE_URL

def add_bot_avatar_column():
    """
    Add bot_avatar_url column to banks table
    """
    print(f"Connecting to database: {DATABASE_URL}")
    engine = create_engine(DATABASE_URL)
    
    from sqlalchemy import inspect
    
    with engine.connect() as conn:
        print("Checking if 'bot_avatar_url' column exists in 'banks' table...")
        
        inspector = inspect(engine)
        columns = [col['name'] for col in inspector.get_columns('banks')]
        
        if 'bot_avatar_url' in columns:
            print("Column 'bot_avatar_url' already exists.")
        else:
            print("Adding 'bot_avatar_url' column...")
            try:
                conn.execute(text("ALTER TABLE banks ADD COLUMN bot_avatar_url TEXT"))
                conn.commit()
                print("Successfully added 'bot_avatar_url' column.")
            except Exception as e:
                print(f"Error adding column: {e}")
                conn.rollback()

if __name__ == "__main__":
    add_bot_avatar_column()
