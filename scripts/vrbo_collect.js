// Paste into a VRBO search results page (Chrome). Collects cards across pages into window.__vr,
// then window.__D holds compact '^'-separated rows: id^loc^name^typeLine^pool(P/S/'')^rating^reviews^total6n(!=fees not incl)^img
window.__vr = window.__vr || {};
window.__grab = function (tag) {
  for (const c of document.querySelectorAll('[data-stid="lodging-card-responsive"]')) {
    const id = (c.querySelector('a')?.getAttribute('href') || '').split('?')[0].replace(/\D/g, '');
    if (!id) continue;
    const t = c.innerText.split('\n').map(s => s.trim()).filter(Boolean)
      .filter(s => !/^(Photo gallery|Image of|More information|The current price|The previous price|Pay \$0|Fully refundable|•)/.test(s));
    window.__vr[tag + id] = { id, tag, t: t.join('|'), img: (c.querySelector('img')?.src || '').split('?')[0] };
  }
};
window.__pages = async function (tag, maxPages = 8) {
  const sc = document.querySelector('.scrollable-result-section'); const log = [];
  for (let p = 0; p < maxPages; p++) {
    for (let k = 0; k < 6; k++) { __grab(tag); sc.scrollTop += 1500; await new Promise(r => setTimeout(r, 600)); }
    __grab(tag);
    const nb = [...sc.querySelectorAll('button')].find(b => (b.getAttribute('aria-label') || b.innerText).trim() === 'Next page');
    log.push(Object.keys(__vr).filter(k => k.startsWith(tag)).length + (nb ? (nb.disabled ? 'D' : 'N') : 'X'));
    if (!nb || nb.disabled) break;
    nb.click(); await new Promise(r => setTimeout(r, 3500)); sc.scrollTop = 0;
  }
  return log.join(',');
};
window.__parse = function (v) {
  const s = v.t.replace(/ for 6 nights/g, '/6n'); const t = s.split('|');
  const kl = t.findIndex(x => / · \d+ bedrooms?| · Studio/.test(x));
  const name = t[kl - 1] || ''; const loc = kl >= 2 ? t[kl - 2] : '';
  const pool = /Private pool/.test(s) ? 'P' : /pool/i.test(s) ? 'S' : '';
  const rt = (s.match(/\|(\d+(?:\.\d)?)\|(?:[\d.]+ out of 10\|)?(?:Exceptional|Wonderful|Excellent|Very good|Good|Okay)/) || [])[1] || '';
  const rv = ((s.match(/(\d+) (?:external )?reviews?/) || [])[1]) || '';
  const tot = (s.match(/\$([\d,]+)\/6n/) || [])[1] || (s.match(/\$([\d,]+) total/) || [])[1] || '';
  const afi = /All fees included/.test(s) ? '' : '!';
  const img = v.img.replace('https://media.vrbo.com/lodging/', 'M/').replace('https://images.trvl-media.com/lodging/', 'T/');
  return [v.tag + v.id, loc, name, t[kl] || '', pool, rt, rv, tot.replace(/,/g, '') + afi, img].join('^');
};

// v2 parser: handles names containing '|' and badge lines
window.__parse2 = function (v) {
  const s = v.t.replace(/ /g, ' ').replace(/ for 6 nights/g, '/6n'); let t = s.split('|');
  t = t.filter(x => !/^(Premier Host|Loved by Guests|VIP Access)$/.test(x));
  const kl = t.findIndex(x => /^(House|Apartment|Villa|Condo|Cottage|Townhome|Estate|Cabin|Guesthouse|Bungalow|Chalet|Hotel|Bed & breakfast|Private vacation home|Condo resort) · /.test(x));
  const locRe = /walk to the beach|drive to the beach|from San Juan|^Within |center$|^On the beach$/;
  const hasLoc = locRe.test(t[0]);
  const name = t.slice(hasLoc ? 1 : 0, kl).join(' | '); const loc = hasLoc ? t[0] : '';
  const pool = /Private pool/.test(s) ? 'P' : /pool/i.test(s) ? 'S' : '';
  const rt = (s.match(/\|(\d+(?:\.\d)?)\|[\d.]+ out of 10/) || [])[1] || '';
  const rv = ((s.match(/(\d+) (?:external )?reviews?/) || [])[1]) || '';
  const tot = (s.match(/\$([\d,]+)\/6n/) || [])[1] || '';
  const st = tot ? '' : /sold out/.test(s) ? 'SOLD' : /Check-in not allowed/.test(s) ? 'NOCHK' : (s.match(/Max of \d+ adults/) || ['NOPRICE'])[0];
  const img = v.img.replace('https://media.vrbo.com/lodging/', 'M/');
  return [v.tag + v.id, loc, name, kl >= 0 ? t[kl] : '', pool, rt, rv, tot.replace(/,/g, '') || st, img].join('^');
};
window.__show = function (rows) { const a = document.createElement('article'); const p = document.createElement('pre'); p.textContent = rows.join('\n'); a.appendChild(p); document.body.innerHTML = ''; document.body.appendChild(a); return rows.length; };
