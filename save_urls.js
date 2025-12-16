// RIGHT-CLICK in Chrome console and select "Copy object" or "Copy as CSV"
// Then paste the URLs into a file

// OR use this simpler version to just save what you have:

(async function() {
  console.log("Saving all collected URLs...");
  
  // Get all reel/p links currently visible
  const found_urls = new Set();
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
        found_urls.add(url);
      }
    }
  }
  
  const urls_array = Array.from(found_urls).sort();
  console.log(`Total URLs: ${urls_array.length}`);
  console.log("URLs saved! Downloading...");
  
  const csv_content = urls_array.join('\n');
  const blob = new Blob([csv_content], { type: 'text/plain' });
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'reel_urls.txt';
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
  
  console.log("✓ Downloaded!");
})();
