import requests
import json
import re

url = "https://www.instagram.com/reels/audio/954419582949643"
response = requests.get(url, headers={
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
})

html = response.text
print(f"Page size: {len(html)} bytes")

# Look for key data indicators
print("\n--- Checking for data indicators ---")
if 'window.__additionalDataLoaded' in html:
    print("✓ Found __additionalDataLoaded")
if 'window.__initialData' in html:
    print("✓ Found __initialData")
if '"__typename":"AudioSong"' in html:
    print("✓ Found AudioSong")
    idx = html.find('"__typename":"AudioSong"')
    print(f"Context: {html[max(0, idx-200):idx+500]}")

# Check for edges/reels data
if '"edges"' in html:
    print("✓ Found 'edges' (pagination data)")
if '"node"' in html:
    print("✓ Found 'node' (content data)")

# Look for sharedData
if '__sharedData' in html:
    print("✓ Found __sharedData")
    start = html.find('window.__sharedData = ') + len('window.__sharedData = ')
    end = html.find(';</script>', start)
    if start > 0 and end > 0:
        try:
            data = json.loads(html[start:end])
            print(f"  Keys in sharedData: {list(data.keys())}")
        except Exception as e:
            print(f"  Error parsing: {e}")

# Check for application/json scripts
scripts = re.findall(r'<script type="application/json"[^>]*id="([^"]*)"', html)
print(f"\nFound {len(scripts)} application/json scripts with IDs: {scripts[:5]}")

# Look for specific patterns
patterns_to_check = [
    (r'"reel_count":(\d+)', 'Reel count'),
    (r'"id":"(\d+)".*?"__typename":"AudioSong"', 'Audio ID'),
    (r'href="(/p/[^"]+)"', 'Post links'),
    (r'href="(/reel/[^"]+)"', 'Reel links'),
]

for pattern, desc in patterns_to_check:
    match = re.search(pattern, html)
    if match:
        print(f"✓ Found {desc}: {match.group(1)[:100]}")
