from app.database import engine, Base
from app.models import ChatSession, ActionToken
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_chat_tables():
    logger.info("Creating chat tables if not exist...")
    try:
        # Create all tables found in metadata that don't exist in DB
        # Specifically targeting the new models by importing them above
        Base.metadata.create_all(bind=engine)
        logger.info("Chat tables created successfully.")
    except Exception as e:
        logger.error(f"Error creating chat tables: {e}")

if __name__ == "__main__":
    init_chat_tables()
