# Instagram Audio Track Reel Scraper

Collects all Reels using a specific audio track and exports to CSV.

## Features
- Scrapes ~7000+ Reels from a single audio track
- Deduplicates posts automatically
- Resumable (saves progress incrementally)
- Rate-limiting built-in
- Exports clean CSV with: URL, Caption, Profile Link, Posted Date

## CSV Output Format

The final CSV contains these columns:
1. **url** - Full Instagram Reel URL (https://www.instagram.com/p/...)
2. **caption** - The Reel's caption text
3. **profile_url** - Link to the creator's profile
4. **posted_at** - Date and time the Reel was created (ISO format)

Example:
```
url,caption,profile_url,posted_at
https://www.instagram.com/p/ABC123/,Great song!,https://www.instagram.com/username/,2024-12-10T14:30:00+00:00
```

## Setup

### Prerequisites
- Python 3.8+
- Chrome/Chromium browser (for Selenium version)

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# If using Selenium version, also download ChromeDriver
# From: https://chromedriver.chromium.org/
```

## Usage

### Option 1: Using instagrapi (Recommended - Faster)
```bash
python scraper.py
```

### Option 2: Using Selenium (More Reliable)
```bash
python scraper_selenium.py
```

## Notes
- Instagram actively prevents scraping. Use reasonable rate limits.
- Recommend 1-2 second delays between requests
- Script saves progress incrementally, so it can be resumed if interrupted
- Consider using a VPN or proxy if you encounter rate limiting
- For best results, provide Instagram credentials (optional but recommended)

## Output Files
- `audio_954419582949643_reels.csv` - Final deduplicated CSV export
- `audio_954419582949643_data.json` - Raw data and progress tracking
- `scraper.log` or `scraper_selenium.log` - Detailed logs

## Troubleshooting

### Rate Limited
- Increase the delay between requests
- Use a VPN or rotating proxy service
- Consider spreading scrapes over multiple days

### Missing ChromeDriver
- Download from https://chromedriver.chromium.org/
- Place in PATH or same directory as script

### No Posts Found
- Audio track may be new or have few associated reels
- Try with Instagram credentials for better access
- Check if URL is correct
