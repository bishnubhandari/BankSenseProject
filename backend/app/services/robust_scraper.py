"""
Production-Ready Web Scraper with Resumability and Logging
"""
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
import os
import json
from typing import Set, List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class RobustWebScraper:
    """Production-ready web scraper with retry logic and checkpointing"""
    
    def __init__(self, max_retries: int = 3, retry_delay: int = 5):
        self.visited_urls: Set[str] = set()
        self.scraped_content: List[Dict[str, str]] = []
        self.failed_urls: List[str] = []
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
    def setup_driver(self, headless: bool = True) -> Optional[webdriver.Chrome]:
        """Setup Chrome driver with retry logic"""
        for attempt in range(self.max_retries):
            try:
                chrome_options = Options()
                if headless:
                    chrome_options.add_argument('--headless')
                chrome_options.add_argument('--no-sandbox')
                chrome_options.add_argument('--disable-dev-shm-usage')
                chrome_options.add_argument('--disable-gpu')
                chrome_options.add_argument('--window-size=1920,1080')
                chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
                chrome_options.add_argument('--disable-blink-features=AutomationControlled')
                
                driver_path = ChromeDriverManager().install()
                
                # Fix path if needed
                if 'THIRD_PARTY_NOTICES' in driver_path or not driver_path.endswith('chromedriver'):
                    driver_dir = os.path.dirname(driver_path)
                    for file in os.listdir(driver_dir):
                        if file == 'chromedriver' or file.startswith('chromedriver'):
                            if not file.endswith('.txt') and 'NOTICES' not in file:
                                driver_path = os.path.join(driver_dir, file)
                                break
                
                os.chmod(driver_path, 0o755)
                
                logger.info(f"Using ChromeDriver at: {driver_path}")
                service = Service(driver_path)
                driver = webdriver.Chrome(service=service, options=chrome_options)
                return driver
                
            except Exception as e:
                logger.error(f"Attempt {attempt + 1}/{self.max_retries} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                else:
                    logger.error("All attempts to setup driver failed")
                    return None
    
    def click_and_capture_tabs(self, driver: webdriver.Chrome) -> str:
        """
        Click common tabs and return accumulated text content from all states.
        This handles mutually exclusive tabs where clicking one hides another.
        """
        accumulated_text = set()
        tabs_clicked = 0
        
        try:
            # 1. Capture initial state
            initial_text = driver.find_element(By.TAG_NAME, "body").text
            accumulated_text.add(initial_text)
            
            # 2. Define selectors (CSS + Text)
            tab_selectors = [
                 # Common Frameworks
                '.ant-tabs-tab',
                '.nav-link',
                '.nav-tabs li a',
                'div[role="tab"]',
                'button[role="tab"]',
                'li[role="presentation"]',
                # Generic lists often used as tabs
                'ul.tabs li',
                'ul.nav li',
                # Specific Text-Based Search for Banking (Often used in Management pages)
                "//*[contains(text(), 'Management Committee')]",
                "//*[contains(text(), 'Head of Departments')]",
                "//*[contains(text(), 'Board of Directors')]",
                "//*[contains(text(), 'Executive Team')]"
            ]
            
            # Helper to clean text
            def clean_text(raw_text):
                return '\n'.join([line.strip() for line in raw_text.splitlines() if line.strip()])

            # 3. Iterate and Click
            for selector in tab_selectors:
                try:
                    if selector.startswith("//"):
                        # XPath Text Search
                        elements = driver.find_elements(By.XPATH, selector)
                    else:
                        # CSS Search
                        elements = driver.find_elements(By.CSS_SELECTOR, selector)
                        
                    if not elements:
                        continue
                        
                    logger.info(f"Found {len(elements)} potential tabs with {selector}")
                    
                    for i, element in enumerate(elements):
                        try:
                            # Skip if invisible (unless it's a text match which might be inside a visible container)
                            if not selector.startswith("//") and not element.is_displayed():
                                continue

                            txt = element.text.strip()
                            # For text matches, we know the text exists
                            if not txt and not selector.startswith("//"): 
                                continue
                            
                            logger.debug(f"Clicking candidate {i}: {txt}")
                            driver.execute_script("arguments[0].scrollIntoView(true);", element)
                            time.sleep(0.5)
                            driver.execute_script("arguments[0].click();", element)
                            time.sleep(1.5) # Wait for render
                            
                            # Capture new state
                            new_text = driver.find_element(By.TAG_NAME, "body").text
                            accumulated_text.add(clean_text(new_text))
                            tabs_clicked += 1
                            
                        except Exception as e:
                            pass 

                except Exception as e:
                    logger.debug(f"Error checking selector {selector}: {e}")
            
            # 4. JS Force Click for stubborn elements (JBBL specific fix)
            force_terms = ["Management Committee", "Executive Management"]
            for term in force_terms:
                try:
                    logger.debug(f"Attempting JS force click for: {term}")
                    driver.execute_script(f"""
                        var validTags = ['div', 'span', 'li', 'button', 'a'];
                        var xpath = "//*[contains(text(), '{term}')]";
                        var iterator = document.evaluate(xpath, document, null, XPathResult.ANY_TYPE, null);
                        var node = iterator.iterateNext();
                        while (node) {{
                            if (validTags.includes(node.tagName.toLowerCase())) {{
                                node.click();
                                break;
                            }}
                            node = iterator.iterateNext();
                        }}
                    """)
                    time.sleep(1.5)
                    new_text = driver.find_element(By.TAG_NAME, "body").text
                    accumulated_text.add(clean_text(new_text))
                    tabs_clicked += 1
                except Exception as e:
                    logger.debug(f"JS Force click failed for {term}: {e}")

                    
        except Exception as e:
            logger.error(f"Error in click_and_capture_tabs: {e}")
            
        # Combine all unique text blocks
        # This is a naive combination; a better way is to merge, but appending works for RAG
        final_content = "\n\n--- TAB CONTENT SPLIT ---\n\n".join(accumulated_text)
        return final_content, tabs_clicked

    def extract_content(self, driver: webdriver.Chrome, url: str) -> Optional[Dict[str, str]]:
        """Extract text content from the current page including tab content"""
        try:
            time.sleep(2)  # Wait for JavaScript initial load
            
            # Get title
            title = driver.title 
            if not title:
                title = url
            
            # Interact with tabs and get comprehensive content
            all_content, tabs_clicked = self.click_and_capture_tabs(driver)
            
            # If no tabs were clicked, just get the current body
            if tabs_clicked == 0:
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                for script in soup(["script", "style"]):
                    script.decompose()
                all_content = soup.get_text(separator='\n', strip=True)

            logger.info(f"Extracted content from {url} ({tabs_clicked} tab interactions)")
            
            return {
                'url': url,
                'title': str(title).strip(),
                'content': all_content,
                'length': len(all_content),
                'tabs_clicked': tabs_clicked
            }
        except Exception as e:
            logger.error(f"Error extracting content from {url}: {e}")
            return None

    def is_valid_url(self, url: str, base_domain: str) -> bool:
        """Check if URL is valid and belongs to the same domain"""
        try:
            parsed = urlparse(url)
            base_parsed = urlparse(base_domain)
            
            # Must be same domain (ignoring www)
            netloc1 = parsed.netloc.replace('www.', '')
            netloc2 = base_parsed.netloc.replace('www.', '')
            
            if netloc1 != netloc2:
                return False
            
            # Skip non-content URLs
            skip_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.zip', '.exe', '.mp4', '.mp3', '.doc', '.docx', '.xls', '.xlsx']
            if any(url.lower().endswith(ext) for ext in skip_extensions):
                return False
            
            # Skip non-content paths
            skip_paths = ['#', 'javascript:', 'mailto:', 'tel:', '/wp-admin', '/admin', '/login', '/logout']
            if any(skip in url.lower() for skip in skip_paths):
                return False
            
            return True
        except:
            return False
    
    def extract_links(self, driver: webdriver.Chrome, base_url: str) -> Set[str]:
        """Extract all valid links from the current page"""
        links = set()
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            elements = driver.find_elements(By.TAG_NAME, "a")
            
            for element in elements:
                try:
                    href = element.get_attribute('href')
                    if href:
                        absolute_url = urljoin(base_url, href)
                        absolute_url = absolute_url.split('#')[0]  # Remove fragments
                        
                        if self.is_valid_url(absolute_url, base_url):
                            links.add(absolute_url)
                except:
                    continue
        except Exception as e:
            logger.error(f"Error extracting links: {e}")
        
        return links
    
    def scrape_with_retry(self, driver: webdriver.Chrome, url: str) -> Optional[Dict[str, str]]:
        """Scrape a single URL with retry logic"""
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Loading: {url} (attempt {attempt + 1}/{self.max_retries})")
                driver.get(url)
                content = self.extract_content(driver, url)
                if content and content['length'] > 100:
                    return content
                else:
                    logger.warning(f"Insufficient content from {url}")
                    if attempt < self.max_retries - 1:
                        time.sleep(self.retry_delay)
            except Exception as e:
                logger.error(f"Error scraping {url} (attempt {attempt + 1}): {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                else:
                    self.failed_urls.append(url)
        return None
    
    def save_checkpoint(self, checkpoint_file: str):
        """Save scraping progress for resumability"""
        try:
            checkpoint_data = {
                'visited_urls': list(self.visited_urls),
                'failed_urls': self.failed_urls,
                'scraped_count': len(self.scraped_content)
            }
            with open(checkpoint_file, 'w') as f:
                json.dump(checkpoint_data, f)
            logger.info(f"Checkpoint saved: {len(self.visited_urls)} URLs visited")
        except Exception as e:
            logger.error(f"Error saving checkpoint: {e}")
    
    def load_checkpoint(self, checkpoint_file: str) -> bool:
        """Load scraping progress to resume"""
        try:
            if os.path.exists(checkpoint_file):
                with open(checkpoint_file, 'r') as f:
                    checkpoint_data = json.load(f)
                self.visited_urls = set(checkpoint_data.get('visited_urls', []))
                self.failed_urls = checkpoint_data.get('failed_urls', [])
                logger.info(f"Checkpoint loaded: {len(self.visited_urls)} URLs already visited")
                return True
        except Exception as e:
            logger.error(f"Error loading checkpoint: {e}")
        return False
    
    def scrape_website(
        self, 
        start_url: str, 
        max_pages: int = None,  # None = unlimited
        max_depth: int = 10,
        checkpoint_file: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> List[Dict[str, str]]:
        """
        Scrape entire website with resumability
        
        Args:
            start_url: Starting URL
            max_pages: Maximum pages (None for unlimited)
            max_depth: Maximum crawl depth
            checkpoint_file: File to save/load progress
            progress_callback: Function to call with progress updates
        """
        driver = None
        try:
            # Load checkpoint if exists
            if checkpoint_file:
                self.load_checkpoint(checkpoint_file)
            
            driver = self.setup_driver()
            if not driver:
                logger.error("Could not setup driver")
                return []
            
            self.scraped_content = []
            urls_to_visit = [(start_url, 0)]  # (url, depth)
            
            logger.info(f"Starting scrape: {start_url} (max_pages: {max_pages or 'unlimited'}, max_depth: {max_depth})")
            
            while urls_to_visit:
                # Check if we've reached max pages
                if max_pages and len(self.visited_urls) >= max_pages:
                    logger.info(f"Reached max pages limit: {max_pages}")
                    break
                
                current_url, depth = urls_to_visit.pop(0)
                
                # Skip if already visited or max depth reached
                if current_url in self.visited_urls or depth > max_depth:
                    continue
                
                try:
                    logger.info(f"Scraping ({len(self.visited_urls) + 1}/{max_pages or '∞'}): {current_url} [depth: {depth}]")
                    
                    # Scrape with retry
                    content = self.scrape_with_retry(driver, current_url)
                    self.visited_urls.add(current_url)
                    
                    if content:
                        self.scraped_content.append(content)
                        logger.info(f"✅ Scraped: {content['title']} ({content['length']} chars, {content['tabs_clicked']} tabs)")
                        
                        # Progress callback
                        if progress_callback:
                            progress_callback(len(self.visited_urls), len(self.scraped_content))
                    
                    # Extract links for further crawling
                    if depth < max_depth:
                        links = self.extract_links(driver, start_url)
                        for link in links:
                            if link not in self.visited_urls:
                                urls_to_visit.append((link, depth + 1))
                    
                    # Save checkpoint every 10 pages
                    if checkpoint_file and len(self.visited_urls) % 10 == 0:
                        self.save_checkpoint(checkpoint_file)
                    
                    # Be polite
                    time.sleep(1)
                    
                except Exception as e:
                    logger.error(f"Error processing {current_url}: {e}")
                    self.failed_urls.append(current_url)
                    continue
            
            # Final checkpoint
            if checkpoint_file:
                self.save_checkpoint(checkpoint_file)
            
            logger.info(f"✅ Scraping complete!")
            logger.info(f"   Pages scraped: {len(self.scraped_content)}")
            logger.info(f"   Pages visited: {len(self.visited_urls)}")
            logger.info(f"   Pages failed: {len(self.failed_urls)}")
            
            return self.scraped_content
            
        except Exception as e:
            logger.error(f"Fatal error in scrape_website: {e}")
            return self.scraped_content
        finally:
            if driver:
                driver.quit()
    
    def scrape_single_page(self, url: str) -> Optional[Dict[str, str]]:
        """Scrape a single page without following links"""
        driver = None
        try:
            driver = self.setup_driver()
            if not driver:
                return None
            content = self.scrape_with_retry(driver, url)
            return content
        except Exception as e:
            logger.error(f"Error scraping single page {url}: {e}")
            return None
        finally:
            if driver:
                driver.quit()

