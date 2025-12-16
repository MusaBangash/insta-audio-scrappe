"""
Instagram Audio Track Reel Scraper - Selenium Version
More reliable approach using Selenium + Chrome for scraping audio reels
"""

import os
import csv
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Set
from pathlib import Path
from urllib.parse import urljoin

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_selenium.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
except ImportError:
    logger.error("Selenium not installed. Install with: pip install selenium")
    exit(1)


class InstagramAudioScraperSelenium:
    def __init__(self, audio_url: str):
        self.audio_url = audio_url
        self.audio_id = self._extract_audio_id(audio_url)
        self.posts = []
        self.seen_urls: Set[str] = set()
        self.driver = None
        self.csv_file = f"audio_{self.audio_id}_reels.csv"
        self.json_file = f"audio_{self.audio_id}_data.json"
        self.load_existing_data()
    
    def _extract_audio_id(self, url: str) -> str:
        """Extract audio ID from Instagram audio URL"""
        try:
            audio_id = url.rstrip('/').split('/')[-1]
            return audio_id
        except Exception as e:
            logger.error(f"Failed to extract audio ID: {e}")
            raise ValueError("Invalid audio URL format")
    
    def load_existing_data(self):
        """Load previously scraped data"""
        if os.path.exists(self.json_file):
            try:
                with open(self.json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.posts = data.get('posts', [])
                    self.seen_urls = set(data.get('seen_urls', []))
                    logger.info(f"Loaded {len(self.posts)} existing posts")
            except Exception as e:
                logger.warning(f"Could not load existing data: {e}")
    
    def save_progress(self):
        """Save progress to JSON"""
        try:
            with open(self.json_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'posts': self.posts,
                    'seen_urls': list(self.seen_urls),
                    'audio_id': self.audio_id,
                    'last_updated': datetime.now().isoformat()
                }, f, indent=2, ensure_ascii=False)
            logger.info(f"Progress saved: {len(self.posts)} posts")
        except Exception as e:
            logger.error(f"Failed to save progress: {e}")
    
    def initialize_driver(self, headless: bool = True):
        """Initialize Selenium WebDriver"""
        try:
            chrome_options = Options()
            if headless:
                chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Try to use Chrome
            self.driver = webdriver.Chrome(options=chrome_options)
            logger.info("Chrome driver initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Chrome driver: {e}")
            logger.info("Make sure you have ChromeDriver installed")
            return False
    
    def close_driver(self):
        """Close Selenium driver"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Driver closed")
            except Exception as e:
                logger.error(f"Error closing driver: {e}")
    
    def scrape_audio_reels(self, max_posts: int = None, scroll_pause: float = 2.0):
        """Scrape reels using Selenium by navigating the audio page"""
        if not self.driver:
            logger.error("Driver not initialized")
            return False
        
        try:
            logger.info(f"Opening audio URL: {self.audio_url}")
            self.driver.get(self.audio_url)
            
            # Wait for page to load
            time.sleep(3)
            
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            
            while True:
                # Get all reel links on current page view
                reel_links = self._extract_reel_links()
                
                for link in reel_links:
                    if max_posts and len(self.posts) >= max_posts:
                        logger.info(f"Reached max posts: {max_posts}")
                        return True
                    
                    if link not in self.seen_urls:
                        try:
                            reel_data = self._fetch_reel_data(link)
                            if reel_data:
                                self.posts.append(reel_data)
                                self.seen_urls.add(link)
                                logger.info(f"[{len(self.posts)}] Added: {link}")
                                time.sleep(scroll_pause)
                        except Exception as e:
                            logger.warning(f"Error fetching reel data from {link}: {e}")
                
                # Scroll down to load more reels
                self.driver.execute_script("window.scrollBy(0, window.innerHeight);")
                time.sleep(scroll_pause)
                
                # Check if we've reached the bottom
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    logger.info("Reached end of page")
                    break
                last_height = new_height
                
                # Save progress periodically
                if len(self.posts) % 20 == 0:
                    self.save_progress()
            
            self.save_progress()
            logger.info(f"Scrape complete. Total posts: {len(self.posts)}")
            return True
            
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            self.save_progress()
            return False
    
    def _extract_reel_links(self) -> List[str]:
        """Extract reel links from current page"""
        links = []
        try:
            # Instagram reel links typically have format: /p/CODE/ or /reel/CODE/
            elements = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/p/'],a[href*='/reel/']")
            for elem in elements:
                try:
                    href = elem.get_attribute('href')
                    if href and ('/p/' in href or '/reel/' in href):
                        # Normalize URL
                        url = href.split('?')[0].rstrip('/')
                        if url not in links and url not in self.seen_urls:
                            links.append(url)
                except:
                    continue
        except Exception as e:
            logger.warning(f"Error extracting links: {e}")
        
        return links
    
    def _fetch_reel_data(self, reel_url: str) -> Dict:
        """Fetch detailed data for a specific reel"""
        current_window = self.driver.current_window_handle
        
        try:
            # Open in new tab
            self.driver.execute_script(f"window.open('{reel_url}', '_blank');")
            self.driver.switch_to.window(self.driver.window_handles[-1])
            
            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            time.sleep(2)
            
            # Extract data
            reel_data = self._parse_reel_page()
            
            # Close tab
            self.driver.close()
            self.driver.switch_to.window(current_window)
            
            return reel_data
            
        except Exception as e:
            logger.warning(f"Error fetching reel data: {e}")
            try:
                self.driver.close()
                self.driver.switch_to.window(current_window)
            except:
                pass
            return None
    
    def _parse_reel_page(self) -> Dict:
        """Parse Instagram reel page for data"""
        try:
            # Try to extract from page
            url = self.driver.current_url
            
            # Look for caption in meta or page content
            caption = ""
            try:
                # Instagram stores data in script tags or meta descriptions
                caption_elem = self.driver.find_element(By.CSS_SELECTOR, "meta[property='og:description']")
                caption = caption_elem.get_attribute('content')
            except:
                pass
            
            # Get profile info from page
            profile_url = ""
            try:
                profile_link = self.driver.find_element(By.CSS_SELECTOR, "a[title]")
                profile_url = profile_link.get_attribute('href')
            except:
                pass
            
            # Get posted date (challenging without logged-in access)
            posted_at = ""
            try:
                time_elem = self.driver.find_element(By.CSS_SELECTOR, "time")
                posted_at = time_elem.get_attribute('datetime')
            except:
                pass
            
            return {
                'url': url,
                'caption': caption,
                'profile_url': profile_url,
                'posted_at': posted_at
            }
        except Exception as e:
            logger.warning(f"Error parsing reel page: {e}")
            return None
    
    def export_to_csv(self):
        """Export to CSV with deduplication"""
        try:
            if not self.posts:
                logger.warning("No posts to export")
                return False
            
            # Deduplicate by URL
            unique_posts = {}
            for post in self.posts:
                if post.get('url'):
                    unique_posts[post['url']] = post
            
            with open(self.csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=['url', 'caption', 'profile_url', 'posted_at']
                )
                writer.writeheader()
                for post in unique_posts.values():
                    writer.writerow(post)
            
            logger.info(f"Exported {len(unique_posts)} unique posts to {self.csv_file}")
            return True
        except Exception as e:
            logger.error(f"Failed to export CSV: {e}")
            return False


def main():
    AUDIO_URL = "https://www.instagram.com/reels/audio/954419582949643"
    
    logger.info("="*60)
    logger.info("Instagram Audio Track Reel Scraper (Selenium)")
    logger.info("="*60)
    
    scraper = InstagramAudioScraperSelenium(AUDIO_URL)
    
    # Initialize driver
    if scraper.initialize_driver(headless=True):
        # Scrape
        scraper.scrape_audio_reels(max_posts=None, scroll_pause=2.0)
        
        # Export
        scraper.export_to_csv()
        
        # Cleanup
        scraper.close_driver()
    else:
        logger.error("Could not initialize Selenium driver")
    
    logger.info("Done!")


if __name__ == "__main__":
    main()
