from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, HttpUrl
from typing import Optional
from datetime import datetime
from app.database import get_db
from app.services.crawler_service import PlaywrightCrawler
from app.services.vector_store import get_or_create_collection
from app.models_scraping import ScrapingLog, ScrapedPageDetail
from app.models import Bank
import logging
import json
import time
import hashlib

router = APIRouter()
logger = logging.getLogger(__name__)

class ScrapeRequestV3(BaseModel):
    url: HttpUrl
    bank_id: int
    max_pages: Optional[int] = 20
    max_depth: int = 2
    clear_old_data: bool = True

class ScrapeResponse(BaseModel):
    status: str
    message: str
    log_id: int

async def run_crawler_task(
    url: str,
    bank_id: int,
    bank_slug: str,
    max_pages: int,
    max_depth: int,
    clear_old_data: bool,
    log_id: int,
    db_session: Session
):
    """Background execution of Playwright Crawler"""
    try:
        log = db_session.query(ScrapingLog).filter(ScrapingLog.id == log_id).first()
        if not log: return

        log.status = "in_progress"
        db_session.commit()
        
        logger.info(f"🚀 [V3] Starting Playwright Crawl for {bank_slug}: {url}")
        
        # 1. Clear Old Data
        collection_name = f"bank_{bank_slug}"
        collection = get_or_create_collection(collection_name)
        if clear_old_data:
            try:
                 old = collection.get()
                 if old['ids']:
                     collection.delete(ids=old['ids'])
                     logger.info(f"🗑️ [V3] Cleared {len(old['ids'])} old docs")
            except: pass

        # 2. Run Crawler with Real-Time Indexing
        indexed_count = 0
        pages_scraped_count = 0
        scraped_urls_list = []
        
        CHUNK_SIZE = 1000
        CHUNK_OVERLAP = 200

        def on_page_scraped(page_data):
            # print(f"DEBUG: Processing page {page_data['url']}")
            nonlocal indexed_count, pages_scraped_count
            
            pages_scraped_count += 1
            scraped_urls_list.append(page_data['url'])
            
            # Index Logic
            content = page_data['content']
            url_hash = hashlib.md5(page_data['url'].encode()).hexdigest()
            
            # Chunking
            chunks = []
            if len(content) > CHUNK_SIZE:
                 for i in range(0, len(content), CHUNK_SIZE - CHUNK_OVERLAP):
                    chunks.append(content[i:i + CHUNK_SIZE])
            else:
                 chunks.append(content)
                 
            # Create Detail Record
            try:
                detail = ScrapedPageDetail(
                    log_id=log_id,
                    url=str(page_data['url']),
                    title=str(page_data['title']),
                    depth=page_data['depth'],
                    chunks_count=len(chunks), 
                    status="success"
                )
                db_session.add(detail)
                db_session.commit() # Immediate visibility
            except Exception as e:
                logger.error(f"Failed to save page detail: {e}")
                db_session.rollback()
            
            # Update Log Progress (every 5 pages)
            if pages_scraped_count % 5 == 0:
                log.pages_scraped = pages_scraped_count
                log.pages_indexed = indexed_count
                db_session.commit()
            
            ids = []
            docs = []
            metas = []
            
            for i, chunk in enumerate(chunks):
                doc_id = f"pw_{url_hash}_{pages_scraped_count}_{i}"
                ids.append(doc_id)
                docs.append(chunk)
                metas.append({
                    "source": page_data['url'],
                    "title": page_data['title'],
                    "chunk": i,
                    "scraped_at": datetime.now().isoformat(),
                    "engine": "playwright"
                })
            
            if docs:
                collection.upsert(documents=docs, ids=ids, metadatas=metas)
                indexed_count += 1
                logger.info(f"   Indexed: {page_data['url']} ({len(chunks)} chunks)")

        # Start Crawl
        crawler = PlaywrightCrawler(headless=True)
        results = await crawler.crawl(
            url, 
            max_pages=max_pages, 
            max_depth=max_depth, 
            on_page_scraped=on_page_scraped
        )
        
        # 4. Finalize Log
        log.status = "completed"
        log.pages_scraped = pages_scraped_count
        log.pages_indexed = indexed_count
        log.completed_at = datetime.now()
        log.scraped_urls = json.dumps(scraped_urls_list[:100])
        db_session.commit()
        
        logger.info(f"✅ [V3] Crawl Complete. Indexed {indexed_count} pages.")

    except Exception as e:
        logger.error(f"❌ [V3] Crawl Failed: {e}")
        log.status = "failed"
        log.error_message = str(e)
        db_session.commit()

@router.post("/crawl", response_model=ScrapeResponse)
async def start_crawl_v3(
    request: ScrapeRequestV3,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Start a V3 (Playwright) scraping job.
    """
    # Get Bank Slug
    bank = db.query(Bank).filter(Bank.id == request.bank_id).first()
    if not bank:
        raise HTTPException(status_code=404, detail="Bank not found")
        
    # Create Log
    log = ScrapingLog(
        bank_id=request.bank_id,
        start_url=str(request.url),
        status="pending",
        started_at=datetime.now()
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    
    # Start Task
    background_tasks.add_task(
        run_crawler_task,
        str(request.url),
        request.bank_id,
        bank.slug,
        request.max_pages,
        request.max_depth,
        request.clear_old_data,
        log.id,
        db
    )
    
    return {
        "status": "started",
        "message": f"Playwright crawler started for {bank.name}",
        "log_id": log.id
    }
