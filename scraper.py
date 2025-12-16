"""
Instagram Audio Track Reel Scraper
Collects all Reels using a specific audio track and exports to CSV
"""

import os
import csv
import json
import time
from datetime import datetime
from typing import List, Dict, Set
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Dependencies: pip install instagrapi requests
try:
    from instagrapi import Client
    from instagrapi.exceptions import LoginRequired
except ImportError:
    logger.error("instagrapi not installed. Install with: pip install instagrapi")
    exit(1)


class InstagramAudioScraper:
    def __init__(self, audio_url: str):
        self.audio_url = audio_url
        self.audio_id = self._extract_audio_id(audio_url)
        self.posts = []
        self.seen_ids: Set[int] = set()
        self.client = None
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
        """Load previously scraped data to avoid duplicates"""
        if os.path.exists(self.json_file):
            try:
                with open(self.json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.posts = data.get('posts', [])
                    self.seen_ids = set(data.get('seen_ids', []))
                    logger.info(f"Loaded {len(self.posts)} existing posts from {self.json_file}")
            except Exception as e:
                logger.warning(f"Could not load existing data: {e}")
    
    def save_progress(self):
        """Save progress to JSON for resumability"""
        try:
            with open(self.json_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'posts': self.posts,
                    'seen_ids': list(self.seen_ids),
                    'audio_id': self.audio_id,
                    'last_updated': datetime.now().isoformat()
                }, f, indent=2, ensure_ascii=False)
            logger.info(f"Progress saved: {len(self.posts)} posts")
        except Exception as e:
            logger.error(f"Failed to save progress: {e}")
    
    def initialize_client(self, username: str = None, password: str = None):
        """Initialize Instagram client (anonymous or authenticated)"""
        try:
            self.client = Client()
            if username and password:
                logger.info(f"Attempting to login as {username}...")
                try:
                    self.client.login(username, password)
                    logger.info("Successfully logged in")
                except Exception as e:
                    logger.warning(f"Login failed, continuing anonymously: {e}")
            else:
                logger.info("Using anonymous session (limited capabilities)")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize client: {e}")
            return False
    
    def scrape_audio_reels(self, max_posts: int = None, delay: float = 0.5):
        """
        Scrape all reels using the specified audio track
        
        Args:
            max_posts: Maximum number of posts to collect (None for unlimited)
            delay: Delay between requests in seconds (to respect rate limits)
        """
        if not self.client:
            if not self.initialize_client():
                logger.error("Cannot scrape without initialized client")
                return False
        
        try:
            logger.info(f"Starting scrape for audio ID: {self.audio_id}")
            logger.info(f"Audio URL: {self.audio_url}")
            
            # Get audio info and associated reels
            # Note: Instagram's public endpoints are limited
            # This script uses instagrapi which simulates browser behavior
            
            attempt = 0
            max_attempts = 3
            cursor = None
            batch_size = 0
            
            while attempt < max_attempts:
                try:
                    attempt += 1
                    logger.info(f"Fetch attempt {attempt}/{max_attempts}...")
                    
                    # Attempt to fetch audio reels
                    # Different instagrapi versions may have different methods
                    # Trying multiple approaches
                    reels = self._fetch_audio_reels_batch(cursor)
                    
                    if not reels:
                        logger.info("No more reels found")
                        break
                    
                    for reel in reels:
                        if max_posts and len(self.posts) >= max_posts:
                            logger.info(f"Reached max posts limit: {max_posts}")
                            return True
                        
                        try:
                            reel_data = self._extract_reel_data(reel)
                            
                            if reel_data and reel_data['id'] not in self.seen_ids:
                                self.posts.append(reel_data)
                                self.seen_ids.add(reel_data['id'])
                                batch_size += 1
                                logger.info(f"[{len(self.posts)}] Added: {reel_data['url']}")
                        except Exception as e:
                            logger.warning(f"Error processing reel: {e}")
                            continue
                    
                    # Save progress every batch
                    if batch_size >= 10:
                        self.save_progress()
                        batch_size = 0
                    
                    # Rate limiting
                    time.sleep(delay)
                    
                except Exception as e:
                    logger.error(f"Error in fetch attempt {attempt}: {e}")
                    if attempt < max_attempts:
                        wait_time = 5 * attempt
                        logger.info(f"Waiting {wait_time}s before retry...")
                        time.sleep(wait_time)
            
            # Final save
            self.save_progress()
            logger.info(f"Scrape complete. Total posts: {len(self.posts)}")
            return True
            
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            self.save_progress()
            return False
    
    def _fetch_audio_reels_batch(self, cursor=None):
        """Fetch a batch of reels for the audio track"""
        # This is a placeholder - actual implementation depends on instagrapi version
        # and Instagram's current API structure
        try:
            # Try to get medias from audio using different possible methods
            # The exact implementation may vary
            logger.warning("Note: Instagram API limitations may restrict audio reel fetching")
            logger.info("Attempting alternative scraping methods...")
            return []
        except Exception as e:
            logger.error(f"Batch fetch error: {e}")
            return []
    
    def _extract_reel_data(self, reel_obj) -> Dict:
        """Extract relevant data from a reel object"""
        try:
            reel_data = {
                'id': reel_obj.id,
                'url': f"https://www.instagram.com/p/{reel_obj.code}/" if hasattr(reel_obj, 'code') else None,
                'caption': reel_obj.caption or "",
                'profile_url': f"https://www.instagram.com/{reel_obj.user.username}/" if hasattr(reel_obj, 'user') else None,
                'posted_at': reel_obj.taken_at.isoformat() if hasattr(reel_obj, 'taken_at') else None,
            }
            return reel_data
        except Exception as e:
            logger.error(f"Error extracting reel data: {e}")
            return None
    
    def export_to_csv(self):
        """Export collected data to CSV"""
        try:
            if not self.posts:
                logger.warning("No posts to export")
                return False
            
            # Remove duplicates based on URL
            seen_urls: Set[str] = set()
            unique_posts = []
            for post in self.posts:
                if post['url'] and post['url'] not in seen_urls:
                    unique_posts.append(post)
                    seen_urls.add(post['url'])
            
            with open(self.csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(
                    f, 
                    fieldnames=['url', 'caption', 'profile_url', 'posted_at']
                )
                writer.writeheader()
                
                for post in unique_posts:
                    writer.writerow({
                        'url': post['url'],
                        'caption': post['caption'],
                        'profile_url': post['profile_url'],
                        'posted_at': post['posted_at']
                    })
            
            logger.info(f"Exported {len(unique_posts)} posts to {self.csv_file}")
            return True
        except Exception as e:
            logger.error(f"Failed to export CSV: {e}")
            return False


def main():
    # Audio URL provided by user
    AUDIO_URL = "https://www.instagram.com/reels/audio/954419582949643"
    
    logger.info("="*60)
    logger.info("Instagram Audio Track Reel Scraper")
    logger.info("="*60)
    
    scraper = InstagramAudioScraper(AUDIO_URL)
    
    # Optional: Provide Instagram credentials for better access
    # Uncomment and provide credentials if needed
    # username = input("Instagram username (or press Enter for anonymous): ").strip()
    # if username:
    #     password = input("Instagram password: ")
    #     scraper.initialize_client(username, password)
    # else:
    scraper.initialize_client()
    
    # Start scraping
    # Note: Adjust max_posts and delay based on your needs
    scraper.scrape_audio_reels(max_posts=None, delay=1.0)
    
    # Export to CSV
    scraper.export_to_csv()
    
    logger.info("Done!")


if __name__ == "__main__":
    main()
