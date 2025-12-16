// PASTE THIS IN CHROME CONSOLE (F12) TO COLLECT URLS
// Keep Chrome open on: https://www.instagram.com/reels/audio/954419582949643

(async function() {
  console.log("=== Instagram Reel URL Collector ===");
  console.log("Starting... This will take several minutes");
  
  const found_urls = new Set();
  let scroll_count = 0;
  let no_new_count = 0;
  
  const js_extract = `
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
  `;
  
  while (scroll_count < 2000) {
    try {
      const result = eval(js_extract);
      
      if (result && result.length > 0) {
        const new_urls = result.filter(url => !found_urls.has(url));
        result.forEach(url => found_urls.add(url));
        
        console.log(`[Scroll ${scroll_count}] Found: ${found_urls.size} total, ${new_urls.length} new`);
        
        if (new_urls.length === 0) {
          no_new_count++;
          if (no_new_count >= 5) {
            console.log("No new URLs in 5 scrolls - reached end!");
            break;
          }
        } else {
          no_new_count = 0;
        }
      }
      
      // Scroll down
      window.scrollBy(0, window.innerHeight * 2);
      scroll_count++;
      
      // Wait for content to load
      await new Promise(resolve => setTimeout(resolve, 1500));
      
    } catch (e) {
      console.error("Error:", e);
      no_new_count++;
    }
  }
  
  // Save to file
  console.log("");
  console.log("=== COLLECTION COMPLETE ===");
  console.log(`Total URLs: ${found_urls.size}`);
  console.log("Creating file...");
  
  // Create CSV content
  const urls_array = Array.from(found_urls).sort();
  const csv_content = urls_array.join('\n');
  
  // Download file
  const blob = new Blob([csv_content], { type: 'text/plain' });
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'reel_urls.txt';
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
  
  console.log("✓ Downloaded: reel_urls.txt");
  console.log("");
  console.log("NEXT STEPS:");
  console.log("1. Check your Downloads folder for reel_urls.txt");
  console.log("2. Move reel_urls.txt to: C:\\Users\\mmkb3\\OneDrive\\Desktop\\insta\\");
  console.log("3. Run: python extract_reel_data.py");
  console.log("4. Choose option 2 (load from file)");
  console.log("5. Enter: reel_urls.txt");
  
})();
