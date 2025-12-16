#!/usr/bin/env python3
"""
Extract data from individual Instagram reel URLs
Works while you manually browse and collect reel links
"""

import requests
import re
import json
import csv
import logging
from typing import Dict, Optional
from urllib.parse import urlparse

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

class ReelDataExtractor:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.reels_data = []
    
    def extract_from_url(self, reel_url: str) -> Optional[Dict]:
        """Extract caption, profile, and timestamp from a reel URL"""
        try:
            logger.info(f"Fetching: {reel_url}")
            response = requests.get(reel_url, headers=self.headers, timeout=10)
            
            if response.status_code != 200:
                logger.warning(f"  Status: {response.status_code}")
                return None
            
            html = response.text
            
            # Extract data from HTML
            data = {}
            data['url'] = reel_url
            
            # Try to extract JSON from script tags
            json_data = None
            try:
                # Look for sharedData or similar JSON
                json_match = re.search(r'<script type="application/ld\+json">({.*?})</script>', html, re.DOTALL)
                if json_match:
                    json_data = json.loads(json_match.group(1))
            except:
                pass
            
            # Caption - multiple pattern attempts
            caption = ""
            
            # Pattern 1: From JSON-LD
            if json_data and isinstance(json_data, dict):
                if 'description' in json_data:
                    caption = json_data['description']
                elif 'caption' in json_data:
                    caption = json_data['caption']
            
            # Pattern 2: Meta og:description
            if not caption:
                og_match = re.search(r'<meta property="og:description" content="([^"]*)"', html)
                if og_match:
                    caption = og_match.group(1)
            
            # Pattern 3: Direct text search for caption-like content
            if not caption:
                caption_match = re.search(r'"caption":\s*"([^"\\]*(\\.[^"\\]*)*)"', html)
                if caption_match:
                    caption = caption_match.group(1).replace('\\"', '"')
            
            data['caption'] = caption[:500] if caption else ""
            
            # Profile URL/Username
            profile_url = ""
            
            # Pattern 1: From URL structure
            username_match = re.search(r'https://www\.instagram\.com/([^/]+)/', reel_url)
            if username_match:
                username = username_match.group(1)
                if username not in ['reel', 'p', 'reels']:
                    profile_url = f"https://www.instagram.com/{username}/"
            
            # Pattern 2: From HTML meta
            if not profile_url:
                og_url = re.search(r'<meta property="og:url" content="https://www\.instagram\.com/([^/]+)/"', html)
                if og_url:
                    profile_url = f"https://www.instagram.com/{og_url.group(1)}/"
            
            # Pattern 3: Search for username in page
            if not profile_url:
                user_match = re.search(r'"username":\s*"([^"]+)"', html)
                if user_match:
                    profile_url = f"https://www.instagram.com/{user_match.group(1)}/"
            
            data['profile_url'] = profile_url
            
            # Timestamp
            timestamp = ""
            
            # Pattern 1: Published date from og:meta
            date_match = re.search(r'<meta property="article:published_time" content="([^"]+)"', html)
            if date_match:
                timestamp = date_match.group(1)
            
            # Pattern 2: From JSON
            if not timestamp and json_data:
                if 'datePublished' in json_data:
                    timestamp = json_data['datePublished']
                elif 'uploadDate' in json_data:
                    timestamp = json_data['uploadDate']
            
            # Pattern 3: Unix timestamp
            if not timestamp:
                ts_match = re.search(r'"taken_at":\s*(\d+)', html)
                if ts_match:
                    from datetime import datetime
                    ts = int(ts_match.group(1))
                    timestamp = datetime.fromtimestamp(ts).isoformat()
            
            data['posted_at'] = timestamp
            
            logger.info(f"  ✓ URL: {reel_url}")
            logger.info(f"    Caption: {data['caption'][:60] if data['caption'] else 'NOT FOUND'}...")
            logger.info(f"    Profile: {data['profile_url']}")
            logger.info(f"    Date: {data['posted_at']}")
            return data
            
        except Exception as e:
            logger.error(f"  Error: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def extract_batch(self, urls: list) -> list:
        """Extract data from multiple URLs"""
        results = []
        for i, url in enumerate(urls, 1):
            logger.info(f"[{i}/{len(urls)}]")
            data = self.extract_from_url(url)
            if data:
                results.append(data)
                self.reels_data.append(data)
        return results
    
    def save_csv(self, filename: str = "instagram_reels_954419582949643.csv"):
        """Save extracted data to CSV"""
        if not self.reels_data:
            logger.warning("No data to save")
            return
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['url', 'caption', 'profile_url', 'posted_at'])
            writer.writeheader()
            writer.writerows(self.reels_data)
        
        logger.info(f"✓ Saved {len(self.reels_data)} reels to {filename}")

def main():
    extractor = ReelDataExtractor()
    
    print("\n" + "=" * 70)
    print("INSTAGRAM REEL DATA EXTRACTOR")
    print("=" * 70)
    print("\nInstructions:")
    print("1. Open your Chrome with Instagram login")
    print("2. Go to: https://www.instagram.com/reels/audio/954419582949643")
    print("3. Click on reels one by one - copy their URLs")
    print("4. Come back here and select option to provide URLs")
    print("=" * 70)
    
    while True:
        print("\nOptions:")
        print("1. Add single reel URL")
        print("2. Add multiple URLs from file")
        print("3. Extract data from added URLs")
        print("4. Save to CSV and exit")
        print("\nChoice (1-4): ", end="")
        
        choice = input().strip()
        
        if choice == "1":
            url = input("Paste reel URL: ").strip()
            if "instagram.com" in url:
                data = extractor.extract_from_url(url)
                if data:
                    extractor.reels_data.append(data)
                    print(f"✓ Added! Total: {len(extractor.reels_data)} reels")
            else:
                print("Invalid URL")
        
        elif choice == "2":
            filename = input("Enter filename (default: reel_urls.txt): ").strip()
            if not filename:
                filename = "reel_urls.txt"
            
            try:
                with open(filename, 'r') as f:
                    urls = [line.strip() for line in f if line.strip()]
                
                print(f"Found {len(urls)} URLs, extracting data...")
                extractor.extract_batch(urls)
                print(f"✓ Total extracted: {len(extractor.reels_data)} reels")
            except FileNotFoundError:
                print(f"File not found: {filename}")
        
        elif choice == "3":
            if extractor.reels_data:
                print(f"\n✓ Current extracted reels: {len(extractor.reels_data)}")
                for i, reel in enumerate(extractor.reels_data, 1):
                    print(f"  {i}. {reel['url']}")
                    if reel['caption']:
                        print(f"     Caption: {reel['caption'][:60]}...")
                    print(f"     Profile: {reel['profile_url']}")
            else:
                print("No URLs added yet. Use option 1 or 2 first.")
        
        elif choice == "4":
            if extractor.reels_data:
                extractor.save_csv()
                print("\n" + "=" * 70)
                print(f"✓ SUCCESS! Saved {len(extractor.reels_data)} reels")
                print(f"File: instagram_reels_954419582949643.csv")
                print("=" * 70)
            else:
                print("No data to save")
            break
        
        else:
            print("Invalid choice")

if __name__ == "__main__":
    main()
