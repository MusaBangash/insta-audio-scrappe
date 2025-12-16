#!/usr/bin/env python3
"""
Collect all reel URLs - Direct Selenium approach
No debugging port needed - works with regular Chrome
"""

import logging
from typing import Set
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

def collect_all_urls():
    """Collect all reel URLs by scrolling the audio page"""
    
    logger.info("=" * 70)
    logger.info("INSTAGRAM AUDIO REEL URL COLLECTOR")
    logger.info("=" * 70)
    
    chrome_options = Options()
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    driver = None
    try:
        logger.info("Opening Chrome and navigating to audio page...")
        logger.info("If Chrome asks to log in, please do so within 30 seconds")
        logger.info("")
        
        driver = webdriver.Chrome(options=chrome_options)
        
        # Navigate to audio page
        audio_url = "https://www.instagram.com/reels/audio/954419582949643"
        driver.get(audio_url)
        
        # Wait for page to load - user might need to login
        logger.info("Waiting 30 seconds for page to load (login if needed)...")
        time.sleep(30)
        
        logger.info("Page ready! Starting URL collection...")
        logger.info("Scrolling and collecting URLs...\n")
        
        found_urls: Set[str] = set()
        scroll_count = 0
        no_new_count = 0
        max_no_new = 5
        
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
                        logger.info(f"  (Saved {len(found_urls)} URLs to reel_urls.txt)")
                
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
                logger.info("Closing Chrome...")
                driver.quit()
            except:
                pass

if __name__ == "__main__":
    collect_all_urls()
