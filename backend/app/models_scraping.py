"""
Scraping Log Models
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, Float
from sqlalchemy.sql import func
from app.database import Base

class ScrapingLog(Base):
    """Track scraping operations"""
    __tablename__ = "scraping_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, index=True)
    bank_slug = Column(String(100), index=True)
    
    # Status tracking
    status = Column(String(50), default="started")  # started, in_progress, completed, failed, paused
    
    # URLs
    start_url = Column(String(500))
    
    # Progress
    pages_scraped = Column(Integer, default=0)
    pages_indexed = Column(Integer, default=0)
    pages_failed = Column(Integer, default=0)
    current_depth = Column(Integer, default=0)
    
    # Configuration
    max_pages = Column(Integer, default=0)
    max_depth = Column(Integer, default=10)
    
    # Timing
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Float, nullable=True)
    
    # Details
    error_message = Column(Text, nullable=True)
    scraped_urls = Column(Text, nullable=True)  # JSON list of URLs
    
    # Resumability
    last_processed_url = Column(String(500), nullable=True)
    checkpoint_data = Column(Text, nullable=True)  # JSON for resume
    
    def __repr__(self):
        return f"<ScrapingLog {self.id}: {self.bank_slug} - {self.status}>"

class ScrapedPageDetail(Base):
    """Detailed record of each scraped page"""
    __tablename__ = "scraped_page_details"
    
    id = Column(Integer, primary_key=True, index=True)
    log_id = Column(Integer, index=True) # Linked to ScrapingLog
    url = Column(String(500), index=True)
    title = Column(String(500), nullable=True)
    depth = Column(Integer, default=0)
    status = Column(String(50), default="success") 
    chunks_count = Column(Integer, default=0)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<Page {self.url} (Chunks: {self.chunks_count})>"
