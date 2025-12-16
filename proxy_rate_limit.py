"""
Proxy rotation and rate limiting for Instagram scraper
"""

import random
import time
import logging
from typing import List, Optional, Dict
from datetime import datetime, timedelta
from collections import deque
import requests

logger = logging.getLogger(__name__)


class ProxyRotator:
    """Manages proxy rotation for requests"""
    
    # Free proxy lists - these are public services
    FREE_PROXY_SOURCES = [
        "https://www.freeproxylists.net/",
        "https://www.proxy-list.download/api/v1/get?type=http",
    ]
    
    def __init__(self, proxies_list: List[str] = None):
        """
        Initialize proxy rotator
        
        Args:
            proxies_list: List of proxy URLs in format 'http://ip:port' or 'socks5://ip:port'
        """
        self.proxies = proxies_list or []
        self.current_index = 0
        self.failed_proxies = set()
        
        if self.proxies:
            logger.info(f"Initialized with {len(self.proxies)} proxies")
        else:
            logger.info("No proxies provided - will make direct requests")
    
    def add_proxy(self, proxy: str):
        """Add a proxy to rotation"""
        if proxy not in self.proxies and proxy not in self.failed_proxies:
            self.proxies.append(proxy)
    
    def add_proxies(self, proxies: List[str]):
        """Add multiple proxies"""
        for proxy in proxies:
            self.add_proxy(proxy)
    
    def get_next_proxy(self) -> Optional[Dict]:
        """Get next proxy for rotation"""
        if not self.proxies:
            return None
        
        # Skip failed proxies
        attempts = 0
        while attempts < len(self.proxies):
            proxy = self.proxies[self.current_index % len(self.proxies)]
            self.current_index += 1
            
            if proxy not in self.failed_proxies:
                return {"http": proxy, "https": proxy}
            
            attempts += 1
        
        # All proxies failed, reset and try again
        logger.warning("All proxies failed, resetting rotation")
        self.failed_proxies.clear()
        return {"http": self.proxies[0], "https": self.proxies[0]}
    
    def mark_proxy_failed(self, proxy_dict: Optional[Dict]):
        """Mark a proxy as failed"""
        if proxy_dict and "http" in proxy_dict:
            self.failed_proxies.add(proxy_dict["http"])
            logger.warning(f"Marked proxy as failed: {proxy_dict['http']}")
    
    def get_random_proxy(self) -> Optional[Dict]:
        """Get random proxy from available list"""
        if not self.proxies:
            return None
        
        proxy = random.choice(self.proxies)
        return {"http": proxy, "https": proxy}


class RateLimiter:
    """Rate limiting to avoid Instagram blocks"""
    
    def __init__(self, requests_per_minute: int = 30, requests_per_hour: int = 500):
        """
        Initialize rate limiter
        
        Args:
            requests_per_minute: Max requests per minute
            requests_per_hour: Max requests per hour
        """
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        
        self.minute_window = deque(maxlen=requests_per_minute)
        self.hour_window = deque(maxlen=requests_per_hour)
        
        self.base_delay = 60 / requests_per_minute  # Seconds between requests
    
    def wait_if_needed(self):
        """Check rate limits and wait if necessary"""
        now = datetime.now()
        
        # Clean old entries
        minute_ago = now - timedelta(minutes=1)
        hour_ago = now - timedelta(hours=1)
        
        while self.minute_window and self.minute_window[0] < minute_ago:
            self.minute_window.popleft()
        
        while self.hour_window and self.hour_window[0] < hour_ago:
            self.hour_window.popleft()
        
        # Check minute limit
        if len(self.minute_window) >= self.requests_per_minute:
            wait_time = (self.minute_window[0] - minute_ago).total_seconds() + 1
            logger.warning(f"Minute limit reached, waiting {wait_time:.1f}s")
            time.sleep(wait_time)
            return
        
        # Check hour limit
        if len(self.hour_window) >= self.requests_per_hour:
            wait_time = (self.hour_window[0] - hour_ago).total_seconds() + 1
            logger.warning(f"Hour limit reached, waiting {wait_time:.1f}s")
            time.sleep(wait_time)
            return
        
        # Add random jitter to delay
        jitter = random.uniform(0.5, 1.5)
        delay = self.base_delay * jitter
        
        time.sleep(delay)
    
    def log_request(self):
        """Log a request for rate limiting"""
        now = datetime.now()
        self.minute_window.append(now)
        self.hour_window.append(now)
    
    def get_stats(self) -> Dict:
        """Get rate limiting statistics"""
        return {
            'requests_this_minute': len(self.minute_window),
            'max_per_minute': self.requests_per_minute,
            'requests_this_hour': len(self.hour_window),
            'max_per_hour': self.requests_per_hour
        }


class SmartRequester:
    """Combines proxy rotation and rate limiting"""
    
    def __init__(self, proxies: List[str] = None, requests_per_minute: int = 20):
        self.proxy_rotator = ProxyRotator(proxies)
        self.rate_limiter = RateLimiter(requests_per_minute=requests_per_minute)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': self._get_random_user_agent(),
        })
    
    def _get_random_user_agent(self) -> str:
        """Get random user agent"""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        ]
        return random.choice(user_agents)
    
    def get(self, url: str, timeout: int = 10, **kwargs) -> Optional[requests.Response]:
        """Make GET request with rate limiting and proxy rotation"""
        try:
            self.rate_limiter.wait_if_needed()
            
            proxy = self.proxy_rotator.get_next_proxy()
            
            response = self.session.get(
                url,
                proxies=proxy,
                timeout=timeout,
                **kwargs
            )
            
            self.rate_limiter.log_request()
            
            if response.status_code == 429:
                logger.warning(f"Rate limited (429), waiting before retry")
                time.sleep(60)
            
            return response
        
        except requests.exceptions.ProxyError as e:
            logger.warning(f"Proxy error: {e}")
            self.proxy_rotator.mark_proxy_failed(proxy)
            return None
        except Exception as e:
            logger.error(f"Request error: {e}")
            return None
    
    def close(self):
        """Close session"""
        self.session.close()
