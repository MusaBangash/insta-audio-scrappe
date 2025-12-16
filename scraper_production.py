"""
Instagram Audio Reel Scraper - Production Edition
Uses your logged-in Chrome instance, proxy rotation, rate limiting, and SQLite storage
"""

import os
import re
import time
import logging
import json
from datetime import datetime
from typing import List, Dict, Set, Optional, Tuple
from pathlib import Path
import subprocess
import signal

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from db_layer import InstagramDB
from proxy_rate_limit import SmartRequester, RateLimiter

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_production.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class InstagramReelScraper:
    """Production-grade Instagram reel scraper"""
    
    def __init__(self, audio_url: str, use_existing_chrome: bool = True, 
                 chrome_profile_path: str = None, proxy_list: List[str] = None):
        """
        Initialize scraper
        
        Args:
            audio_url: Instagram audio URL
            use_existing_chrome: Connect to existing Chrome instance
            chrome_profile_path: Path to Chrome user data directory
            proxy_list: List of proxies for data fetching
        """
        self.audio_url = audio_url
        self.audio_id = self._extract_audio_id(audio_url)
        self.use_existing_chrome = use_existing_chrome
        self.chrome_profile_path = chrome_profile_path
        
        # Database
        self.db = InstagramDB(f"audio_{self.audio_id}.db")
        
        # Request handler with rate limiting
        self.requester = SmartRequester(proxies=proxy_list, requests_per_minute=20)
        
        # Selenium driver
        self.driver = None
        
        # Collection state
        self.found_urls: Set[str] = set()
        self.processed_urls: Set[str] = set(self.db.get_reel_urls())
        
        logger.info(f"Scraper initialized for audio {self.audio_id}")
        logger.info(f"Resume: {len(self.processed_urls)} reels already in DB")
    
    def _extract_audio_id(self, url: str) -> str:
        """Extract audio ID from URL"""
        return url.rstrip('/').split('/')[-1]
    
    def _extract_shortcode(self, url: str) -> Optional[str]:
        """Extract shortcode from Instagram URL"""
        match = re.search(r'(?:/p/|/reel/)([A-Za-z0-9_-]+)/?', url)
        return match.group(1) if match else None
    
    def initialize_driver(self) -> bool:
        """Initialize Selenium driver - launch Chrome fresh"""
        try:
            logger.info("Launching Chrome driver...")
            
            chrome_options = Options()
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--start-maximized")
            
            self.driver = webdriver.Chrome(options=chrome_options)
            logger.info("Chrome driver launched successfully!")
            return True
        
        except Exception as e:
            logger.error(f"Failed to initialize driver: {e}")
            return False
    
    def close_driver(self):
        """Close Selenium driver"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Driver closed")
            except Exception as e:
                logger.error(f"Error closing driver: {e}")
    
    def scrape_audio_page_links(self, max_scrolls: int = 500) -> int:
        """
        Scroll through audio page and collect all reel URLs
        
        Returns: Number of new URLs found
        """
        if not self.driver:
            logger.error("Driver not initialized")
            return 0
        
        try:
            logger.info(f"Opening audio page: {self.audio_url}")
            self.driver.get(self.audio_url)
            
            # Wait for page to load - let it render
            time.sleep(8)
            
            scroll_count = 0
            no_new_count = 0
            new_urls_in_session = 0
            
            while scroll_count < max_scrolls:
                try:
                    # Extract visible reel URLs using DOM inspection
                    urls = self._extract_urls_from_page()
                    
                    # Add new URLs
                    for url in urls:
                        if url not in self.found_urls and url not in self.processed_urls:
                            self.found_urls.add(url)
                            new_urls_in_session += 1
                    
                    logger.info(f"[Scroll {scroll_count}] Found: {len(self.found_urls)}, "
                               f"New this session: {new_urls_in_session}, "
                               f"Already processed: {len(self.processed_urls)}")
                    
                    # Check if we're finding new content
                    if new_urls_in_session == 0 or len(urls) == 0:
                        no_new_count += 1
                        if no_new_count >= 5:
                            logger.info("No new URLs found in 5 scrolls - end of page reached")
                            break
                    else:
                        no_new_count = 0
                    
                    # Scroll down
                    self.driver.execute_script("window.scrollBy(0, window.innerHeight);")
                    time.sleep(2)  # Safe delay
                    scroll_count += 1
                    
                    # Save progress
                    if scroll_count % 10 == 0:
                        self.db.save_progress(
                            self.audio_id,
                            total_found=len(self.found_urls),
                            total_processed=len(self.processed_urls),
                            last_scroll_position=scroll_count,
                            last_reel_url=list(self.found_urls)[-1] if self.found_urls else None
                        )
                
                except Exception as e:
                    logger.warning(f"Error during scroll {scroll_count}: {e}")
                    time.sleep(2)
                    continue
            
            logger.info(f"Page scrolling complete. Found {new_urls_in_session} new URLs")
            return new_urls_in_session
        
        except Exception as e:
            logger.error(f"Error scraping audio page: {e}")
            return 0
    
    def _extract_urls_from_page(self) -> Set[str]:
        """Extract reel/post URLs from current page using JavaScript"""
        urls = set()
        try:
            # Use JavaScript to extract all reel links (more reliable)
            js_code = r"""
            var urls = [];
            var links = document.querySelectorAll('a[href*="/reel/"], a[href*="/p/"]');
            for (var i = 0; i < links.length; i++) {
                var href = links[i].getAttribute('href');
                if (href) {
                    var url = href.split('?')[0];
                    if (!url.startsWith('http')) {
                        url = 'https://www.instagram.com' + url;
                    }
                    url = url.replace(/\/$/, '');
                    if (url.includes('/reel/') || url.includes('/p/')) {
                        urls.push(url);
                    }
                }
            }
            return urls;
            """
            
            result = self.driver.execute_script(js_code)
            if result:
                urls = set(result)
                logger.debug(f"Extracted {len(urls)} URLs from page")
            return urls
        except Exception as e:
            logger.debug(f"Error extracting URLs from page: {e}")
            return set()
    
    def fetch_reel_details(self, reel_url: str) -> Optional[Dict]:
        """
        Fetch detailed reel information
        
        Args:
            reel_url: Instagram reel/post URL
            
        Returns: Dict with reel details or None if failed
        """
        shortcode = self._extract_shortcode(reel_url)
        if not shortcode:
            logger.warning(f"Could not extract shortcode from {reel_url}")
            return None
        
        # Check if already in DB
        if self.db.reel_exists(shortcode):
            return None
        
        try:
            # Fetch with rate limiting and proxy rotation
            response = self.requester.get(reel_url, timeout=15)
            
            if not response or response.status_code != 200:
                self.db.log_request(reel_url, response.status_code if response else 0, 0)
                logger.warning(f"Failed to fetch {reel_url}: status {response.status_code if response else 'no response'}")
                return None
            
            html = response.text
            
            # Extract caption
            caption = self._extract_caption(html)
            
            # Extract profile
            profile_url = self._extract_profile_url(html)
            
            # Extract timestamp
            posted_at = self._extract_timestamp(html)
            
            # Validate data
            if not caption or not profile_url:
                error_msg = f"Missing data - caption: {bool(caption)}, profile: {bool(profile_url)}"
                self.db.add_validation_error(shortcode, reel_url, 'missing_data', error_msg)
                logger.warning(f"Validation error for {reel_url}: {error_msg}")
                return None
            
            return {
                'shortcode': shortcode,
                'url': reel_url,
                'caption': caption,
                'profile_url': profile_url,
                'posted_at': posted_at
            }
        
        except Exception as e:
            logger.error(f"Error fetching details for {reel_url}: {e}")
            self.db.add_validation_error(shortcode, reel_url, 'fetch_error', str(e))
            return None
    
    def _extract_caption(self, html: str) -> Optional[str]:
        """Extract caption from HTML"""
        try:
            # Look for caption in JSON
            match = re.search(r'"caption":"([^"\\]*(?:\\.[^"\\]*)*)"', html)
            if match:
                caption = match.group(1).replace('\\n', ' ').replace('\\', '')
                return caption[:500] if caption else None
            
            # Fallback: meta description
            match = re.search(r'<meta property="og:description" content="([^"]*)"', html)
            if match:
                return match.group(1)[:500]
        except:
            pass
        
        return None
    
    def _extract_profile_url(self, html: str) -> Optional[str]:
        """Extract profile URL from HTML"""
        try:
            match = re.search(r'"username":"([^"]+)"', html)
            if match:
                username = match.group(1)
                return f"https://www.instagram.com/{username}/"
        except:
            pass
        
        return None
    
    def _extract_timestamp(self, html: str) -> Optional[str]:
        """Extract post timestamp from HTML"""
        try:
            # Try Unix timestamp
            match = re.search(r'"taken_at_timestamp":(\d+)', html)
            if match:
                try:
                    ts = int(match.group(1))
                    return datetime.fromtimestamp(ts).isoformat()
                except:
                    pass
            
            # Try ISO format
            match = re.search(r'"taken_at":"([^"]+)"', html)
            if match:
                return match.group(1)
        except:
            pass
        
        return None
    
    def process_found_urls(self, batch_size: int = 50) -> int:
        """
        Process all found URLs and fetch details
        
        Returns: Number of successfully processed reels
        """
        total_found = len(self.found_urls)
        logger.info(f"Starting to process {total_found} found URLs...")
        
        processed = 0
        failed = 0
        
        for idx, url in enumerate(self.found_urls, 1):
            try:
                if url in self.processed_urls:
                    logger.debug(f"[{idx}/{total_found}] Already processed: {url}")
                    continue
                
                logger.info(f"[{idx}/{total_found}] Fetching: {url}")
                
                details = self.fetch_reel_details(url)
                
                if details:
                    # Store in DB
                    self.db.add_reel(
                        details['shortcode'],
                        details['url'],
                        details['caption'],
                        details['profile_url'],
                        details['posted_at']
                    )
                    self.processed_urls.add(url)
                    processed += 1
                    logger.info(f"  [+] Saved")
                else:
                    failed += 1
                    logger.warning(f"  [-] Failed to get details")
                
                # Batch save progress
                if (idx % batch_size) == 0:
                    self.db.save_progress(
                        self.audio_id,
                        total_found=total_found,
                        total_processed=len(self.processed_urls),
                        last_reel_url=url
                    )
                    logger.info(f"Batch progress saved: {processed} processed, {failed} failed")
            
            except Exception as e:
                logger.error(f"Error processing URL {idx}: {e}")
                failed += 1
        
        logger.info(f"Processing complete: {processed} succeeded, {failed} failed")
        return processed
    
    def export_results(self) -> bool:
        """Export all scraped reels to CSV"""
        try:
            csv_file = f"audio_{self.audio_id}_reels.csv"
            success = self.db.export_to_csv(csv_file)
            
            if success:
                stats = self.db.get_stats()
                logger.info(f"Export complete: {csv_file}")
                logger.info(f"Stats: {stats}")
            
            return success
        except Exception as e:
            logger.error(f"Error exporting results: {e}")
            return False
    
    def run_full_scrape(self, max_scrolls: int = 500):
        """Run complete scraping pipeline"""
        try:
            logger.info("="*70)
            logger.info("Starting Instagram Audio Reel Scraper (Production)")
            logger.info("="*70)
            
            # Phase 1: Collect URLs
            logger.info("\n[PHASE 1] Collecting reel URLs from audio page...")
            new_urls = self.scrape_audio_page_links(max_scrolls=max_scrolls)
            
            if not self.found_urls:
                logger.error("No URLs found!")
                return False
            
            logger.info(f"[PHASE 1] Complete: Found {len(self.found_urls)} URLs")
            
            # Phase 2: Fetch details
            logger.info("\n[PHASE 2] Fetching reel details...")
            processed = self.process_found_urls()
            
            logger.info(f"[PHASE 2] Complete: Processed {processed} reels")
            
            # Phase 3: Export
            logger.info("\n[PHASE 3] Exporting to CSV...")
            self.export_results()
            
            logger.info("\n" + "="*70)
            logger.info("Scraping pipeline complete!")
            logger.info("="*70)
            
            return True
        
        except Exception as e:
            logger.error(f"Error in scraping pipeline: {e}")
            return False


def main():
    """Main entry point"""
    AUDIO_URL = "https://www.instagram.com/reels/audio/954419582949643"
    
    # Optional: Provide Chrome profile path if you have one
    # Find it at: C:\Users\<username>\AppData\Local\Google\Chrome\User Data
    CHROME_PROFILE = None  # Auto-detect or leave None
    
    # Optional: Provide proxy list
    PROXIES = None  # Set to proxy list if available
    
    scraper = InstagramReelScraper(
        audio_url=AUDIO_URL,
        use_existing_chrome=True,
        chrome_profile_path=CHROME_PROFILE,
        proxy_list=PROXIES
    )
    
    # Initialize driver
    if not scraper.initialize_driver():
        logger.error("Failed to initialize driver")
        return
    
    try:
        # Run scraper
        scraper.run_full_scrape(max_scrolls=500)
    
    finally:
        scraper.close_driver()
        scraper.requester.close()


if __name__ == "__main__":
    main()
