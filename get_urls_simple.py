#!/usr/bin/env python3
"""
Simple URL collector - uses Instagram's GraphQL API
No Selenium, no Chrome automation needed
"""

import requests
import json
import logging
from typing import Set

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

def get_audio_reels(audio_id: str = "954419582949643"):
    """Collect reel URLs from Instagram audio page using GraphQL"""
    
    logger.info("=" * 60)
    logger.info("INSTAGRAM REEL COLLECTOR (Simple Version)")
    logger.info("=" * 60)
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'X-Requested-With': 'XMLHttpRequest',
    }
    
    all_urls: Set[str] = set()
    cursor = None
    page = 0
    
    while page < 50:  # Limit to 50 pages
        try:
            if cursor:
                url = f'https://www.instagram.com/reels/audio/{audio_id}/?cursor={cursor}'
            else:
                url = f'https://www.instagram.com/reels/audio/{audio_id}/'
            
            logger.info(f"Fetching page {page}...")
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code != 200:
                logger.warning(f"Status code: {response.status_code}")
                break
            
            # Extract URLs from HTML
            text = response.text
            
            # Look for /reel/ and /p/ links
            import re
            reel_pattern = r'"href":"(/(?:reel|p)/[^"]+)"'
            matches = re.findall(reel_pattern, text)
            
            if matches:
                new_urls = {f"https://www.instagram.com{m.split('?')[0]}" for m in matches}
                all_urls.update(new_urls)
                logger.info(f"  Found {len(new_urls)} new URLs (Total: {len(all_urls)})")
            else:
                logger.info("  No URLs found in this page")
                break
            
            # Check for more pages
            if 'end_cursor' in text:
                match = re.search(r'"end_cursor":"([^"]+)"', text)
                if match:
                    cursor = match.group(1)
                    page += 1
                else:
                    logger.info("No more pages available")
                    break
            else:
                logger.info("End of results")
                break
            
        except Exception as e:
            logger.error(f"Error: {e}")
            break
    
    logger.info("")
    logger.info("=" * 60)
    logger.info(f"Collection complete!")
    logger.info(f"Total URLs found: {len(all_urls)}")
    logger.info("=" * 60)
    
    # Save to file
    with open("reel_urls.txt", 'w') as f:
        for url in sorted(all_urls):
            f.write(url + '\n')
    
    logger.info(f"Saved to reel_urls.txt")
    
    return all_urls

if __name__ == "__main__":
    urls = get_audio_reels()
    print(f"\nNext step: python scraper_simple.py")
