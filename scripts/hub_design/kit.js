// Shared by every list page: turns plain facts about one thing into what the card shows. Ratings never appear in the "what you have" bar.
const RANKS = ['Rare', 'Epic', 'Legendary', 'Mythic', 'Divine', 'Chroma'], GEARN = ['Main hand', 'Off-hand', 'Helmet', 'Armor', 'Boots'];
const LETTER = r => r >= 1.25 ? 'SS' : r >= .75 ? 'S' : r >= .5 ? 'A' : r >= .25 ? 'B' : 'C';
const NOP = () => {};
// o: n, im, food, l1, l2, kind ('rank' | 'stars' | 'gear'), c0, own, q, rates[4], cls, note, where[[icon, text]], edit, pick(v), remove, go, sel
// Verdantglade only has Mage and Warrior. Your later class is remembered: 0 and 1 come from Mage, 2 and 3 from Warrior
const CLSON = isl => isl ? [0, 1, 2, 3] : [0, 2], CLSAT = (isl, c) => isl ? c : c < 2 ? 0 : 2, CLSIM = (isl, c) => 'kc' + (isl ? c : c < 2 ? 4 : 5);
function kitCard(o) {
  const gear = o.kind === 'gear', has = gear ? o.own.length > 0 : o.own != null, edit = !!o.edit, pick = v => () => o.pick && o.pick(v), dots = [], steps = [];
  if (o.kind === 'rank') for (let k = o.c0; k < 6; k++) { const me = k === o.own ? ' mi' : ''; dots.push({ cls: 'dot c' + k + me, t: '' }); steps.push({ cls: 'big c' + k + me + (o.mine === k ? ' yrs' : ''), t: '', im: '', tip: RANKS[k] + (o.mine === k ? ', yours' : ''), go: pick(k) }); }
  // five yellow stars, then one purple star for the sixth
  if (o.kind === 'stars') { steps.push({ cls: 'bz' + (o.own === 0 ? ' mi' : ''), t: '0', im: '', tip: 'No stars', go: pick(0) });
    if (has && o.own === 6) dots.push({ cls: 'rsx p6', t: '' }); else for (let k = 1; k < 6; k++) dots.push({ cls: 'rsx' + (has && k <= o.own ? '' : ' no'), t: '' });
    for (let k = 1; k < 7; k++) { const me = has && (o.own === 6 ? k === 6 : k <= o.own); steps.push({ cls: 'bst2', t: '', im: 'rsx' + (k === 6 ? ' p6' : '') + (me ? '' : ' no'), tip: k + (k === 1 ? ' star' : ' stars'), go: pick(k) }); } }
  if (gear) for (let k = 0; k < 5; k++) { const me = (o.own.includes(k) ? ' mi' : '') + (k === 2 ? ' gap' : ''); dots.push({ cls: 'im gic ge' + k + me, t: '' }); steps.push({ cls: 'bg2' + me, t: '', im: 'im ge' + k, tip: GEARN[k], go: pick(k) }); }
  const word = o.word ? o.word : !has ? 'Not owned' : o.kind === 'rank' ? RANKS[o.own] : gear ? o.own.length + (o.own.length === 1 ? ' piece' : ' pieces') : o.own + (o.own === 1 ? ' star' : ' stars');
  const rated = !!o.rates, back = !has ? '' : ' g' + (o.kind === 'rank' ? o.own : o.q);
  return { cls: 'k' + (has ? ' own' : '') + (o.sel ? ' sld' : '') + (o.go && !edit ? ' tap' : ''), pic: 'kp' + back, im: o.im, n: o.n, food: o.food || '', l1: o.l1, l2: o.l2, word, dots, steps, edit, shut: !edit, canRemove: edit && has && !gear && !!o.remove, remove: o.remove || NOP, go: !edit && o.go ? o.go : NOP,
    tc: 'lt' + (rated ? o.rates[o.cls] : ''), rated, unrated: !rated, note: o.note || 'Not rated yet', tab: rated ? o.rates[o.cls] : '', tabIm: CLSIM(o.isl == null ? 1 : o.isl, o.cls), rates: (o.rates || []).map((t, c) => ({ t, c })).filter(x => CLSON(o.isl == null ? 1 : o.isl).includes(x.c)).map(({ t, c }) => ({ t, im: CLSIM(o.isl == null ? 1 : o.isl, c), cls: 'kx lt' + t + (c === CLSAT(o.isl == null ? 1 : o.isl, o.cls) ? ' on' : t === '–' ? ' na' : '') })), hasWhere: !!o.where, where: (o.where || []).map(w => ({ im: w[0], t: w[1] })) };
}
