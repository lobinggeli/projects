// Booking.com results page → card text + each hotel's own Booking link (18.12.2026).
// In the Chrome tab on a Booking search, run this file with javascript_tool: the page is replaced by the cards' text,
// each card followed by its hotel link (https://www.booking.com/hotel/…, no query string).
// Read it with get_page_text and save it as data/booking/<date>_<what>.txt; ce_hotels.parse_booking reads the link
// into card['url'] and the page then links « Booking ↗ » to the hotel's own page with the stay's dates.
(() => {
  const cards = [...document.querySelectorAll('[data-testid="property-card"]')];
  const out = cards.map(c => {
    const a = c.querySelector('a[data-testid="title-link"]') || c.querySelector('a[href*="/hotel/"]');
    const url = a ? a.href.split(/[?#]/)[0].replace(/\.[a-z]{2}(-[a-z]{2})?\.html$/, '.html') : '';
    return c.innerText.trim() + (url ? '\n' + url : '');
  });
  document.body.innerHTML = '<pre id="dump"></pre>';
  document.getElementById('dump').textContent = out.join('\n\n');
  return cards.length + ' cards';
})();
