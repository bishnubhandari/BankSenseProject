from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
from typing import Set, List, Dict
import logging

logger = logging.getLogger(__name__)

class WebScraperService:
    def __init__(self):
        self.visited_urls: Set[str] = set()
        self.scraped_content: List[Dict[str, str]] = []
        
    def setup_driver(self):
        """Setup Chrome driver with headless options using webdriver-manager"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        
        try:
            # Use webdriver-manager to automatically download and setup ChromeDriver
            import os
            driver_path = ChromeDriverManager().install()
            
            # Fix the path - webdriver-manager sometimes returns wrong file
            if 'THIRD_PARTY_NOTICES' in driver_path or not driver_path.endswith('chromedriver'):
                # Get the directory
                driver_dir = os.path.dirname(driver_path)
                # Find the actual chromedriver executable
                for file in os.listdir(driver_dir):
                    if file == 'chromedriver' or file.startswith('chromedriver'):
                        if not file.endswith('.txt') and 'NOTICES' not in file:
                            driver_path = os.path.join(driver_dir, file)
                            break
            
            # Make sure it's executable
            os.chmod(driver_path, 0o755)
            
            logger.info(f"Using ChromeDriver at: {driver_path}")
            service = Service(driver_path)
            driver = webdriver.Chrome(service=service, options=chrome_options)
            return driver
        except Exception as e:
            logger.error(f"Error setting up Chrome driver: {e}")
            logger.info("Chrome/ChromeDriver not available")
            return None
    
    def click_all_tabs(self, driver):
        """Click all tabs/buttons to reveal hidden content"""
        try:
            # Common tab selectors including Ant Design
            tab_selectors = [
                '.ant-tabs-tab',  # Ant Design tabs (PRIORITY)
                'div[role="tab"]',
                'button[role="tab"]',
                'a[role="tab"]',
                '.tab',
                '.nav-link',
                '[data-toggle="tab"]',
                '[data-bs-toggle="tab"]',
                '.nav-tabs a',
                '.tabs button',
                '[class*="ant-tabs-tab"]'
            ]
            
            tabs_found = False
            for selector in tab_selectors:
                try:
                    tabs = driver.find_elements(By.CSS_SELECTOR, selector)
                    if tabs and len(tabs) > 0:
                        logger.info(f"Found {len(tabs)} tabs with selector: {selector}")
                        tabs_found = True
                        
                        for i, tab in enumerate(tabs, 1):
                            try:
                                tab_text = tab.text.strip()[:50]
                                logger.info(f"Clicking tab {i}/{len(tabs)}: {tab_text}")
                                
                                # Scroll to element
                                driver.execute_script("arguments[0].scrollIntoView(true);", tab)
                                time.sleep(0.5)
                                
                                # Try JavaScript click (more reliable for Ant Design)
                                driver.execute_script("arguments[0].click();", tab)
                                time.sleep(2)  # Wait for content to load
                                
                                logger.info(f"Successfully clicked tab: {tab_text}")
                            except Exception as e:
                                logger.debug(f"Could not click tab: {e}")
                                continue
                        
                        # If we found and clicked tabs, don't try other selectors
                        break
                except Exception as e:
                    logger.debug(f"No tabs found for selector {selector}: {e}")
                    continue
            
            if not tabs_found:
                logger.warning("No tabs found on this page")
                    
        except Exception as e:
            logger.error(f"Error clicking tabs: {e}")
    
    def is_valid_url(self, url: str, base_domain: str) -> bool:
        """Check if URL is valid and belongs to the same domain"""
        try:
            parsed = urlparse(url)
            base_parsed = urlparse(base_domain)
            
            # Must be same domain
            if parsed.netloc != base_parsed.netloc:
                return False
            
            # Skip common non-content URLs
            skip_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.zip', '.exe', '.mp4', '.mp3']
            if any(url.lower().endswith(ext) for ext in skip_extensions):
                return False
            
            # Skip common non-content paths
            skip_paths = ['#', 'javascript:', 'mailto:', 'tel:', '/wp-admin', '/admin', '/login']
            if any(skip in url.lower() for skip in skip_paths):
                return False
            
            return True
        except:
            return False
    
    def extract_links(self, driver, base_url: str) -> Set[str]:
        """Extract all valid links from the current page"""
        links = set()
        try:
            # Wait for page to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Find all anchor tags
            elements = driver.find_elements(By.TAG_NAME, "a")
            
            for element in elements:
                try:
                    href = element.get_attribute('href')
                    if href:
                        # Convert relative URLs to absolute
                        absolute_url = urljoin(base_url, href)
                        # Remove fragments
                        absolute_url = absolute_url.split('#')[0]
                        
                        if self.is_valid_url(absolute_url, base_url):
                            links.add(absolute_url)
                except:
                    continue
        except Exception as e:
            logger.error(f"Error extracting links: {e}")
        
        return links
    
    def extract_content(self, driver, url: str) -> Dict[str, str]:
        """Extract text content from the current page including tab content"""
        try:
            # Wait for page to load
            time.sleep(3)  # Give JavaScript time to render
            
            # Get initial content
            initial_soup = BeautifulSoup(driver.page_source, 'html.parser')
            
            # Click all tabs to reveal hidden content
            logger.info("Clicking tabs to reveal all content...")
            self.click_all_tabs(driver)
            
            # Wait for all content to be visible
            time.sleep(3)
            
            # Get final page source after all tabs clicked
            page_source = driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Remove only script and style elements (keep headers, footers, nav for complete content)
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get title
            title = soup.title.string if soup.title else url
            
            # Get ALL text content (including all tab panels)
            # Don't filter by main/article - get everything to ensure tab content is included
            text = soup.get_text(separator='\n', strip=True)
            
            # Clean up text
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            logger.info(f"Extracted {len(text)} characters from {url}")
            
            # Log if we found management/deputy content
            if 'deputy chief executive' in text.lower():
                logger.info("✅ Found Deputy Chief Executive Officer information!")
            if 'management committee' in text.lower():
                logger.info("✅ Found Management Committee information!")
            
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
        """
        Scrape website starting from start_url
        
        Args:
            start_url: The starting URL to scrape
            max_pages: Maximum number of pages to scrape
            max_depth: Maximum depth of crawling
            
        Returns:
            List of scraped content dictionaries
        """
        driver = None
        try:
            driver = self.setup_driver()
            
            if not driver:
                logger.error("Could not setup driver")
                return []
            
            # Initialize
            self.visited_urls = set()
            self.scraped_content = []
            urls_to_visit = [(start_url, 0)]  # (url, depth)
            
            logger.info(f"Starting to scrape: {start_url}")
            
            while urls_to_visit and len(self.visited_urls) < max_pages:
                current_url, depth = urls_to_visit.pop(0)
                
                # Skip if already visited or max depth reached
                if current_url in self.visited_urls or depth > max_depth:
                    continue
                
                try:
                    logger.info(f"Scraping ({len(self.visited_urls) + 1}/{max_pages}): {current_url}")
                    
                    # Visit the page
                    driver.get(current_url)
                    self.visited_urls.add(current_url)
                    
                    # Extract content (including tabs)
                    content = self.extract_content(driver, current_url)
                    if content and content['length'] > 100:  # Only save pages with substantial content
                        self.scraped_content.append(content)
                        logger.info(f"Scraped: {content['title']} ({content['length']} chars)")
                    
                    # Extract links for further crawling (only if not at max depth)
                    if depth < max_depth:
                        links = self.extract_links(driver, start_url)
                        for link in links:
                            if link not in self.visited_urls:
                                urls_to_visit.append((link, depth + 1))
                    
                    # Be polite - don't hammer the server
                    time.sleep(1)
                    
                except Exception as e:
                    logger.error(f"Error scraping {current_url}: {e}")
                    continue
            
            logger.info(f"Scraping complete. Scraped {len(self.scraped_content)} pages.")
            return self.scraped_content
            
        except Exception as e:
            logger.error(f"Error in scrape_website: {e}")
            return []
        finally:
            if driver:
                driver.quit()
    
    def scrape_single_page(self, url: str) -> Dict[str, str]:
        """Scrape a single page without following links"""
        driver = None
        try:
            driver = self.setup_driver()
            if not driver:
                return None
            driver.get(url)
            content = self.extract_content(driver, url)
            return content
        except Exception as e:
            logger.error(f"Error scraping single page {url}: {e}")
            return None
        finally:
            if driver:
                driver.quit()

# Global instance
web_scraper = WebScraperService()
