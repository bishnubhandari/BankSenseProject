from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, HttpUrl
from typing import Optional
from app.database import get_db
from app.services.web_scraper import web_scraper
from app.services.simple_scraper import simple_scraper
from app.services.vector_store import get_or_create_collection
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

class ScrapeRequest(BaseModel):
    url: HttpUrl
    bank_id: int
    max_pages: Optional[int] = 50
    max_depth: Optional[int] = 3
    deep_crawl: Optional[bool] = True

class ScrapeResponse(BaseModel):
    status: str
    message: str
    pages_scraped: int
    task_id: Optional[str] = None

def scrape_and_index(url: str, bank_id: int, bank_slug: str, max_pages: int, max_depth: int, deep_crawl: bool):
    """Background task to scrape website and index content"""
    try:
        logger.info(f"Starting scraping task for {url}")
        
        # Try Selenium first (handles JavaScript and tabs)
        scraped_data = []
        try:
            if deep_crawl:
                scraped_data = web_scraper.scrape_website(
                    start_url=str(url),
                    max_pages=max_pages,
                    max_depth=max_depth
                )
            else:
                content = web_scraper.scrape_single_page(str(url))
                scraped_data = [content] if content else []
        except Exception as e:
            logger.warning(f"Selenium scraping failed: {e}. Falling back to simple scraper...")
        
        # Fallback to simple scraper if Selenium fails
        if not scraped_data:
            logger.info("Using simple scraper as fallback")
            if deep_crawl:
                scraped_data = simple_scraper.scrape_website(
                    start_url=str(url),
                    max_pages=max_pages,
                    max_depth=max_depth
                )
            else:
                content = simple_scraper.scrape_single_page(str(url))
                scraped_data = [content] if content else []
        
        if not scraped_data:
            logger.error("No content scraped")
            return
        
        # Use bank_slug for collection name (matches chat API)
        collection_name = f"bank_{bank_slug}"
        collection = get_or_create_collection(collection_name)
        
        logger.info(f"Indexing {len(scraped_data)} pages to {collection_name}")
        
        for idx, page_data in enumerate(scraped_data):
            try:
                # Create document ID
                doc_id = f"scraped_{hash(page_data['url'])}_{idx}"
                
                # Add to vector store
                collection.add(
                    documents=[page_data['content']],
                    ids=[doc_id],
                    metadatas=[{
                        'source': page_data['url'],
                        'title': page_data.get('title', ''),
                        'type': 'scraped_content',
                        'scraped_at': str(idx)
                    }]
                )
                
                logger.info(f"Indexed page {idx + 1}/{len(scraped_data)}: {page_data['url']}")
                
            except Exception as e:
                logger.error(f"Error indexing page {page_data['url']}: {e}")
                continue
        
        logger.info(f"Scraping and indexing complete. {len(scraped_data)} pages indexed.")
        
    except Exception as e:
        logger.error(f"Error in scrape_and_index: {e}")

@router.post("/scrape", response_model=ScrapeResponse)
async def scrape_website_endpoint(
    request: ScrapeRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Scrape a website and index its content
    
    - **url**: The starting URL to scrape
    - **bank_id**: The bank ID to associate the content with
    - **max_pages**: Maximum number of pages to scrape (default: 50)
    - **max_depth**: Maximum depth of crawling (default: 3)
    - **deep_crawl**: Whether to follow links and crawl deeply (default: True)
    """
    try:
        # Get bank to retrieve slug
        from app.models import Bank
        bank = db.query(Bank).filter(Bank.id == request.bank_id).first()
        if not bank:
            raise HTTPException(status_code=404, detail="Bank not found")
        
        # Add scraping task to background
        background_tasks.add_task(
            scrape_and_index,
            str(request.url),
            request.bank_id,
            bank.slug,
            request.max_pages,
            request.max_depth,
            request.deep_crawl
        )
        
        return ScrapeResponse(
            status="started",
            message=f"Scraping started for {request.url}. This may take a few minutes.",
            pages_scraped=0,
            task_id=f"scrape_{request.bank_id}_{hash(str(request.url))}"
        )
        
    except Exception as e:
        logger.error(f"Error starting scrape: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/scrape-sync", response_model=ScrapeResponse)
async def scrape_website_sync(
    request: ScrapeRequest,
    db: Session = Depends(get_db)
):
    """
    Scrape a website synchronously (blocks until complete)
    Use this for small websites or single pages
    """
    try:
        # Get bank to retrieve slug
        from app.models import Bank
        bank = db.query(Bank).filter(Bank.id == request.bank_id).first()
        if not bank:
            raise HTTPException(status_code=400, detail="Bank not found")
        
        # Try Selenium first (handles JavaScript and tabs)
        scraped_data = []
        try:
            if request.deep_crawl:
                scraped_data = web_scraper.scrape_website(
                    start_url=str(request.url),
                    max_pages=request.max_pages,
                    max_depth=request.max_depth
                )
            else:
                content = web_scraper.scrape_single_page(str(request.url))
                scraped_data = [content] if content else []
        except Exception as e:
            logger.warning(f"Selenium scraping failed: {e}. Falling back to simple scraper...")
        
        # Fallback to simple scraper if Selenium fails
        if not scraped_data:
            logger.info("Using simple scraper as fallback")
            if request.deep_crawl:
                scraped_data = simple_scraper.scrape_website(
                    start_url=str(request.url),
                    max_pages=request.max_pages,
                    max_depth=request.max_depth
                )
            else:
                content = simple_scraper.scrape_single_page(str(request.url))
                scraped_data = [content] if content else []
        
        if not scraped_data:
            raise HTTPException(status_code=400, detail="No content could be scraped")
        
        # Use bank_slug for collection name (matches chat API)
        collection_name = f"bank_{bank.slug}"
        collection = get_or_create_collection(collection_name)
        
        for idx, page_data in enumerate(scraped_data):
            try:
                doc_id = f"scraped_{hash(page_data['url'])}_{idx}"
                collection.add(
                    documents=[page_data['content']],
                    ids=[doc_id],
                    metadatas=[{
                        'source': page_data['url'],
                        'title': page_data['title'],
                        'type': 'scraped_content',
                        'length': page_data['length']
                    }]
                )
            except Exception as e:
                logger.error(f"Error indexing page: {e}")
                continue
        
        return ScrapeResponse(
            status="completed",
            message=f"Successfully scraped and indexed {len(scraped_data)} pages",
            pages_scraped=len(scraped_data)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in scrape_website_sync: {e}")
        raise HTTPException(status_code=500, detail=str(e))
