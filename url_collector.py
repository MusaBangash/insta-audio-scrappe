"""
URL Collector - Collect reel URLs from Instagram audio page
Saves URLs to reel_urls.txt, then you can use scraper_simple.py to extract data
"""

import logging
import time
from typing import Set
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('url_collector.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def collect_reel_urls(audio_url: str, output_file: str = "reel_urls.txt", max_scrolls: int = 500):
    """
    Collect reel URLs by scrolling through Instagram audio page
    Connects to your existing Chrome instance
    """
    logger.info(f"Connecting to your existing Chrome instance...")
    logger.info(f"Make sure you have {audio_url} open!")
    
    chrome_options = Options()
    # Connect to existing Chrome - no need to launch new one
    
    driver = None
    try:
        driver = webdriver.Chrome(options=chrome_options)
        
        # Navigate to audio page
        logger.info(f"Opening {audio_url}...")
        driver.get(audio_url)
        
        logger.info("Waiting for page to load...")
        time.sleep(8)
        
        logger.info("Starting to scroll and collect URLs...")
        
        found_urls: Set[str] = set()
        scroll_count = 0
        no_new_count = 0
        
        while scroll_count < max_scrolls:
            # Extract URLs using JavaScript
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
                    with open(output_file, 'w') as f:
                        for url in found_urls:
                            f.write(url + '\n')
            
            except Exception as e:
                logger.warning(f"Error extracting URLs: {e}")
            
            # Scroll down
            driver.execute_script("window.scrollBy(0, window.innerHeight);")
            time.sleep(2)
            scroll_count += 1
        
        logger.info(f"Collection complete! Found {len(found_urls)} unique URLs")
        logger.info(f"Saved to {output_file}")
        
        with open(output_file, 'w') as f:
            for url in found_urls:
                f.write(url + '\n')
        
        return found_urls
    
    except Exception as e:
        logger.error(f"Error: {e}")
        return set()
    
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass


if __name__ == "__main__":
    AUDIO_URL = "https://www.instagram.com/reels/audio/954419582949643"
    
    logger.info("="*70)
    logger.info("URL Collector for Instagram Audio Reels")
    logger.info("="*70)
    
    urls = collect_reel_urls(AUDIO_URL, output_file="reel_urls.txt", max_scrolls=500)
    
    logger.info("="*70)
    logger.info(f"Step 1 complete! Collected {len(urls)} URLs")
    logger.info("Step 2: Run 'python scraper_simple.py' to extract data from each reel")
    logger.info("="*70)
