#!/usr/bin/env python3
"""
Manual URL Collection - You scroll in Chrome, script collects from network
OR provide URLs manually
"""

import os

def manual_collection():
    """Get URLs from user manually"""
    
    print("\n" + "=" * 60)
    print("MANUAL URL COLLECTION")
    print("=" * 60)
    print("\nOptions:")
    print("1. Paste reel URLs here (one per line, press Enter twice when done)")
    print("2. Load from existing file")
    print("3. Use example URLs for testing")
    print("\nWhat would you like to do? (1/2/3): ", end="")
    
    choice = input().strip()
    
    urls = []
    
    if choice == "1":
        print("\nPaste your reel URLs here (press Enter twice when done):")
        print("Example: https://www.instagram.com/reel/ABCDEF123/")
        print()
        
        while True:
            url = input().strip()
            if not url:
                break
            if "instagram.com" in url and ("reel" in url or "/p/" in url):
                urls.append(url)
                print(f"✓ Added: {url}")
            elif url:
                print("Invalid URL. Must contain instagram.com and /reel/ or /p/")
        
        if urls:
            with open("reel_urls.txt", 'w') as f:
                for url in urls:
                    f.write(url + '\n')
            print(f"\n✓ Saved {len(urls)} URLs to reel_urls.txt")
    
    elif choice == "2":
        file = input("Enter filename (default: reel_urls.txt): ").strip()
        if not file:
            file = "reel_urls.txt"
        
        if os.path.exists(file):
            with open(file, 'r') as f:
                urls = [line.strip() for line in f if line.strip()]
            print(f"✓ Loaded {len(urls)} URLs from {file}")
        else:
            print(f"File not found: {file}")
            return
    
    elif choice == "3":
        # Example URLs for testing
        urls = [
            "https://www.instagram.com/reel/ABCabc123def/",
            "https://www.instagram.com/reel/DEFdef456ghi/",
            "https://www.instagram.com/reel/GHIghi789jkl/",
        ]
        with open("reel_urls.txt", 'w') as f:
            for url in urls:
                f.write(url + '\n')
        print(f"✓ Created example file with {len(urls)} test URLs")
    
    else:
        print("Invalid choice")
        return
    
    if urls:
        print("\n" + "=" * 60)
        print("NEXT STEP:")
        print("=" * 60)
        print("\nRun: python scraper_simple.py")
        print(f"\nThis will extract data from {len(urls)} reels:")
        print("- Caption")
        print("- Profile URL")
        print("- Posted timestamp")
        print("\nOutput will be saved to: instagram_reels_954419582949643.csv")
        print("=" * 60)

if __name__ == "__main__":
    manual_collection()
