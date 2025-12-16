// CORRECTED VERSION - Paste in Chrome console
// This collects ALL URLs while scrolling and saves them all

(async function() {
  console.log("=== Instagram Reel URL Collector ===");
  console.log("Starting collection...");
  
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
            console.log("✓ No new URLs in 5 scrolls - reached end!");
            break;
          }
        } else {
          no_new_count = 0;
        }
      }
      
      window.scrollBy(0, window.innerHeight * 2);
      scroll_count++;
      
      await new Promise(resolve => setTimeout(resolve, 1500));
      
    } catch (e) {
      console.error("Error:", e);
      no_new_count++;
    }
  }
  
  console.log("");
  console.log("=== COLLECTION COMPLETE ===");
  console.log(`Total URLs collected: ${found_urls.size}`);
  console.log("Downloading file...");
  
  // Convert set to array and sort
  const urls_array = Array.from(found_urls).sort();
  const csv_content = urls_array.join('\n');
  
  // Download file
  const blob = new Blob([csv_content], { type: 'text/plain' });
  const blob_url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = blob_url;
  link.download = 'reel_urls.txt';
  document.body.appendChild(link);
  link.click();
  window.URL.revokeObjectURL(blob_url);
  document.body.removeChild(link);
  
  console.log("✓ Downloaded: reel_urls.txt with " + urls_array.length + " URLs");
})();
