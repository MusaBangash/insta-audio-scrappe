#!/usr/bin/env python3
"""
Direct URL collector - uses your existing Chrome instance
Navigate to the Instagram audio page manually, then run this script
"""

import json
import time
import logging
import socket
from typing import Set
import requests

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def find_chrome_debugger_port() -> int:
    """Find Chrome debugging port"""
    try:
        response = requests.get('http://127.0.0.1:9222/json/version', timeout=2)
        if response.status_code == 200:
            return 9222
    except:
        pass
    
    # Try other common ports
    for port in [9223, 9224, 9225]:
        try:
            response = requests.get(f'http://127.0.0.1:{port}/json/version', timeout=2)
            if response.status_code == 200:
                return port
        except:
            pass
    
    return None

def send_chrome_command(method: str, params: dict = None, tab_id: str = None) -> dict:
    """Send command to Chrome via debugging protocol"""
    # Note: This requires Chrome to be launched with --remote-debugging-port=9222
    # For now, we'll just use Selenium which handles this internally
    pass

def main():
    """
    INSTRUCTIONS:
    1. Close all Chrome instances
    2. Open Chrome with debugging enabled:
       chrome.exe --remote-debugging-port=9222
    3. Log into Instagram
    4. Navigate to: https://www.instagram.com/reels/audio/954419582949643
    5. Run this script
    """
    
    logger.info("=" * 60)
    logger.info("INSTAGRAM REEL URL COLLECTOR")
    logger.info("=" * 60)
    logger.info("")
    logger.info("IMPORTANT: This script needs Chrome with debugging enabled")
    logger.info("")
    logger.info("SETUP INSTRUCTIONS:")
    logger.info("1. Close all Chrome windows completely")
    logger.info("2. Open PowerShell and run:")
    logger.info('   chrome.exe --remote-debugging-port=9222')
    logger.info("3. Log into Instagram when Chrome opens")
    logger.info("4. Navigate to: https://www.instagram.com/reels/audio/954419582949643")
    logger.info("5. Run this script")
    logger.info("")
    logger.info("Waiting for you to setup Chrome...")
    logger.info("")
    
    # Check if Chrome is ready
    for attempt in range(30):
        try:
            response = requests.get('http://127.0.0.1:9222/json/version', timeout=2)
            if response.status_code == 200:
                logger.info("✓ Chrome found!")
                logger.info(f"Chrome version: {response.json().get('Browser', 'Unknown')}")
                break
        except:
            if attempt < 29:
                logger.info(f"Waiting for Chrome ({30 - attempt} attempts left)...")
                time.sleep(2)
            else:
                logger.error("Chrome not found on port 9222")
                logger.error("Please make sure Chrome is running with: chrome.exe --remote-debugging-port=9222")
                return
    
    # Now use Selenium to connect
    logger.info("Connecting via Selenium...")
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        logger.info(f"✓ Connected to Chrome!")
        logger.info(f"Current URL: {driver.current_url}")
        
        # Check if we're on the audio page
        if "reels/audio" not in driver.current_url:
            logger.warning("Not on audio page. Navigating...")
            driver.get("https://www.instagram.com/reels/audio/954419582949643")
            time.sleep(5)
        
        logger.info("Starting URL collection...")
        
        found_urls: Set[str] = set()
        scroll_count = 0
        no_new_count = 0
        max_scrolls = 500
        
        while scroll_count < max_scrolls:
            # Extract URLs
            js_code = """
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
                    if ((url.includes('/reel/') || url.includes('/p/')) && url.includes('instagram.com')) {
                        urls.push(url);
                    }
                }
            }
            return urls;
            """
            
            try:
                result = driver.execute_script(js_code)
                if result:
                    new_urls = set(result) - found_urls
                    found_urls.update(result)
                    logger.info(f"[Scroll {scroll_count}] Found: {len(found_urls)}, New: {len(new_urls)}")
                    
                    if len(new_urls) == 0:
                        no_new_count += 1
                        if no_new_count >= 3:
                            logger.info("No new URLs in 3 scrolls - reached end")
                            break
                    else:
                        no_new_count = 0
                    
                    # Save progress
                    with open("reel_urls.txt", 'w') as f:
                        for url in sorted(found_urls):
                            f.write(url + '\n')
            
            except Exception as e:
                logger.warning(f"Error extracting URLs: {e}")
            
            # Scroll down
            driver.execute_script("window.scrollBy(0, window.innerHeight);")
            time.sleep(2)
            scroll_count += 1
        
        logger.info("")
        logger.info("=" * 60)
        logger.info(f"Collection complete!")
        logger.info(f"Total unique URLs found: {len(found_urls)}")
        logger.info(f"Saved to: reel_urls.txt")
        logger.info("=" * 60)
        
        # Save final results
        with open("reel_urls.txt", 'w') as f:
            for url in sorted(found_urls):
                f.write(url + '\n')
        
        logger.info("")
        logger.info("Next step: Run scraper_simple.py to extract data from each reel")
        logger.info("Command: python scraper_simple.py")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
