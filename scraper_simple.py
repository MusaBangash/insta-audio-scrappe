"""
Simple Instagram Audio Reel Scraper - Manual Control Version
You open Chrome, navigate to the audio page, then this script extracts reel data
"""

import csv
import time
import logging
import re
from datetime import datetime
from typing import List, Dict, Optional, Set
import requests
from bs4 import BeautifulSoup

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_simple.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class SimpleInstagramScraper:
    """Simple scraper - you open Chrome, we extract data"""
    
    def __init__(self, audio_id: str = "954419582949643"):
        self.audio_id = audio_id
        self.audio_url = f"https://www.instagram.com/reels/audio/{audio_id}"
        self.reels_data: List[Dict] = []
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.csv_file = f"instagram_reels_{audio_id}.csv"
    
    def fetch_reel_data(self, reel_url: str) -> Optional[Dict]:
        """Fetch data from a single reel URL"""
        try:
            logger.info(f"Fetching: {reel_url}")
            
            response = self.session.get(reel_url, timeout=15)
            if response.status_code != 200:
                logger.warning(f"Failed: status {response.status_code}")
                return None
            
            html = response.text
            
            # Extract caption
            caption = self._extract_from_html(html, r'"caption":"([^"\\]*(?:\\.[^"\\]*)*)"')
            if not caption:
                caption = self._extract_from_html(html, r'<meta property="og:description" content="([^"]*)"')
            
            # Extract profile/username
            username = self._extract_from_html(html, r'"username":"([^"]+)"')
            profile_url = f"https://www.instagram.com/{username}/" if username else "N/A"
            
            # Extract timestamp
            posted_at = self._extract_from_html(html, r'"taken_at_timestamp":(\d+)')
            if posted_at:
                try:
                    posted_at = datetime.fromtimestamp(int(posted_at)).isoformat()
                except:
                    posted_at = "N/A"
            else:
                posted_at = self._extract_from_html(html, r'"taken_at":"([^"]+)"') or "N/A"
            
            if not caption or not username:
                logger.warning(f"Missing data for {reel_url}")
                return None
            
            data = {
                'url': reel_url,
                'caption': caption[:500] if caption else "N/A",
                'profile_url': profile_url,
                'posted_at': posted_at
            }
            
            logger.info(f"✓ Got data: {username}")
            return data
        
        except Exception as e:
            logger.error(f"Error fetching {reel_url}: {e}")
            return None
    
    def _extract_from_html(self, html: str, pattern: str) -> Optional[str]:
        """Extract string from HTML using regex"""
        try:
            match = re.search(pattern, html)
            if match:
                value = match.group(1)
                # Clean escape sequences
                value = value.replace('\\n', ' ').replace('\\', '').replace('&quot;', '"')
                return value
        except:
            pass
        return None
    
    def get_reel_urls_from_file(self, urls_file: str) -> Set[str]:
        """Load reel URLs from a file (one per line)"""
        urls = set()
        try:
            with open(urls_file, 'r') as f:
                for line in f:
                    url = line.strip()
                    if url:
                        urls.add(url)
            logger.info(f"Loaded {len(urls)} URLs from {urls_file}")
            return urls
        except Exception as e:
            logger.error(f"Could not load URLs: {e}")
            return set()
    
    def process_reels(self, reel_urls: List[str], delay: float = 0.5):
        """Process a list of reel URLs and extract data"""
        logger.info(f"Processing {len(reel_urls)} reels...")
        
        processed = 0
        failed = 0
        
        for idx, url in enumerate(reel_urls, 1):
            try:
                logger.info(f"[{idx}/{len(reel_urls)}]")
                
                data = self.fetch_reel_data(url)
                if data:
                    self.reels_data.append(data)
                    processed += 1
                else:
                    failed += 1
                
                time.sleep(delay)
            
            except Exception as e:
                logger.error(f"Error: {e}")
                failed += 1
                time.sleep(1)
            
            # Save progress
            if idx % 20 == 0:
                self.export_to_csv()
                logger.info(f"Progress: {processed} ok, {failed} failed")
        
        logger.info(f"Done! {processed} succeeded, {failed} failed")
    
    def export_to_csv(self):
        """Export data to CSV"""
        try:
            with open(self.csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=['url', 'caption', 'profile_url', 'posted_at'])
                writer.writeheader()
                for reel in self.reels_data:
                    writer.writerow(reel)
            
            logger.info(f"Saved {len(self.reels_data)} reels to {self.csv_file}")
            return True
        except Exception as e:
            logger.error(f"Export failed: {e}")
            return False


# USAGE:
if __name__ == "__main__":
    logger.info("="*70)
    logger.info("Simple Instagram Reel Scraper")
    logger.info("="*70)
    
    scraper = SimpleInstagramScraper()
    
    # STEP 1: You need to provide reel URLs
    # Option A: Load from a file (one URL per line)
    urls_file = "reel_urls.txt"
    
    try:
        reel_urls = list(scraper.get_reel_urls_from_file(urls_file))
        if reel_urls:
            scraper.process_reels(reel_urls, delay=0.3)
            scraper.export_to_csv()
        else:
            logger.info(f"No URLs in {urls_file}")
            logger.info("Please manually open Chrome to:")
            logger.info(f"  {scraper.audio_url}")
            logger.info("Then save all reel links to reel_urls.txt (one per line)")
    except Exception as e:
        logger.error(f"Error: {e}")
    
    logger.info("="*70)
    logger.info("Complete!")
    logger.info("="*70)
