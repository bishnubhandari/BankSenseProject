"""
Production Scraping API with Logging and Auto-Unlearning
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, HttpUrl
from typing import Optional
from datetime import datetime
from app.database import get_db
from app.services.robust_scraper import RobustWebScraper
from app.services.vector_store import get_or_create_collection
from app.models_scraping import ScrapingLog, ScrapedPageDetail
import logging
import json
import time
import hashlib

router = APIRouter()
logger = logging.getLogger(__name__)

class ScrapeRequest(BaseModel):
    url: HttpUrl
    bank_id: int
    max_pages: Optional[int] = None  # None = unlimited
    max_depth: int = 10
    deep_crawl: bool = True
    clear_old_data: bool = True  # Auto-unlearn old content

class ScrapeResponse(BaseModel):
    status: str
    message: str
    pages_scraped: int
    log_id: Optional[int] = None

class VectorSearchRequest(BaseModel):
    bank_id: int
    query: str
    limit: int = 5

@router.post("/vector-search")
async def vector_search_endpoint(
    request: VectorSearchRequest,
    db: Session = Depends(get_db)
):
    """Debug endpoint to search vector store directly"""
    from app.models import Bank
    bank = db.query(Bank).filter(Bank.id == request.bank_id).first()
    if not bank:
        raise HTTPException(status_code=404, detail="Bank not found")
        
    collection_name = f"bank_{bank.slug}"
    try:
        collection = get_or_create_collection(collection_name)
        results = collection.query(
            query_texts=[request.query],
            n_results=request.limit,
            include=['documents', 'metadatas', 'distances']
        )
        
        output = []
        if results['documents']:
             for i, doc in enumerate(results['documents'][0]):
                 meta = results['metadatas'][0][i] if results['metadatas'] else {}
                 score = results['distances'][0][i] if results['distances'] else 0
                 
                 output.append({
                     "content": doc,
                     "source": meta.get("source", "unknown"),
                     "scraped_at": meta.get("scraped_at", None),
                     "score": score,
                     "chunk_index": i
                 })
                 
        return output
        
    except Exception as e:
        logger.error(f"Vector search failed: {e}")
        # Return empty list or error detail? Empty list is safer for UI
        return []

def scrape_and_index_with_logging(
    url: str, 
    bank_id: int, 
    bank_slug: str,
    max_pages: Optional[int],
    max_depth: int,
    deep_crawl: bool,
    clear_old_data: bool,
    log_id: int,
    db_session: Session
):
    """Background task with comprehensive logging and auto-unlearning"""
    start_time = time.time()
    
    try:
        # Get the log entry
        log = db_session.query(ScrapingLog).filter(ScrapingLog.id == log_id).first()
        if not log:
            logger.error(f"Log entry {log_id} not found")
            return
        
        log.status = "in_progress"
        db_session.commit()
        
        logger.info(f"🚀 Starting scrape for {bank_slug}: {url}")
        
        # Step 1: Clear old data if requested (auto-unlearn)
        collection_name = f"bank_{bank_slug}"
        collection = get_or_create_collection(collection_name)
        
        if clear_old_data:
            try:
                logger.info(f"🗑️  Clearing old data from {collection_name}")
                # Get all IDs and delete
                old_data = collection.get()
                if old_data['ids']:
                    collection.delete(ids=old_data['ids'])
                    logger.info(f"✅ Cleared {len(old_data['ids'])} old documents")
            except Exception as e:
                logger.warning(f"Could not clear old data: {e}")
        
        # Step 2: Scrape website (Instantiate new scraper for thread safety)
        scraper = RobustWebScraper()
        checkpoint_file = f"/tmp/scrape_checkpoint_{bank_id}_{log_id}.json"
        
        def progress_callback(visited, scraped):
            """Update progress in database"""
            try:
                log.pages_scraped = visited
                log.pages_indexed = scraped
                db_session.commit()
            except:
                pass
        
        scraped_data = scraper.scrape_website(
            start_url=str(url),
            max_pages=max_pages,
            max_depth=max_depth,
            checkpoint_file=checkpoint_file,
            progress_callback=progress_callback
        )
        
        if not scraped_data:
            log.status = "failed"
            log.error_message = "No content scraped"
            db_session.commit()
            logger.error("❌ No content scraped")
            return
        
        # Step 3: Index all content
        logger.info(f"📝 Indexing {len(scraped_data)} pages to {collection_name}")
        
        indexed_count = 0
        failed_count = 0
        
        for idx, page_data in enumerate(scraped_data):
            try:
                url_hash = hashlib.md5(page_data['url'].encode()).hexdigest()
                content = page_data['content']
                
                # Simple Chunking Strategy
                CHUNK_SIZE = 1000
                CHUNK_OVERLAP = 200
                
                chunks = []
                if len(content) > CHUNK_SIZE:
                    for i in range(0, len(content), CHUNK_SIZE - CHUNK_OVERLAP):
                        chunks.append(content[i:i + CHUNK_SIZE])
                else:
                    chunks.append(content)
                
                # Prepare batch for upsert
                ids = []
                docs = []
                metas = []
                
                for i, chunk in enumerate(chunks):
                    doc_id = f"scraped_{url_hash}_{idx}_{i}"
                    ids.append(doc_id)
                    docs.append(chunk)
                    metas.append({
                        'source': page_data['url'],
                        'title': page_data.get('title', ''),
                        'type': 'scraped_content',
                        'chunk_index': i,
                        'total_chunks': len(chunks),
                        'tabs_clicked': page_data.get('tabs_clicked', 0),
                        'scraped_at': datetime.now().isoformat()
                    })
                
                collection.upsert(
                    documents=docs,
                    ids=ids,
                    metadatas=metas
                )
                
                indexed_count += 1
                logger.debug(f"Indexed {idx + 1}/{len(scraped_data)}: {page_data['url']}")
                
            except Exception as e:
                failed_count += 1
                logger.error(f"Error indexing {page_data['url']}: {e}")
                continue
        
        # Step 4: Update log with final status
        end_time = time.time()
        duration = end_time - start_time
        
        log.status = "completed"
        log.pages_scraped = len(scraper.visited_urls)
        log.pages_indexed = indexed_count
        log.pages_failed = failed_count
        log.completed_at = datetime.now()
        log.duration_seconds = duration
        log.scraped_urls = json.dumps(list(scraper.visited_urls)[:100])  # Store first 100
        
        db_session.commit()
        
        logger.info(f"✅ Scraping complete for {bank_slug}!")
        logger.info(f"   📊 Pages scraped: {log.pages_scraped}")
        logger.info(f"   📝 Pages indexed: {log.pages_indexed}")
        logger.info(f"   ❌ Pages failed: {log.pages_failed}")
        logger.info(f"   ⏱️  Duration: {duration:.2f}s ({duration/60:.2f} minutes)")
        
    except Exception as e:
        logger.error(f"❌ Fatal error in scraping: {e}")
        
        # Update log with error
        try:
            log.status = "failed"
            log.error_message = str(e)
            log.completed_at = datetime.now()
            log.duration_seconds = time.time() - start_time
            db_session.commit()
        except:
            pass

@router.post("/scrape", response_model=ScrapeResponse)
async def scrape_website_endpoint(
    request: ScrapeRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Production scraping endpoint with logging and auto-unlearning
    
    Features:
    - Unlimited pages (set max_pages=None)
    - Deep crawling up to max_depth (default: 10)
    - Automatic retry on failures
    - Resumable from checkpoints
    - Auto-unlearns old content
    - Comprehensive logging
    - Progress tracking
    """
    try:
        # Get bank
        from app.models import Bank
        bank = db.query(Bank).filter(Bank.id == request.bank_id).first()
        if not bank:
            raise HTTPException(status_code=404, detail="Bank not found")
        
        # Create log entry
        log = ScrapingLog(
            bank_id=request.bank_id,
            bank_slug=bank.slug,
            status="started",
            start_url=str(request.url),
            max_pages=request.max_pages or 0,
            max_depth=request.max_depth
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        
        # Start background task
        background_tasks.add_task(
            scrape_and_index_with_logging,
            str(request.url),
            request.bank_id,
            bank.slug,
            request.max_pages,
            request.max_depth,
            request.deep_crawl,
            request.clear_old_data,
            log.id,
            db
        )
        
        return ScrapeResponse(
            status="started",
            message=f"Scraping started for {bank.name}. Check logs for progress.",
            pages_scraped=0,
            log_id=log.id
        )
        
    except Exception as e:
        logger.error(f"Error starting scrape: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/logs/{bank_id}")
async def get_scraping_logs(
    bank_id: int,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """Get scraping logs for a bank"""
    logs = db.query(ScrapingLog).filter(
        ScrapingLog.bank_id == bank_id
    ).order_by(ScrapingLog.started_at.desc()).limit(limit).all()
    
    return [
        {
            "id": log.id,
            "status": log.status,
            "start_url": log.start_url,
            "pages_scraped": log.pages_scraped,
            "pages_indexed": log.pages_indexed,
            "pages_failed": log.pages_failed,
            "started_at": log.started_at.isoformat() if log.started_at else None,
            "completed_at": log.completed_at.isoformat() if log.completed_at else None,
            "duration_seconds": log.duration_seconds,
            "error_message": log.error_message
        }
        for log in logs
    ]

@router.get("/logs/detail/{log_id}")
async def get_scraping_log_detail(
    log_id: int,
    db: Session = Depends(get_db)
):
    """Get detailed scraping log"""
    log = db.query(ScrapingLog).filter(ScrapingLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Log not found")
    
    scraped_urls = []
    if log.scraped_urls:
        try:
            scraped_urls = json.loads(log.scraped_urls)
        except:
            pass
    
    return {
        "id": log.id,
        "bank_id": log.bank_id,
        "bank_slug": log.bank_slug,
        "status": log.status,
        "start_url": log.start_url,
        "pages_scraped": log.pages_scraped,
        "pages_indexed": log.pages_indexed,
        "pages_failed": log.pages_failed,
        "max_pages": log.max_pages,
        "max_depth": log.max_depth,
        "started_at": log.started_at.isoformat() if log.started_at else None,
        "completed_at": log.completed_at.isoformat() if log.completed_at else None,
        "duration_seconds": log.duration_seconds,
        "duration_minutes": round(log.duration_seconds / 60, 2) if log.duration_seconds else None,
        "error_message": log.error_message,
        "scraped_urls": scraped_urls[:50]  # First 50 URLs
    }

@router.get("/logs/{log_id}/pages")
async def get_log_pages(
    log_id: int,
    db: Session = Depends(get_db)
):
    """Get all pages scraped in a specific job"""
    pages = db.query(ScrapedPageDetail).filter(
        ScrapedPageDetail.log_id == log_id
    ).order_by(ScrapedPageDetail.id.asc()).all()
    
    return [
        {
            "id": p.id,
            "url": p.url,
            "title": p.title,
            "depth": p.depth,
            "chunks_count": p.chunks_count,
            "status": p.status,
            "created_at": p.created_at.isoformat() if p.created_at else None
        }
        for p in pages
    ]
