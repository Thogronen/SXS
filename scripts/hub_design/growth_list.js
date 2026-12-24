// The growth card on one of everything (Growth_All). The card itself is growth_card.js; growth.js has the examples.
const { CI, RKI, pc1, steps } = GROW, FOURX = 35784;
const WT = { ATK: 2.5, DEF: 2.5, HP: .5, SPD: 3.125 }, PWT = [.3, .45, .45, .563], ADV = { DmgAddPercent: 1.25, DmgReducePercent: 1.25 };
const skill = (x, k) => G.skp.n[k - 1] * (G.skp.a + G.skp.b[x - 1]);
Object.assign(KIND.tech, { pw: skill }); Object.assign(KIND.charm, { pw: skill });
KIND.pet.pw = (x, k) => [0, 1, 2, 3].reduce((a, t) => a + KIND.pet.f(x, k, t) * PWT[t], 0) + G.pet.ex.reduce((a, e, j) => a + G.pet.pages[k][8 + j] * (ADV[e] || .625) * FOURX, 0);
for (const id of ['r1', 'r2']) { const K = KIND[id]; K.pw = (x, k) => K.tabs.reduce((a, n, t) => a + K.f(K.pct(t) ? YOU : x, k, t) * (WT[n] || 1), 0); }
KIND.gear = { n: G.gear.n, sub: 'Weapon, Mythic', col1: 'Upgrade', ladder: true, stats: ['ATK', 'SPD'], x: G.gear.at[1], max: 250, pre: '+', grid: [50, 60, 70, 80, 90, 100, 130, 160, 190, 220, 250], cap: G.caps[CI][2], cap0: 2, need: v => v > G.caps[CI][2] ? rankN(G.caps.find(r => r[2] >= v)[0]) : v === G.caps[CI][2] ? 'Your max' : '', f: (x, k, t) => Math.floor((t ? G.gear.base2 * G.gear.up2[x - 1] : G.gear.base * G.gear.up[x - 1]) * G.gear.q[4]) };
const NP = ['MaxHp', 'Attack', 'Defence', 'Speed'], NPX = { BaseMaxHpPercent: 'HP', DmgReducePercent: 'DMG RES', CritAvoidPercent: 'Crit RES' }, ncap = G.npc.cap.filter(r => RKI(r) <= CI).length;
KIND.npc = { n: G.npc.n, sub: 'Companion', col1: 'Affinity', ladder: true, stats: ['HP', 'ATK', 'DEF', 'SPD'], x: G.npc.at, max: 100, pre: '', grid: [40, 50, 60, 70, 80, 90, 100], cap: ncap, need: v => v > ncap ? rankN(G.npc.cap[v - 1]) : v === ncap ? 'Your max' : '', f: (x, k, t) => G.npc.lv[x - 1][NP[t]] || 0,
  more: x => Object.keys(NPX).filter(p => G.npc.lv[x - 1][p]).map(p => ({ n: NPX[p], v: '+' + pc1(G.npc.lv[x - 1][p] / 100) })) };
for (const id of ['gear', 'npc']) { const K = KIND[id]; K.pw = x => K.stats.reduce((a, n, t) => a + K.f(x, 0, t) * WT[n], 0) + (id === 'npc' ? ((G.npc.lv[x - 1].BaseMaxHpPercent || 0) / 4 + (G.npc.lv[x - 1].DmgReducePercent || 0) * 1.25 + (G.npc.lv[x - 1].CritAvoidPercent || 0) * .625) / 1e4 * FOURX : 0); }
KIND.npc.rkAt = v => RKI(G.npc.cap[v - 1]); KIND.npc.bonus = v => Object.keys(NPX).map(p => [NPX[p], (G.npc.lv[v - 1][p] || 0) / 100]);
KIND.pet.more = k => G.pet.ex.map((e, a) => [EXN[e], G.pet.pages[k][8 + a]]).filter(e => e[1]).map(e => ({ n: e[0], v: '+' + pc1(e[1] * 100) }));
for (const id of KEYS) { const K = KIND[id]; K.t = id[0] === 'r' ? 'relic' : id; K.pic = G.pics[id]; K.stats = id === 'tech' ? ['Damage'] : K.stats || K.tabs; K.sub = K.sub.replace(/, ATK$/, ''); if (K.pct && !K.rank) { const f = K.f; K.f = (x, k, t) => f(K.pct(t) ? YOU : x, k, t); } }
class Component extends DCLogic {
  constructor(p) { super(p); this.state = { c: KEYS.map(id => { const K = KIND[id]; return { mx: K.x, mk: K.ladder ? 0 : K.k, d: 0, pick: null, lk: 0 }; }) }; }
  renderVals() { return Object.fromEntries(KEYS.map((id, i) => ['c' + i, [GROW.card(KIND[id], this.state.c[i], f => () => this.setState(z => ({ c: z.c.map((c, j) => j === i ? { ...c, ...f(c) } : c) })))]])); }
}
