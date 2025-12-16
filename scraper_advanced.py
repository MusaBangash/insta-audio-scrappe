"""
Instagram Audio Track Reel Scraper - Advanced Selenium
Properly extracts all reel links from audio page and fetches detailed data for each
"""

import os
import csv
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Set, Optional
from pathlib import Path
import re

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_advanced.log'),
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
    from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
    import requests
except ImportError as e:
    logger.error(f"Missing dependency: {e}. Install with: pip install selenium requests")
    exit(1)


class AdvancedInstagramScraper:
    def __init__(self, audio_url: str):
        self.audio_url = audio_url
        self.audio_id = self._extract_audio_id(audio_url)
        self.posts = []
        self.seen_urls: Set[str] = set()
        self.reel_links: List[str] = []
        self.driver = None
        self.csv_file = f"audio_{self.audio_id}_reels.csv"
        self.json_file = f"audio_{self.audio_id}_data.json"
        self.session = requests.Session()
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
                    self.reel_links = data.get('reel_links', [])
                    logger.info(f"Loaded {len(self.posts)} existing posts and {len(self.reel_links)} reel links")
            except Exception as e:
                logger.warning(f"Could not load existing data: {e}")
    
    def save_progress(self):
        """Save progress to JSON"""
        try:
            with open(self.json_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'posts': self.posts,
                    'seen_urls': list(self.seen_urls),
                    'reel_links': self.reel_links,
                    'audio_id': self.audio_id,
                    'last_updated': datetime.now().isoformat()
                }, f, indent=2, ensure_ascii=False)
            logger.info(f"Progress saved: {len(self.posts)} posts, {len(self.reel_links)} reel links")
        except Exception as e:
            logger.error(f"Failed to save progress: {e}")
    
    def initialize_driver(self, headless: bool = False):
        """Initialize Chrome driver with proper settings"""
        try:
            chrome_options = Options()
            if headless:
                chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--start-maximized")
            chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-plugins")
            
            self.driver = webdriver.Chrome(options=chrome_options)
            logger.info("Chrome driver initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Chrome driver: {e}")
            logger.error("Make sure ChromeDriver is installed and matches your Chrome version")
            return False
    
    def close_driver(self):
        """Close driver safely"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Driver closed")
            except Exception as e:
                logger.error(f"Error closing driver: {e}")
    
    def collect_reel_links(self, scroll_pause: float = 1.0, max_scrolls: int = 1000):
        """
        Scroll through audio page and collect all reel links
        """
        if not self.driver:
            logger.error("Driver not initialized")
            return False
        
        try:
            logger.info(f"Opening audio page: {self.audio_url}")
            self.driver.get(self.audio_url)
            
            # Wait for page to load
            time.sleep(3)
            logger.info("Page loaded, starting to collect reel links...")
            
            scroll_count = 0
            previous_link_count = 0
            no_new_links_count = 0
            
            while scroll_count < max_scrolls:
                try:
                    # Get all reel links on current view
                    current_links = self._extract_reel_links_from_page()
                    
                    # Add new links
                    new_links_count = 0
                    for link in current_links:
                        if link not in self.reel_links:
                            self.reel_links.append(link)
                            new_links_count += 1
                    
                    logger.info(f"[Scroll {scroll_count}] Total links: {len(self.reel_links)}, New: {new_links_count}")
                    
                    # Check if we're not finding new links (reached end)
                    if new_links_count == 0:
                        no_new_links_count += 1
                        if no_new_links_count >= 3:  # If no new links in 3 scrolls, we're done
                            logger.info("No new links found in last 3 scrolls - reached end of page")
                            break
                    else:
                        no_new_links_count = 0
                    
                    # Scroll down
                    self.driver.execute_script("window.scrollBy(0, window.innerHeight);")
                    time.sleep(scroll_pause)
                    scroll_count += 1
                    
                    # Save progress every 50 scrolls
                    if scroll_count % 50 == 0:
                        self.save_progress()
                    
                except Exception as e:
                    logger.warning(f"Error during scroll {scroll_count}: {e}")
                    time.sleep(1)
                    continue
            
            logger.info(f"Finished scrolling. Collected {len(self.reel_links)} reel links")
            self.save_progress()
            return True
            
        except Exception as e:
            logger.error(f"Error collecting reel links: {e}")
            self.save_progress()
            return False
    
    def _extract_reel_links_from_page(self) -> List[str]:
        """Extract all reel links visible on current page"""
        links = []
        try:
            # Instagram uses various selectors for reel containers
            # Look for all anchor tags that contain reel/p URLs
            elements = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/reel/'], a[href*='/p/']")
            
            for elem in elements:
                try:
                    href = elem.get_attribute('href')
                    if href:
                        # Clean up URL - remove params and trailing slashes
                        url = href.split('?')[0].rstrip('/')
                        
                        # Make sure it's a valid reel/post URL
                        if '/reel/' in url or '/p/' in url:
                            if url not in links:
                                links.append(url)
                except StaleElementReferenceException:
                    continue
                except Exception as e:
                    logger.debug(f"Error extracting link: {e}")
                    continue
        except Exception as e:
            logger.warning(f"Error finding reel links: {e}")
        
        return links
    
    def fetch_reel_details(self, reel_url: str) -> Optional[Dict]:
        """Fetch detailed data for a single reel"""
        try:
            # Use requests to fetch the reel page
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = self.session.get(reel_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            html = response.text
            
            # Extract caption from og:description or page content
            caption = ""
            caption_match = re.search(r'"caption":"([^"]*)"', html)
            if caption_match:
                caption = caption_match.group(1)
            else:
                og_desc = re.search(r'<meta property="og:description" content="([^"]*)"', html)
                if og_desc:
                    caption = og_desc.group(1)
            
            # Extract profile URL
            profile_url = ""
            profile_match = re.search(r'"owner":{"username":"([^"]+)"', html)
            if profile_match:
                username = profile_match.group(1)
                profile_url = f"https://www.instagram.com/{username}/"
            
            # Extract timestamp
            posted_at = ""
            timestamp_match = re.search(r'"taken_at_timestamp":(\d+)', html)
            if timestamp_match:
                try:
                    timestamp = int(timestamp_match.group(1))
                    posted_at = datetime.fromtimestamp(timestamp).isoformat()
                except:
                    pass
            
            # Alternative: look for date in ISO format
            if not posted_at:
                iso_match = re.search(r'"taken_at":"([^"]+)"', html)
                if iso_match:
                    posted_at = iso_match.group(1)
            
            return {
                'url': reel_url,
                'caption': caption,
                'profile_url': profile_url,
                'posted_at': posted_at
            }
        
        except Exception as e:
            logger.warning(f"Error fetching details for {reel_url}: {e}")
            return None
    
    def process_reel_links(self, start_from: int = 0, delay: float = 0.5):
        """Process collected reel links and fetch their details"""
        if not self.reel_links:
            logger.error("No reel links to process. Run collect_reel_links first.")
            return False
        
        total = len(self.reel_links)
        logger.info(f"Processing {total} reel links starting from index {start_from}...")
        
        for idx, reel_url in enumerate(self.reel_links[start_from:], start=start_from):
            try:
                if reel_url in self.seen_urls:
                    logger.debug(f"[{idx+1}/{total}] Already processed: {reel_url}")
                    continue
                
                logger.info(f"[{idx+1}/{total}] Fetching: {reel_url}")
                
                reel_data = self.fetch_reel_details(reel_url)
                
                if reel_data:
                    self.posts.append(reel_data)
                    self.seen_urls.add(reel_url)
                    logger.info(f"  ✓ Saved")
                else:
                    logger.warning(f"  ✗ Failed to get details")
                
                # Save progress every 10 reels
                if (idx + 1) % 10 == 0:
                    self.save_progress()
                
                time.sleep(delay)
            
            except Exception as e:
                logger.error(f"Error processing reel {idx+1}/{total}: {e}")
                time.sleep(1)
        
        self.save_progress()
        logger.info(f"Processing complete. Total posts with details: {len(self.posts)}")
        return True
    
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
            
            logger.info(f"✓ Exported {len(unique_posts)} unique posts to {self.csv_file}")
            return True
        except Exception as e:
            logger.error(f"Failed to export CSV: {e}")
            return False


def main():
    AUDIO_URL = "https://www.instagram.com/reels/audio/954419582949643"
    
    logger.info("="*70)
    logger.info("Instagram Audio Track Reel Scraper - Advanced")
    logger.info("="*70)
    
    scraper = AdvancedInstagramScraper(AUDIO_URL)
    
    # Initialize driver
    if not scraper.initialize_driver(headless=False):  # Set to True for headless mode
        logger.error("Could not initialize driver. Exiting.")
        return
    
    try:
        # Step 1: Collect all reel links by scrolling
        logger.info("\n--- STEP 1: Collecting Reel Links ---")
        if scraper.collect_reel_links(scroll_pause=0.5, max_scrolls=1000):
            logger.info(f"✓ Collected {len(scraper.reel_links)} reel links")
        else:
            logger.error("Failed to collect reel links")
            return
        
        # Step 2: Process each reel and fetch details
        logger.info("\n--- STEP 2: Fetching Reel Details ---")
        start_idx = len(scraper.seen_urls)  # Resume from where we left off
        if scraper.process_reel_links(start_from=start_idx, delay=0.3):
            logger.info(f"✓ Processed {len(scraper.posts)} reels")
        else:
            logger.error("Failed to process reel links")
            return
        
        # Step 3: Export to CSV
        logger.info("\n--- STEP 3: Exporting to CSV ---")
        if scraper.export_to_csv():
            logger.info(f"✓ CSV file: {scraper.csv_file}")
        else:
            logger.error("Failed to export CSV")
    
    finally:
        scraper.close_driver()
    
    logger.info("\n" + "="*70)
    logger.info("✓ Scraping complete!")
    logger.info("="*70)


if __name__ == "__main__":
    main()
