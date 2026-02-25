import requests
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from typing import List, Dict, Optional
from app.config import settings
import time
import re
from urllib.parse import urljoin, urlparse
import asyncio


class WebScraper:
    """Web scraping service for extracting content from bank websites"""
    
    def __init__(self):
        self.delay = settings.SCRAPING_DELAY
        self.user_agent = settings.USER_AGENT
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': self.user_agent})
    
    def scrape_static_page(self, url: str) -> Optional[Dict]:
        """Scrape a static HTML page using BeautifulSoup"""
        try:
            time.sleep(self.delay)  # Rate limiting
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Extract title
            title = soup.find('title')
            title_text = title.get_text().strip() if title else ""
            
            # Extract main content
            main_content = soup.find('main') or soup.find('article') or soup.find('body')
            text = main_content.get_text(separator='\n', strip=True) if main_content else ""
            
            # Clean text
            text = self._clean_text(text)
            
            # Extract links
            links = []
            for link in soup.find_all('a', href=True):
                href = urljoin(url, link['href'])
                if self._is_same_domain(url, href):
                    links.append(href)
            
            return {
                'url': url,
                'title': title_text,
                'content': text,
                'links': list(set(links)),
                'content_type': 'html'
            }
        
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            return None
    
    async def scrape_dynamic_page(self, url: str) -> Optional[Dict]:
        """Scrape a dynamic page using Playwright"""
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                
                try:
                    await page.goto(url, wait_until='domcontentloaded', timeout=60000)
                    await asyncio.sleep(5)  # Wait for dynamic content and potential popups
                except Exception as e:
                    print(f"Navigation timeout/error for {url}, trying to proceed anyway: {e}")
                
                # Try to close common popups/modals
                try:
                    # Generic selectors for close buttons
                    close_selectors = [
                        "button[aria-label='Close']",
                        ".close-button",
                        ".modal-close",
                        ".popup-close",
                        "text=Close",
                        "text=×",
                        "div[class*='close']",
                        "button[class*='close']"
                    ]
                    
                    for selector in close_selectors:
                        try:
                            if await page.is_visible(selector, timeout=1000):
                                await page.click(selector)
                                print(f"Closed popup with selector: {selector}")
                                await asyncio.sleep(1)
                        except:
                            pass
                            
                except Exception as e:
                    print(f"Error handling popups: {e}")
                
                # Get page content
                content = await page.content()
                title = await page.title()
                
                await browser.close()
                
                # Parse with BeautifulSoup
                soup = BeautifulSoup(content, 'html.parser')
                
                # Remove unwanted elements
                for script in soup(["script", "style", "nav", "footer", "header"]):
                    script.decompose()
                
                main_content = soup.find('main') or soup.find('article') or soup.find('body')
                text = main_content.get_text(separator='\n', strip=True) if main_content else ""
                text = self._clean_text(text)
                
                # Extract links
                links = []
                for link in soup.find_all('a', href=True):
                    href = urljoin(url, link['href'])
                    if self._is_same_domain(url, href):
                        links.append(href)
                
                return {
                    'url': url,
                    'title': title,
                    'content': text,
                    'links': list(set(links)),
                    'content_type': 'html'
                }
        
        except Exception as e:
            print(f"Error scraping dynamic page {url}: {e}")
            return None
    
    def find_pdf_links(self, url: str) -> List[str]:
        """Find all PDF links on a page"""
        try:
            response = self.session.get(url, timeout=30)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            pdf_links = []
            for link in soup.find_all('a', href=True):
                href = link['href']
                if href.lower().endswith('.pdf'):
                    full_url = urljoin(url, href)
                    pdf_links.append(full_url)
            
            return pdf_links
        
        except Exception as e:
            print(f"Error finding PDF links on {url}: {e}")
            return []
    
    def download_pdf(self, url: str, save_path: str) -> bool:
        """Download a PDF file"""
        try:
            time.sleep(self.delay)
            response = self.session.get(url, timeout=60)
            response.raise_for_status()
            
            with open(save_path, 'wb') as f:
                f.write(response.content)
            
            return True
        
        except Exception as e:
            print(f"Error downloading PDF {url}: {e}")
            return False
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = re.sub(r' +', ' ', text)
        
        # Remove very short lines (likely navigation/menu items)
        lines = text.split('\n')
        cleaned_lines = [line for line in lines if len(line.strip()) > 3]
        
        return '\n'.join(cleaned_lines).strip()
    
    def get_sitemap_urls(self, sitemap_url: str) -> List[str]:
        """Extract URLs from a sitemap XML"""
        try:
            response = self.session.get(sitemap_url, timeout=30)
            if response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.content, 'xml')
            urls = []
            
            # Standard sitemap
            for url in soup.find_all('url'):
                loc = url.find('loc')
                if loc and loc.text:
                    urls.append(loc.text.strip())
            
            # Sitemap index (sitemap of sitemaps)
            if not urls:
                for sitemap in soup.find_all('sitemap'):
                    loc = sitemap.find('loc')
                    if loc and loc.text:
                        # Recursively get URLs from sub-sitemaps
                        urls.extend(self.get_sitemap_urls(loc.text.strip()))
            
            return list(set(urls))
            
        except Exception as e:
            print(f"Error fetching sitemap {sitemap_url}: {e}")
            return []

    def _is_same_domain(self, base_url: str, check_url: str) -> bool:
        """Check if two URLs are from the same domain"""
        base_domain = urlparse(base_url).netloc
        check_domain = urlparse(check_url).netloc
        return base_domain == check_domain


# Global scraper instance
web_scraper = WebScraper()
