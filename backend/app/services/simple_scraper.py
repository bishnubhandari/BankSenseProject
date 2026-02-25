import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from typing import Set, List, Dict
import time
import logging

logger = logging.getLogger(__name__)

class SimpleWebScraper:
    """Simple web scraper using requests and BeautifulSoup (no Selenium required)"""
    
    def __init__(self):
        self.visited_urls: Set[str] = set()
        self.scraped_content: List[Dict[str, str]] = []
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def is_valid_url(self, url: str, base_domain: str) -> bool:
        """Check if URL is valid and belongs to the same domain"""
        try:
            parsed = urlparse(url)
            base_parsed = urlparse(base_domain)
            
            if parsed.netloc != base_parsed.netloc:
                return False
            
            skip_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.zip', '.exe', '.mp4', '.mp3']
            if any(url.lower().endswith(ext) for ext in skip_extensions):
                return False
            
            skip_paths = ['#', 'javascript:', 'mailto:', 'tel:', '/wp-admin', '/admin', '/login']
            if any(skip in url.lower() for skip in skip_paths):
                return False
            
            return True
        except:
            return False
    
    def extract_links(self, soup, base_url: str) -> Set[str]:
        """Extract all valid links from the page"""
        links = set()
        try:
            for anchor in soup.find_all('a', href=True):
                href = anchor['href']
                absolute_url = urljoin(base_url, href)
                absolute_url = absolute_url.split('#')[0]
                
                if self.is_valid_url(absolute_url, base_url):
                    links.add(absolute_url)
        except Exception as e:
            logger.error(f"Error extracting links: {e}")
        
        return links
    
    def extract_content(self, url: str) -> Dict[str, str]:
        """Extract text content from a URL"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove unwanted elements
            for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
                element.decompose()
            
            # Get title
            title = soup.title.string if soup.title else url
            
            # Get main content
            main_content = soup.find('main') or soup.find('article') or soup.find('div', class_='content') or soup.body
            
            if main_content:
                text = main_content.get_text(separator='\n', strip=True)
            else:
                text = soup.get_text(separator='\n', strip=True)
            
            # Clean up text
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            return {
                'url': url,
                'title': str(title).strip(),
                'content': text,
                'length': len(text)
            }
        except Exception as e:
            logger.error(f"Error extracting content from {url}: {e}")
            return None
    
    def scrape_website(self, start_url: str, max_pages: int = 50, max_depth: int = 3) -> List[Dict[str, str]]:
        """Scrape website starting from start_url"""
        try:
            self.visited_urls = set()
            self.scraped_content = []
            urls_to_visit = [(start_url, 0)]
            
            logger.info(f"Starting to scrape: {start_url}")
            
            while urls_to_visit and len(self.visited_urls) < max_pages:
                current_url, depth = urls_to_visit.pop(0)
                
                if current_url in self.visited_urls or depth > max_depth:
                    continue
                
                try:
                    logger.info(f"Scraping ({len(self.visited_urls) + 1}/{max_pages}): {current_url}")
                    
                    content = self.extract_content(current_url)
                    self.visited_urls.add(current_url)
                    
                    if content and content['length'] > 100:
                        self.scraped_content.append(content)
                        logger.info(f"Scraped: {content['title']} ({content['length']} chars)")
                        
                        # Extract links for further crawling
                        if depth < max_depth:
                            soup = BeautifulSoup(self.session.get(current_url).content, 'html.parser')
                            links = self.extract_links(soup, start_url)
                            for link in links:
                                if link not in self.visited_urls:
                                    urls_to_visit.append((link, depth + 1))
                    
                    time.sleep(1)  # Be polite
                    
                except Exception as e:
                    logger.error(f"Error scraping {current_url}: {e}")
                    continue
            
            logger.info(f"Scraping complete. Scraped {len(self.scraped_content)} pages.")
            return self.scraped_content
            
        except Exception as e:
            logger.error(f"Error in scrape_website: {e}")
            return []
    
    def scrape_single_page(self, url: str) -> Dict[str, str]:
        """Scrape a single page"""
        return self.extract_content(url)

# Global instance
simple_scraper = SimpleWebScraper()
