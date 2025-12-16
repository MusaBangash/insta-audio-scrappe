#!/usr/bin/env python3
"""
Collect all 736K reel URLs from Instagram audio page
Saves to reel_urls.txt (one URL per line)
Works with your existing Chrome instance
"""

import logging
from typing import Set
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

def collect_all_urls():
    """Collect all reel URLs by scrolling the audio page"""
    
    logger.info("=" * 70)
    logger.info("INSTAGRAM AUDIO REEL URL COLLECTOR")
    logger.info("=" * 70)
    logger.info("")
    logger.info("SETUP: Open Chrome FIRST with:")
    logger.info('  chrome.exe --remote-debugging-port=9222')
    logger.info("")
    logger.info("Then navigate to:")
    logger.info("  https://www.instagram.com/reels/audio/954419582949643")
    logger.info("")
    logger.info("Waiting for Chrome to be ready...")
    logger.info("")
    
    # Wait for Chrome debugging port
    for attempt in range(60):
        try:
            import requests
            response = requests.get('http://127.0.0.1:9222/json/version', timeout=2)
            if response.status_code == 200:
                logger.info("✓ Chrome found on port 9222!")
                break
        except:
            pass
        
        if attempt < 59:
            print(f"  Waiting... ({60 - attempt} attempts left)")
            time.sleep(1)
        else:
            logger.error("\n✗ Chrome not found!")
            logger.error("Make sure to run: chrome.exe --remote-debugging-port=9222")
            return set()
    
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    
    driver = None
    try:
        logger.info("Connecting to Chrome...")
        driver = webdriver.Chrome(options=chrome_options)
        
        current_url = driver.current_url
        logger.info(f"Current URL: {current_url}")
        
        # Navigate to audio page if not there
        if "reels/audio" not in current_url:
            logger.info("Navigating to audio page...")
            driver.get("https://www.instagram.com/reels/audio/954419582949643")
            time.sleep(8)
        
        logger.info("Page ready! Starting URL collection...")
        logger.info("This may take 30-60 minutes for all 736K videos")
        logger.info("Scrolling and collecting URLs...\n")
        
        found_urls: Set[str] = set()
        scroll_count = 0
        no_new_count = 0
        max_no_new = 5  # Stop after 5 scrolls with no new URLs
        
        # JavaScript to extract all reel URLs
        js_extract = """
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
        
        while True:
            try:
                # Extract URLs from current view
                result = driver.execute_script(js_extract)
                
                if result:
                    new_urls = set(result) - found_urls
                    found_urls.update(result)
                    
                    progress = f"[Scroll {scroll_count:4d}] Found: {len(found_urls):6d} total, {len(new_urls):5d} new"
                    logger.info(progress)
                    
                    if len(new_urls) == 0:
                        no_new_count += 1
                        if no_new_count >= max_no_new:
                            logger.info(f"\n✓ No new URLs in {max_no_new} scrolls - likely reached end")
                            break
                    else:
                        no_new_count = 0
                    
                    # Save progress every 50 scrolls
                    if scroll_count % 50 == 0:
                        with open("reel_urls.txt", 'w') as f:
                            for url in sorted(found_urls):
                                f.write(url + '\n')
                        logger.info(f"  (Saved progress to reel_urls.txt)")
                
                else:
                    logger.warning("No URLs found in current view")
                    no_new_count += 1
            
            except Exception as e:
                logger.warning(f"Error extracting: {e}")
                no_new_count += 1
            
            # Scroll down
            driver.execute_script("window.scrollBy(0, window.innerHeight * 2);")
            time.sleep(1.5)  # Wait for content to load
            scroll_count += 1
            
            # Safety limit
            if scroll_count > 2000:
                logger.info("Reached scroll limit (2000 scrolls)")
                break
        
        # Final save
        logger.info("")
        logger.info("=" * 70)
        logger.info(f"✓ COLLECTION COMPLETE!")
        logger.info(f"Total unique URLs found: {len(found_urls)}")
        logger.info(f"Total scrolls: {scroll_count}")
        logger.info("=" * 70)
        
        with open("reel_urls.txt", 'w') as f:
            for url in sorted(found_urls):
                f.write(url + '\n')
        
        logger.info(f"\n✓ Saved {len(found_urls)} URLs to reel_urls.txt")
        logger.info("")
        logger.info("NEXT STEPS:")
        logger.info("1. Run: python extract_reel_data.py")
        logger.info("2. Choose option 2 (Add multiple URLs from file)")
        logger.info("3. Enter filename: reel_urls.txt")
        logger.info(f"4. Script will extract caption, profile, date from all {len(found_urls)} reels")
        logger.info("")
        
        return found_urls
    
    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return set()
    
    finally:
        if driver:
            try:
                logger.info("\nClosing Chrome connection...")
                driver.quit()
            except:
                pass

if __name__ == "__main__":
    collect_all_urls()
