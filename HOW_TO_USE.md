# HOW TO USE - Step by Step

## Your Situation
- Chrome is already open with Instagram login
- You want to collect URLs from: https://www.instagram.com/reels/audio/954419582949643

## OPTION 1: Use Existing Chrome (Recommended)

### Step 1: Close Chrome Completely
```powershell
Get-Process chrome | Stop-Process -Force
```

### Step 2: Open Chrome WITH Debugging Port
Open PowerShell and run:
```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222
```

### Step 3: Log In & Navigate
1. Chrome opens
2. Log into Instagram
3. Go to: https://www.instagram.com/reels/audio/954419582949643
4. Let page fully load

### Step 4: Run the URL Collector
In a NEW PowerShell window (keep Chrome window open):
```powershell
cd "C:\Users\mmkb3\OneDrive\Desktop\insta"
python url_collector_direct.py
```

The script will:
- Connect to your Chrome instance
- Scroll through the audio page (500 scrolls)
- Extract all reel URLs
- Save them to `reel_urls.txt`

Takes 10-20 minutes depending on page load speed.

---

## OPTION 2: Let Selenium Open Chrome (If Option 1 doesn't work)

Run this in PowerShell:
```powershell
cd "C:\Users\mmkb3\OneDrive\Desktop\insta"
python url_collector.py
```

Chrome will open automatically.
When it opens, QUICKLY log in to Instagram (you have 8 seconds).
Script will then scroll and collect URLs.

---

## Step 5: Extract Data from Each Reel

After `reel_urls.txt` is created with URLs, run:
```powershell
python scraper_simple.py
```

This will:
- Read each URL from `reel_urls.txt`
- Extract: caption, profile, posted timestamp
- Save to CSV file: `instagram_reels_954419582949643.csv`

Takes 15-30 minutes depending on number of URLs.

---

## Files Generated
- `reel_urls.txt` - One reel URL per line
- `instagram_reels_954419582949643.csv` - Final data with columns:
  - url
  - caption
  - profile_url
  - posted_at

---

## Troubleshooting

### Error: "Cannot connect to chrome at 127.0.0.1:9222"
- Make sure Chrome is closed completely first
- Make sure you're using the correct Chrome path
- Check that debugging port isn't blocked: `netstat -ano | findstr 9222`

### Error: "invalid session id"
- Chrome crashed or closed unexpectedly
- Restart Chrome with debugging port and run script again

### Script is very slow
- This is normal! Instagram has many images/videos to load
- Scrolling takes time for page to render
- Just let it run

### URLs not being collected
- Make sure you're logged in to Instagram
- Make sure the page loaded completely
- Wait longer at the beginning

---

## When to Use What

Use `url_collector_direct.py` if:
- You want to reuse your existing Chrome login session
- You want more control and stability
- Chrome debugger port is available

Use `url_collector.py` if:
- `url_collector_direct.py` has issues
- You prefer automatic Chrome launch
- You have fresh Chrome login ready

