from playwright.async_api import async_playwright, Page
from bs4 import BeautifulSoup
import time
import logging
import asyncio
from typing import List, Dict, Set, Optional
from urllib.parse import urlparse, urljoin

logger = logging.getLogger(__name__)

class PlaywrightCrawler:
    """
    Next-Generation Crawler (Async)
    """
    
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.visited_urls: Set[str] = set()
        self.scraped_data: List[Dict] = []
        self.base_domain = ""
        
    def is_valid_link(self, url: str) -> bool:
        try:
            parsed = urlparse(url)
            base_parsed = urlparse(self.base_domain)
            net1 = parsed.netloc.replace('www.', '')
            net2 = base_parsed.netloc.replace('www.', '')
            if net1 != net2: return False
            skip = ['.pdf', '.jpg', '.png', '.zip', '.exe', '.mp4']
            if any(url.lower().endswith(ext) for ext in skip): return False
            return True
        except: return False

    async def interact_with_page(self, page: Page) -> List[str]:
        snapshots = set()
        
        # 0. Smart Scroll (Trigger intersection observers)
        try:
            # Scroll Down
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await page.wait_for_timeout(1500)
            
            # Scroll Up (Some headers/elements reveal on scroll up)
            await page.evaluate("window.scrollTo(0, 0)")
            await page.wait_for_timeout(500)
            
            # Scroll Down again for good measure
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await page.wait_for_timeout(1000)
        except: pass

        try:
            content = await page.content()
            snapshots.add(content)
        except: pass
            
        selectors = [
            "role=tab", ".nav-link", ".tab-title", 
            "button[aria-expanded='false']", ".accordion-button",
            "text=Management Committee", "text=Board of Directors",
            "text=Show More", "text=Read More",
            # FAQ specific guesses
            ".faq-title", ".faq-question", ".question", 
            ".card-header", "h3", "h4", 
            "div[role='button']",
            # Generic Question finding
            ":text-matches('\\?')"  # Playwright regex selector? No, usage: text=re.compile
        ]
        
        # Add Generic Text Search for Questions
        try:
            questions = await page.get_by_text("?", exact=False).all()
            for q in questions:
                 if await q.is_visible():
                     txt = await q.text_content()
                     if txt and "?" in txt and len(txt) < 150:
                         print(f"DEBUG: Clicking Question '{txt.strip()[:30]}...'")
                         await q.click(timeout=500)
                         await page.wait_for_timeout(300)
                         snapshots.add(await page.content())
        except: pass

        logger.info(f"    🖱️  Interacting with page elements...")
        
        for selector in selectors:
            try:
                elements = await page.locator(selector).all()
                if not elements: continue
                    
                for el in elements:
                    if not await el.is_visible(): continue
                    try:
                        # Log what we click
                        txt = await el.text_content()
                        if not txt or not txt.strip(): continue
                        
                        # Only click if it looks interactive or header
                        if len(txt) < 100: 
                            print(f"DEBUG: Clicking '{txt.strip()[:30]}...' (Selector: {selector})")
                            await el.click(timeout=1000)
                            await page.wait_for_timeout(300) # Fast click
                            snapshots.add(await page.content())
                    except: continue
            except: continue
                
        return list(snapshots)

    def extract_text_from_html(self, html_content: str) -> str:
        soup = BeautifulSoup(html_content, 'html.parser')
        for script in soup(["script", "style", "noscript", "svg"]):
            script.decompose()
        return soup.get_text(separator='\n\n', strip=True)

    async def crawl(self, start_url: str, max_pages: int = 20, max_depth: int = 2, on_page_scraped=None):
        self.base_domain = start_url
        queue = [(start_url, 0)]
        self.visited_urls.add(start_url)
        
        logger.info(f"🕷️  Starting ASYNC crawler on {start_url}")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/120.0.0.0 Safari/537.36",
                viewport={'width': 1280, 'height': 800}
            )
            
            page = await context.new_page()
            
            while queue and len(self.scraped_data) < max_pages:
                url, depth = queue.pop(0)
                if depth > max_depth: continue
                    
                logger.info(f"📂 Visiting ({len(self.scraped_data) + 1}/{max_pages}): {url}")
                
                try:
                    # Robust Load
                    await page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    try:
                        await page.wait_for_load_state("networkidle", timeout=5000)
                    except:
                        logger.warning(f"Network idle timeout on {url}, proceeding...")
                    
                    await page.wait_for_timeout(1000)
                    
                    html_snapshots = await self.interact_with_page(page)
                    
                    full_text = ""
                    for snap in html_snapshots:
                        text = self.extract_text_from_html(snap)
                        full_text += text + "\n\n--- SECTION BREAK ---\n\n"
                        
                    page_data = {
                        "url": url,
                        "title": await page.title(),
                        "content": full_text,
                        "depth": depth
                    }
                    self.scraped_data.append(page_data)
                    
                    if on_page_scraped:
                        try:
                            # If callback is async, await it. If sync, call it.
                            if asyncio.iscoroutinefunction(on_page_scraped):
                                await on_page_scraped(page_data)
                            else:
                                on_page_scraped(page_data)
                        except Exception as e:
                            logger.error(f"Callback error: {e}")
                    
                    if depth < max_depth:
                        # Async evaluate
                        links = await page.locator("a").evaluate_all("els => els.map(e => e.href)")
                        valid_count = 0
                        for link in links:
                            link = link.split('#')[0]
                            if link not in self.visited_urls and self.is_valid_link(link):
                                self.visited_urls.add(link)
                                queue.append((link, depth + 1))
                                valid_count += 1
                        
                        print(f"DEBUG: Found {len(links)} links. Added {valid_count} to queue.")
                        
                except Exception as e:
                    logger.error(f"❌ Error crawling {url}: {e}")
                    
            await browser.close()
            
        return self.scraped_data
