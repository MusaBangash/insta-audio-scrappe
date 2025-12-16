"""
Instagram Audio Track Reel Scraper - API/GraphQL Version
Extracts reel data from Instagram's internal GraphQL endpoint
"""

import os
import csv
import json
import time
import logging
import re
from datetime import datetime
from typing import List, Dict, Set, Optional
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_api.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

try:
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
except ImportError:
    logger.error("requests not installed. Install with: pip install requests")
    exit(1)


class InstagramAudioScraperAPI:
    def __init__(self, audio_url: str):
        self.audio_url = audio_url
        self.audio_id = self._extract_audio_id(audio_url)
        self.posts = []
        self.seen_urls: Set[str] = set()
        self.csv_file = f"audio_{self.audio_id}_reels.csv"
        self.json_file = f"audio_{self.audio_id}_data.json"
        
        # Session with retries
        self.session = self._create_session()
        self.load_existing_data()
        
        # Headers to mimic browser
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'en-US,en;q=0.9',
            'X-Requested-With': 'XMLHttpRequest',
        }
    
    def _create_session(self) -> requests.Session:
        """Create requests session with retry strategy"""
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
            backoff_factor=1
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session
    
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
    
    def get_audio_page_html(self) -> Optional[str]:
        """Fetch the audio page HTML to extract initial data"""
        try:
            logger.info(f"Fetching audio page: {self.audio_url}")
            response = self.session.get(self.audio_url, headers=self.headers, timeout=15)
            response.raise_for_status()
            return response.text
        except Exception as e:
            logger.error(f"Failed to fetch audio page: {e}")
            return None
    
    def extract_initial_data(self, html: str) -> Optional[Dict]:
        """Extract initial data from page HTML"""
        try:
            # Instagram stores initial data in window.__additionalDataLoaded or similar
            # Look for the props object
            patterns = [
                r'<script[^>]*>\s*window\.__data\s*=\s*({.*?})\s*;</script>',
                r'<script[^>]*>\s*window\.__initialData\s*=\s*({.*?})\s*;</script>',
                r'"__typename":"AudioSong".*?"id":"' + re.escape(self.audio_id) + r'".*?\}',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, html, re.DOTALL)
                if match:
                    logger.info(f"Found data with pattern: {pattern[:30]}...")
                    try:
                        data = json.loads(match.group(1) if '(' in pattern else match.group(0))
                        return data
                    except:
                        continue
            
            logger.warning("Could not extract initial data from page")
            return None
        except Exception as e:
            logger.error(f"Error extracting initial data: {e}")
            return None
    
    def scrape_via_graphql(self, max_posts: int = None, delay: float = 1.0) -> bool:
        """Scrape using Instagram's GraphQL endpoint"""
        try:
            # Instagram GraphQL endpoint
            graphql_url = "https://www.instagram.com/graphql/query/"
            
            # Variables for querying audio reels
            variables = {
                "audio_id": self.audio_id,
                "first": 50,  # Results per page
                "after": None
            }
            
            # Query to get reels using audio
            query = """
            query GetAudioReels($audio_id: String!, $first: Int!, $after: String) {
                audios_by_id(id: $audio_id) {
                    id
                    name
                    duration_in_ms
                    media_count
                    media_primary_edge {
                        edges {
                            node {
                                id
                                shortcode
                                caption_text
                                taken_at_timestamp
                                owner {
                                    username
                                    id
                                }
                            }
                            cursor
                        }
                        page_info {
                            has_next_page
                            end_cursor
                        }
                    }
                }
            }
            """
            
            attempt = 0
            max_attempts = 5
            after_cursor = None
            
            while attempt < max_attempts:
                try:
                    attempt += 1
                    logger.info(f"GraphQL attempt {attempt}/{max_attempts}")
                    
                    variables['after'] = after_cursor
                    
                    data = {
                        'query': query,
                        'variables': json.dumps(variables)
                    }
                    
                    response = self.session.post(
                        graphql_url,
                        data=data,
                        headers=self.headers,
                        timeout=15
                    )
                    response.raise_for_status()
                    
                    result = response.json()
                    
                    if 'errors' in result:
                        logger.warning(f"GraphQL error: {result['errors']}")
                        return self._fallback_scrape()
                    
                    # Extract reels from response
                    reels = self._extract_reels_from_graphql(result)
                    
                    if not reels:
                        logger.info("No more reels found")
                        break
                    
                    for reel in reels:
                        if max_posts and len(self.posts) >= max_posts:
                            logger.info(f"Reached max posts: {max_posts}")
                            self.save_progress()
                            return True
                        
                        if reel['url'] not in self.seen_urls:
                            self.posts.append(reel)
                            self.seen_urls.add(reel['url'])
                            logger.info(f"[{len(self.posts)}] Added: {reel['url']}")
                    
                    # Check if more pages
                    has_next, end_cursor = self._get_pagination_info(result)
                    if not has_next or not end_cursor:
                        logger.info("No more pages")
                        break
                    
                    after_cursor = end_cursor
                    
                    # Rate limiting
                    time.sleep(delay)
                    
                    # Save progress
                    if len(self.posts) % 50 == 0:
                        self.save_progress()
                    
                except requests.exceptions.RequestException as e:
                    logger.error(f"Request error on attempt {attempt}: {e}")
                    if attempt < max_attempts:
                        wait_time = 5 * attempt
                        logger.info(f"Waiting {wait_time}s before retry...")
                        time.sleep(wait_time)
                except Exception as e:
                    logger.error(f"Error on attempt {attempt}: {e}")
                    if attempt < max_attempts:
                        time.sleep(5)
            
            self.save_progress()
            logger.info(f"Scrape complete. Total posts: {len(self.posts)}")
            return True
            
        except Exception as e:
            logger.error(f"GraphQL scraping failed: {e}")
            self.save_progress()
            return self._fallback_scrape()
    
    def _fallback_scrape(self) -> bool:
        """Fallback method: scrape from audio page HTML"""
        logger.info("Using fallback HTML scraping method...")
        try:
            html = self.get_audio_page_html()
            if not html:
                return False
            
            # Look for reel links in HTML
            # Pattern: /reel/[code]/ or /p/[code]/
            pattern = r'href=["\'](/(?:reel|p)/([a-zA-Z0-9_-]+)/)["\']'
            matches = re.finditer(pattern, html)
            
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
                    logger.info(f"[{len(self.posts)}] Found: {url}")
            
            self.save_progress()
            logger.info(f"Fallback scrape complete. Found {len(self.posts)} posts")
            return len(self.posts) > 0
            
        except Exception as e:
            logger.error(f"Fallback scraping failed: {e}")
            return False
    
    def _extract_reels_from_graphql(self, response: Dict) -> List[Dict]:
        """Extract reel data from GraphQL response"""
        reels = []
        try:
            # Navigate through response structure
            audio_data = response.get('data', {}).get('audios_by_id', {})
            edges = audio_data.get('media_primary_edge', {}).get('edges', [])
            
            for edge in edges:
                try:
                    node = edge.get('node', {})
                    reel_data = {
                        'url': f"https://www.instagram.com/p/{node.get('shortcode')}/",
                        'caption': node.get('caption_text', ''),
                        'profile_url': f"https://www.instagram.com/{node.get('owner', {}).get('username')}/",
                        'posted_at': self._format_timestamp(node.get('taken_at_timestamp'))
                    }
                    reels.append(reel_data)
                except Exception as e:
                    logger.warning(f"Error processing reel node: {e}")
                    continue
        except Exception as e:
            logger.warning(f"Error extracting reels from GraphQL: {e}")
        
        return reels
    
    def _get_pagination_info(self, response: Dict) -> tuple:
        """Extract pagination info from GraphQL response"""
        try:
            page_info = response.get('data', {}).get('audios_by_id', {}).get('media_primary_edge', {}).get('page_info', {})
            has_next = page_info.get('has_next_page', False)
            end_cursor = page_info.get('end_cursor')
            return has_next, end_cursor
        except:
            return False, None
    
    def _format_timestamp(self, timestamp: Optional[int]) -> str:
        """Convert Unix timestamp to ISO format"""
        if timestamp:
            try:
                return datetime.fromtimestamp(timestamp).isoformat()
            except:
                return str(timestamp)
        return "N/A"
    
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
    logger.info("Instagram Audio Track Reel Scraper (API/GraphQL)")
    logger.info("="*60)
    
    scraper = InstagramAudioScraperAPI(AUDIO_URL)
    
    # Try GraphQL scraping
    logger.info("Attempting GraphQL scraping...")
    success = scraper.scrape_via_graphql(max_posts=None, delay=1.0)
    
    if not success or len(scraper.posts) == 0:
        logger.info("GraphQL method yielded no results, trying fallback...")
    
    # Export
    scraper.export_to_csv()
    
    logger.info("Done!")


if __name__ == "__main__":
    main()
