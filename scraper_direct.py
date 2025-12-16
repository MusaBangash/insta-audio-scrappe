"""
Instagram Audio Track Reel Scraper - Direct API/HTML Parser
Extracts embedded data from the Instagram audio page HTML
"""

import os
import csv
import json
import time
import logging
import re
from datetime import datetime
from typing import List, Dict, Set, Optional
import requests

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_direct.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class DirectInstagramScraper:
    def __init__(self, audio_url: str):
        self.audio_url = audio_url
        self.audio_id = self._extract_audio_id(audio_url)
        self.posts = []
        self.seen_urls: Set[str] = set()
        self.csv_file = f"audio_{self.audio_id}_reels.csv"
        self.json_file = f"audio_{self.audio_id}_data.json"
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        })
        self.load_existing_data()
    
    def _extract_audio_id(self, url: str) -> str:
        """Extract audio ID from Instagram audio URL"""
        audio_id = url.rstrip('/').split('/')[-1]
        return audio_id
    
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
        """Save progress"""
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
    
    def scrape_audio_page(self) -> bool:
        """
        Fetch the audio page and extract the initial JSON data that Instagram embeds
        """
        try:
            logger.info(f"Fetching audio page: {self.audio_url}")
            response = self.session.get(self.audio_url, timeout=15)
            response.raise_for_status()
            
            html = response.text
            logger.info(f"Page loaded, size: {len(html)} bytes")
            
            # Extract JSON data from HTML
            # Instagram embeds data in <script type="application/json"> tags
            json_data = self._extract_initial_data(html)
            
            if json_data:
                logger.info("Successfully extracted initial data")
                self._process_json_data(json_data)
                return len(self.posts) > 0
            else:
                logger.warning("Could not extract initial data, trying alternative methods...")
                return self._scrape_with_fallback(html)
        
        except Exception as e:
            logger.error(f"Error scraping audio page: {e}")
            return False
    
    def _extract_initial_data(self, html: str) -> Optional[Dict]:
        """Extract JSON data embedded in page"""
        try:
            # Look for scripts with JSON data
            script_patterns = [
                r'<script type="application/json"[^>]*>({.*?})</script>',
                r'window\.__initialData\s*=\s*({.*?});\s*</script>',
            ]
            
            for pattern in script_patterns:
                matches = re.finditer(pattern, html, re.DOTALL)
                for match in matches:
                    try:
                        data = json.loads(match.group(1))
                        logger.info(f"Found JSON data using pattern: {pattern[:30]}...")
                        return data
                    except json.JSONDecodeError:
                        continue
            
            # Alternative: look for the shared_data object
            if '__sharedData' in html:
                start = html.find('window.__sharedData = ') + len('window.__sharedData = ')
                end = html.find(';</script>', start)
                if start > 0 and end > 0:
                    try:
                        data = json.loads(html[start:end])
                        logger.info("Found data in __sharedData")
                        return data
                    except:
                        pass
            
            logger.warning("No JSON data found in expected locations")
            return None
        except Exception as e:
            logger.error(f"Error extracting initial data: {e}")
            return None
    
    def _process_json_data(self, data: Dict):
        """Process extracted JSON data to find reels"""
        try:
            # Navigate through the nested structure
            # Instagram's structure varies, so try multiple paths
            
            # Path 1: Recent reels in the audio page
            if 'entry_point_container' in data:
                self._extract_reels_from_entry_point(data)
            
            # Path 2: Direct media edges
            if 'xdt_api' in data:
                self._extract_reels_from_xdt_api(data)
            
            # Path 3: Properties structure
            if 'properties' in data:
                self._extract_reels_from_properties(data)
            
            logger.info(f"Processed JSON data, found {len(self.posts)} posts so far")
        except Exception as e:
            logger.error(f"Error processing JSON data: {e}")
    
    def _extract_reels_from_entry_point(self, data: Dict):
        """Extract reels from entry point structure"""
        try:
            sections = data.get('entry_point_container', {}).get('root', {}).get('main', {}).get('sections', [])
            for section in sections:
                medias = section.get('section_body', {}).get('contents', [])
                self._process_media_items(medias)
        except Exception as e:
            logger.debug(f"Error in entry_point extraction: {e}")
    
    def _extract_reels_from_xdt_api(self, data: Dict):
        """Extract reels from xdt_api structure"""
        try:
            xdt = data.get('xdt_api', {})
            medias = xdt.get('medias', [])
            self._process_media_items(medias)
        except Exception as e:
            logger.debug(f"Error in xdt_api extraction: {e}")
    
    def _extract_reels_from_properties(self, data: Dict):
        """Extract reels from properties"""
        try:
            props = data.get('properties', {})
            initial_data = props.get('initialData', {})
            medias = initial_data.get('medias', [])
            self._process_media_items(medias)
        except Exception as e:
            logger.debug(f"Error in properties extraction: {e}")
    
    def _process_media_items(self, items: List):
        """Process a list of media items"""
        for item in items:
            try:
                # Extract basic info
                if isinstance(item, dict):
                    reel_url = item.get('url') or item.get('link')
                    if not reel_url:
                        # Try to construct from code/ID
                        code = item.get('code') or item.get('id', '').split('_')[0]
                        if code:
                            reel_url = f"https://www.instagram.com/p/{code}/"
                    
                    if reel_url and reel_url not in self.seen_urls:
                        post_data = {
                            'url': reel_url,
                            'caption': item.get('caption_text', '') or item.get('caption', ''),
                            'profile_url': '',
                            'posted_at': item.get('taken_at', '') or item.get('posted_at', '')
                        }
                        
                        # Try to get profile info
                        owner = item.get('owner', {})
                        if isinstance(owner, dict):
                            username = owner.get('username')
                            if username:
                                post_data['profile_url'] = f"https://www.instagram.com/{username}/"
                        
                        self.posts.append(post_data)
                        self.seen_urls.add(reel_url)
                        logger.info(f"[{len(self.posts)}] Added: {reel_url}")
            except Exception as e:
                logger.debug(f"Error processing item: {e}")
    
    def _scrape_with_fallback(self, html: str) -> bool:
        """Fallback: scrape reel links directly from HTML"""
        logger.info("Using fallback HTML scraping...")
        try:
            # Find all reel/post links
            pattern = r'href="(/(?:reel|p)/([a-zA-Z0-9_-]+)/)"'
            matches = re.finditer(pattern, html)
            
            count = 0
            for match in matches:
                url = f"https://www.instagram.com{match.group(1)}"
                
                if url not in self.seen_urls:
                    reel_data = {
                        'url': url,
                        'caption': 'N/A',
                        'profile_url': 'N/A',
                        'posted_at': 'N/A'
                    }
                    self.posts.append(reel_data)
                    self.seen_urls.add(url)
                    count += 1
                    
                    if count % 100 == 0:
                        logger.info(f"Found {count} reels from HTML...")
            
            logger.info(f"Found {count} reel links from HTML")
            self.save_progress()
            return count > 0
        except Exception as e:
            logger.error(f"Fallback scraping failed: {e}")
            return False
    
    def fetch_full_details_for_reels(self, delay: float = 0.3, limit: int = None) -> bool:
        """
        For reels that are missing details, fetch them individually
        """
        logger.info(f"Fetching detailed info for {len(self.posts)} reels...")
        
        processed = 0
        for idx, post in enumerate(self.posts):
            if limit and processed >= limit:
                break
            
            # Only fetch if missing caption or profile
            if post.get('caption') == 'N/A' or post.get('profile_url') == 'N/A':
                try:
                    logger.info(f"[{idx+1}/{len(self.posts)}] Fetching: {post['url']}")
                    details = self._fetch_single_reel_details(post['url'])
                    
                    if details:
                        post.update(details)
                        processed += 1
                    
                    time.sleep(delay)
                except Exception as e:
                    logger.warning(f"Error fetching details: {e}")
                    time.sleep(1)
            
            if (idx + 1) % 20 == 0:
                self.save_progress()
        
        logger.info(f"Fetched details for {processed} reels")
        self.save_progress()
        return True
    
    def _fetch_single_reel_details(self, reel_url: str) -> Optional[Dict]:
        """Fetch details for a single reel from its page"""
        try:
            response = self.session.get(reel_url, timeout=10)
            response.raise_for_status()
            html = response.text
            
            details = {}
            
            # Extract caption
            caption_match = re.search(r'"caption":"([^"]*)', html)
            if caption_match:
                details['caption'] = caption_match.group(1)[:500]  # Limit caption length
            
            # Extract profile
            profile_match = re.search(r'"username":"([^"]+)"', html)
            if profile_match:
                details['profile_url'] = f"https://www.instagram.com/{profile_match.group(1)}/"
            
            # Extract date
            timestamp_match = re.search(r'"taken_at_timestamp":(\d+)', html)
            if timestamp_match:
                try:
                    timestamp = int(timestamp_match.group(1))
                    details['posted_at'] = datetime.fromtimestamp(timestamp).isoformat()
                except:
                    pass
            
            return details if details else None
        except Exception as e:
            logger.debug(f"Error fetching reel details: {e}")
            return None
    
    def export_to_csv(self):
        """Export to CSV"""
        try:
            if not self.posts:
                logger.warning("No posts to export")
                return False
            
            # Deduplicate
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
            
            logger.info(f"Exported {len(unique_posts)} posts to {self.csv_file}")
            return True
        except Exception as e:
            logger.error(f"Failed to export CSV: {e}")
            return False


def main():
    AUDIO_URL = "https://www.instagram.com/reels/audio/954419582949643"
    
    logger.info("="*70)
    logger.info("Instagram Audio Track Reel Scraper - Direct API")
    logger.info("="*70)
    
    scraper = DirectInstagramScraper(AUDIO_URL)
    
    # Step 1: Scrape the audio page
    logger.info("\n--- STEP 1: Scraping Audio Page ---")
    if scraper.scrape_audio_page():
        logger.info(f"Found {len(scraper.posts)} posts with basic info")
    else:
        logger.error("Failed to scrape audio page")
        return
    
    # Step 2: Fetch full details for posts missing info
    logger.info("\n--- STEP 2: Fetching Full Details ---")
    scraper.fetch_full_details_for_reels(delay=0.2, limit=None)
    
    # Step 3: Export to CSV
    logger.info("\n--- STEP 3: Exporting to CSV ---")
    scraper.export_to_csv()
    
    logger.info("\n" + "="*70)
    logger.info(f"Done! CSV: {scraper.csv_file}")
    logger.info("="*70)


if __name__ == "__main__":
    main()
