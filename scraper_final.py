"""
Instagram Audio Reel Scraper - Selenium with Playwright-like waits
Uses Selenium with better waiting strategies to load dynamic content
"""

import os
import csv
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Set, Optional
import re

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_final.log'),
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


class FinalInstagramScraper:
    def __init__(self, audio_url: str):
        self.audio_url = audio_url
        self.audio_id = self._extract_audio_id(audio_url)
        self.posts = []
        self.seen_urls: Set[str] = set()
        self.driver = None
        self.csv_file = f"audio_{self.audio_id}_reels.csv"
        self.json_file = f"audio_{self.audio_id}_data.json"
        self.session = requests.Session()
        self.load_existing_data()
    
    def _extract_audio_id(self, url: str) -> str:
        audio_id = url.rstrip('/').split('/')[-1]
        return audio_id
    
    def load_existing_data(self):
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
    
    def initialize_driver(self):
        """Initialize Chrome driver"""
        try:
            chrome_options = Options()
            # NOT headless - need to see the page render
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            self.driver = webdriver.Chrome(options=chrome_options)
            logger.info("Chrome driver initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize driver: {e}")
            return False
    
    def close_driver(self):
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Driver closed")
            except Exception as e:
                logger.error(f"Error closing driver: {e}")
    
    def scrape_reels_with_scroll(self, scroll_pause: float = 2.0, max_reels: int = None):
        """
        Scrape by visiting the audio page, scrolling, and extracting reel data
        directly from the page DOM using JavaScript
        """
        if not self.driver:
            logger.error("Driver not initialized")
            return False
        
        try:
            logger.info(f"Opening audio page...")
            self.driver.get(self.audio_url)
            
            # Wait for page to load - wait for some content to appear
            wait = WebDriverWait(self.driver, 15)
            
            # Try to find any article or media container
            try:
                wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "article, [role='presentation']")))
                logger.info("Page content loaded")
            except TimeoutException:
                logger.warning("Timeout waiting for content, continuing anyway...")
            
            time.sleep(3)
            
            scroll_count = 0
            previous_count = 0
            no_change_count = 0
            
            while True:
                # Extract all reel data from current page using JavaScript
                reels = self._extract_reels_with_js()
                
                new_reels_found = False
                for reel_url, reel_data in reels.items():
                    if max_reels and len(self.posts) >= max_reels:
                        logger.info(f"Reached max reels: {max_reels}")
                        self.save_progress()
                        return True
                    
                    if reel_url not in self.seen_urls:
                        self.posts.append(reel_data)
                        self.seen_urls.add(reel_url)
                        logger.info(f"[{len(self.posts)}] Added: {reel_url}")
                        new_reels_found = True
                
                current_count = len(self.posts)
                logger.info(f"[Scroll {scroll_count}] Total: {current_count} reels")
                
                # Check if we're finding new content
                if current_count == previous_count:
                    no_change_count += 1
                    if no_change_count >= 3:
                        logger.info("No new reels found in 3 scrolls - reached end")
                        break
                else:
                    no_change_count = 0
                
                previous_count = current_count
                
                # Scroll down
                self.driver.execute_script("window.scrollBy(0, window.innerHeight);")
                time.sleep(scroll_pause)
                scroll_count += 1
                
                # Save progress
                if scroll_count % 20 == 0:
                    self.save_progress()
            
            self.save_progress()
            logger.info(f"Scraping complete. Total: {len(self.posts)} reels")
            return True
        
        except Exception as e:
            logger.error(f"Error during scraping: {e}")
            self.save_progress()
            return False
    
    def _extract_reels_with_js(self) -> Dict[str, Dict]:
        """Extract reel information using JavaScript"""
        reels = {}
        try:
            # JavaScript to extract all visible reel links and their info (ES5 compatible)
            js_code = r"""
            var reels = {};
            var links = document.querySelectorAll('a[href*="/reel/"], a[href*="/p/"]');
            
            for (var i = 0; i < links.length; i++) {
                var link = links[i];
                var href = link.getAttribute('href');
                if (!href) continue;
                
                var url = href.split('?')[0];
                if (!url.startsWith('http')) {
                    url = 'https://www.instagram.com' + url;
                }
                url = url.replace(/\/$/, '');
                
                if (reels[url]) continue;
                
                var caption = link.getAttribute('alt') || link.getAttribute('title') || '';
                var article = link.closest('article');
                if (article) {
                    var textElements = article.querySelectorAll('span, p, div');
                    for (var j = 0; j < textElements.length; j++) {
                        if (textElements[j].textContent && textElements[j].textContent.length > 10) {
                            caption = textElements[j].textContent;
                            break;
                        }
                    }
                }
                
                reels[url] = {
                    url: url,
                    caption: caption || 'N/A',
                    profile_url: 'N/A',
                    posted_at: 'N/A'
                };
            }
            
            return reels;
            """
            
            result = self.driver.execute_script(f"return ({js_code})")
            reels = result if result else {}
            logger.debug(f"Extracted {len(reels)} reels from page")
            return reels
        
        except Exception as e:
            logger.warning(f"Error extracting reels with JS: {e}")
            return {}
    
    def fetch_full_details(self, delay: float = 0.3):
        """Fetch full details for each reel"""
        logger.info(f"Fetching full details for {len(self.posts)} reels...")
        
        for idx, post in enumerate(self.posts):
            try:
                logger.info(f"[{idx+1}/{len(self.posts)}] Fetching: {post['url']}")
                
                details = self._fetch_reel_page_details(post['url'])
                if details:
                    post.update(details)
                    logger.info(f"  ✓ Got details")
                
                time.sleep(delay)
            
            except Exception as e:
                logger.warning(f"Error: {e}")
                time.sleep(0.5)
            
            if (idx + 1) % 15 == 0:
                self.save_progress()
        
        self.save_progress()
    
    def _fetch_reel_page_details(self, reel_url: str) -> Optional[Dict]:
        """Fetch details from a single reel page"""
        try:
            response = self.session.get(reel_url, timeout=10)
            response.raise_for_status()
            html = response.text
            
            details = {}
            
            # Extract caption
            caption_match = re.search(r'"caption":"([^"\\]*(?:\\.[^"\\]*)*)"', html)
            if caption_match:
                caption = caption_match.group(1).replace('\\n', ' ').replace('\\', '')
                details['caption'] = caption[:300]
            
            # Extract username/profile
            username_match = re.search(r'"username":"([^"]+)"', html)
            if username_match:
                details['profile_url'] = f"https://www.instagram.com/{username_match.group(1)}/"
            
            # Extract timestamp
            timestamp_match = re.search(r'"taken_at_timestamp":(\d+)', html)
            if timestamp_match:
                try:
                    ts = int(timestamp_match.group(1))
                    details['posted_at'] = datetime.fromtimestamp(ts).isoformat()
                except:
                    pass
            
            # Alternative date format
            if 'posted_at' not in details:
                iso_match = re.search(r'"taken_at":"([^"]+)"', html)
                if iso_match:
                    details['posted_at'] = iso_match.group(1)
            
            return details if details else None
        
        except Exception as e:
            logger.debug(f"Error fetching details: {e}")
            return None
    
    def export_to_csv(self):
        """Export to CSV"""
        try:
            if not self.posts:
                logger.warning("No posts to export")
                return False
            
            unique_posts = {}
            for post in self.posts:
                if post.get('url'):
                    unique_posts[post['url']] = post
            
            with open(self.csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=['url', 'caption', 'profile_url', 'posted_at'])
                writer.writeheader()
                for post in unique_posts.values():
                    writer.writerow(post)
            
            logger.info(f"Exported {len(unique_posts)} posts to {self.csv_file}")
            return True
        except Exception as e:
            logger.error(f"Export failed: {e}")
            return False


def main():
    AUDIO_URL = "https://www.instagram.com/reels/audio/954419582949643"
    
    logger.info("="*70)
    logger.info("Instagram Audio Reel Scraper - Final Version")
    logger.info("="*70)
    
    scraper = FinalInstagramScraper(AUDIO_URL)
    
    if not scraper.initialize_driver():
        logger.error("Failed to initialize driver")
        return
    
    try:
        # Scrape by scrolling
        logger.info("\n--- PHASE 1: Scraping Reel Links ---")
        scraper.scrape_reels_with_scroll(scroll_pause=1.0, max_reels=None)
        
        # Fetch full details
        logger.info("\n--- PHASE 2: Fetching Full Details ---")
        scraper.fetch_full_details(delay=0.2)
        
        # Export
        logger.info("\n--- PHASE 3: Exporting ---")
        scraper.export_to_csv()
    
    finally:
        scraper.close_driver()
    
    logger.info("\n" + "="*70)
    logger.info("Done!")
    logger.info("="*70)


if __name__ == "__main__":
    main()
