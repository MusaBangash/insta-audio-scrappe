"""
Database layer for Instagram scraper - SQLite with resume capability
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class InstagramDB:
    """SQLite database for storing scrape progress and reel data"""
    
    def __init__(self, db_path: str = "instagram_data.db"):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Reels table (primary key = shortcode to ensure uniqueness)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reels (
                shortcode TEXT PRIMARY KEY,
                url TEXT UNIQUE NOT NULL,
                caption TEXT,
                profile_url TEXT,
                posted_at TEXT,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'pending'
            )
        """)
        
        # Scrape progress tracking
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scrape_progress (
                id INTEGER PRIMARY KEY,
                audio_id TEXT UNIQUE,
                total_found INTEGER DEFAULT 0,
                total_processed INTEGER DEFAULT 0,
                last_scroll_position INTEGER DEFAULT 0,
                last_reel_url TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'in_progress'
            )
        """)
        
        # Validation errors
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS validation_errors (
                id INTEGER PRIMARY KEY,
                shortcode TEXT,
                reel_url TEXT,
                error_type TEXT,
                error_message TEXT,
                found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(shortcode) REFERENCES reels(shortcode)
            )
        """)
        
        # Request logs for rate limiting
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS request_log (
                id INTEGER PRIMARY KEY,
                url TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status_code INTEGER,
                response_time REAL,
                proxy_used TEXT
            )
        """)
        
        conn.commit()
        conn.close()
        logger.info(f"Database initialized: {self.db_path}")
    
    def add_reel(self, shortcode: str, url: str, caption: str, 
                 profile_url: str, posted_at: str) -> bool:
        """Add or update a reel (upsert by shortcode)"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO reels 
                (shortcode, url, caption, profile_url, posted_at, status)
                VALUES (?, ?, ?, ?, ?, 'complete')
            """, (shortcode, url, caption, profile_url, posted_at))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error adding reel {shortcode}: {e}")
            return False
    
    def get_reel(self, shortcode: str) -> Optional[Dict]:
        """Get a reel by shortcode"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM reels WHERE shortcode = ?", (shortcode,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'shortcode': row[0],
                    'url': row[1],
                    'caption': row[2],
                    'profile_url': row[3],
                    'posted_at': row[4],
                    'scraped_at': row[5],
                    'status': row[6]
                }
            return None
        except Exception as e:
            logger.error(f"Error getting reel {shortcode}: {e}")
            return None
    
    def get_all_reels(self) -> List[Dict]:
        """Get all reels"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM reels WHERE status = 'complete' ORDER BY scraped_at DESC")
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'shortcode': row[0],
                    'url': row[1],
                    'caption': row[2],
                    'profile_url': row[3],
                    'posted_at': row[4],
                    'scraped_at': row[5],
                    'status': row[6]
                }
                for row in rows
            ]
        except Exception as e:
            logger.error(f"Error getting all reels: {e}")
            return []
    
    def get_reel_count(self) -> int:
        """Get count of scraped reels"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM reels WHERE status = 'complete'")
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except:
            return 0
    
    def reel_exists(self, shortcode: str) -> bool:
        """Check if reel exists"""
        return self.get_reel(shortcode) is not None
    
    def get_reel_urls(self) -> set:
        """Get all reel URLs as set for deduplication"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT url FROM reels")
            urls = {row[0] for row in cursor.fetchall()}
            conn.close()
            return urls
        except:
            return set()
    
    def save_progress(self, audio_id: str, total_found: int, total_processed: int,
                      last_scroll_position: int = 0, last_reel_url: str = None):
        """Save scrape progress"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO scrape_progress
                (audio_id, total_found, total_processed, last_scroll_position, last_reel_url, last_updated)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (audio_id, total_found, total_processed, last_scroll_position, last_reel_url))
            
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Error saving progress: {e}")
    
    def get_progress(self, audio_id: str) -> Optional[Dict]:
        """Get scrape progress"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM scrape_progress WHERE audio_id = ?", (audio_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'audio_id': row[1],
                    'total_found': row[2],
                    'total_processed': row[3],
                    'last_scroll_position': row[4],
                    'last_reel_url': row[5],
                    'last_updated': row[6],
                    'status': row[7]
                }
            return None
        except Exception as e:
            logger.error(f"Error getting progress: {e}")
            return None
    
    def add_validation_error(self, shortcode: str, url: str, error_type: str, message: str):
        """Log validation error"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO validation_errors (shortcode, reel_url, error_type, error_message)
                VALUES (?, ?, ?, ?)
            """, (shortcode, url, error_type, message))
            
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Error logging validation error: {e}")
    
    def get_validation_errors(self) -> List[Dict]:
        """Get all validation errors"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM validation_errors ORDER BY found_at DESC")
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'shortcode': row[1],
                    'url': row[2],
                    'error_type': row[3],
                    'error_message': row[4],
                    'found_at': row[5]
                }
                for row in rows
            ]
        except:
            return []
    
    def log_request(self, url: str, status_code: int, response_time: float, proxy: str = None):
        """Log HTTP request for rate limiting tracking"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO request_log (url, status_code, response_time, proxy_used)
                VALUES (?, ?, ?, ?)
            """, (url, status_code, response_time, proxy))
            
            conn.commit()
            conn.close()
        except Exception as e:
            logger.debug(f"Error logging request: {e}")
    
    def export_to_csv(self, output_file: str = "instagram_reels.csv"):
        """Export all reels to CSV"""
        import csv
        
        try:
            reels = self.get_all_reels()
            
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=['url', 'caption', 'profile_url', 'posted_at'])
                writer.writeheader()
                
                for reel in reels:
                    writer.writerow({
                        'url': reel['url'],
                        'caption': reel['caption'],
                        'profile_url': reel['profile_url'],
                        'posted_at': reel['posted_at']
                    })
            
            logger.info(f"Exported {len(reels)} reels to {output_file}")
            return True
        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            return False
    
    def get_stats(self) -> Dict:
        """Get database statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM reels")
            total_reels = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM request_log")
            total_requests = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM validation_errors")
            total_errors = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'total_reels': total_reels,
                'total_requests': total_requests,
                'total_errors': total_errors
            }
        except:
            return {'total_reels': 0, 'total_requests': 0, 'total_errors': 0}
