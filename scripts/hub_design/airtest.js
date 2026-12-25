// Airship cards: does every message fit, and does nothing stick out over the frame? airTest() on Home_AirshipPosters, airHome() on the home boards.
const LINES_ = [...[['Verdantglade', 'XVIII'], ['Cinder Ridge', 'XVIII'], ['Aqualis', 'XVIII'], ['Loong Haven', 'XVIII'], ['Aethyris', 'XVIII'], ['Harpadia', 'XVIII'], ['Ignis', 'XVIII'], ['Aeperis', 'XVIII']].map(([a, b]) => ['Push to', a + ' ' + b, '100 regions to clear']),
  ...['Apprentice', 'Elite', 'Expert', 'Champion', 'Master', 'Paragon', 'Ethereal'].map(r => ['Promote to', r + ' III', 'First thing today']),
  ...['Elite Era', 'Champion Era', 'Ethereal I Era', 'Season Shop'].map(e => [e, 'opens tomorrow', 'Sell your spare shards']), ['Elite Era', 'opens in 3 days', 'Save your Mop-up tools'],
  ...['Battle Pass', '7-Day Quest', 'Lucky Scratch', 'Lucky Bingo', 'Sign-in', 'Puzzle Game'].flatMap(e => [[e, 'ends at 07:00', 'Use your Scratch Cards'], [e, 'starts today', 'Claim what is free']]),
  ['Starfrost Fete', 'until 28 December', '5 quests a day'], ['New boss in', 'the Crucible', 'From 26 December'], ...['Cinder Ridge', 'Loong Haven', 'Aethyris'].map(e => [e, 'opens tomorrow', 'Sell or scrap old gear']), ['Get ready for', 'Champion III', 'Reach level 100']];
function airTest() {
  const c = document.querySelector('.card'), [a, b] = c.querySelectorAll('h2 span'), st = c.querySelector('.st'), bad = []; let max = 0, maxS = 0;
  const w = el => { const r = document.createRange(); r.selectNodeContents(el); const k = c.getBoundingClientRect().width / 430; return r.getBoundingClientRect().width / k; };
  for (const [x, y, z] of LINES_) { a.textContent = x; b.textContent = y; st.textContent = z; const h = Math.max(w(a), w(b)), s = w(st); max = Math.max(max, h); maxS = Math.max(maxS, s); if (h > 392 || s > 394) bad.push([x, y, z, h | 0, s | 0]); }
  return { checked: LINES_.length, widest: max | 0, widestStrip: maxS | 0, bad };
}
async function airHome() {
  const s = document.querySelector('.scr'), cards = [...s.querySelectorAll('.card')], an = cards.map(c => c.getAnimations()[0]), bad = [];
  an.forEach(a => a.pause());
  for (let t = 21000; t < 42000; t += 100) { an.forEach(a => a.currentTime = t); const v = cards.map(c => +getComputedStyle(c).opacity); if (Math.max(...v) < .999) bad.push(['gap', t, ...v]); }
  an.forEach(a => a.play());
  return { cards: cards.map(c => c.innerText.replace(/\n/g, ' | ')), iso: getComputedStyle(s).isolation, gaps: bad.length, first: bad[0], broken: [...document.images].filter(i => !i.naturalWidth).length };
}
