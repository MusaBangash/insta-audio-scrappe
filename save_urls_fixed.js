// FIXED VERSION - Paste this in Chrome console

(async function() {
  const found_urls = new Set();
  var links = document.querySelectorAll('a[href*="/reel/"], a[href*="/p/"]');
  for (var i = 0; i < links.length; i++) {
    var href = links[i].getAttribute('href');
    if (href) {
      var reel_url = href.split('?')[0];
      if (!reel_url.startsWith('http')) {
        reel_url = 'https://www.instagram.com' + reel_url;
      }
      reel_url = reel_url.replace(/\/$/, '');
      if ((reel_url.includes('/reel/') || reel_url.includes('/p/')) && reel_url.includes('instagram.com')) {
        found_urls.add(reel_url);
      }
    }
  }
  
  const urls_array = Array.from(found_urls).sort();
  console.log(`Total URLs: ${urls_array.length}`);
  
  const csv_content = urls_array.join('\n');
  const blob = new Blob([csv_content], { type: 'text/plain' });
  const blob_url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = blob_url;
  link.download = 'reel_urls.txt';
  document.body.appendChild(link);
  link.click();
  window.URL.revokeObjectURL(blob_url);
  document.body.removeChild(link);
  
  console.log("✓ Downloaded!");
})();
