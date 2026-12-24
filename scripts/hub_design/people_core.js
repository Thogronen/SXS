// What a companion's levels are worth, the order to raise them in, tiers and gifts. D = people_data.json
// D.sh[island][stat] = the part of a stat that the "Base" percentages work on (level, rank and class, without gear): it shrinks on later islands
const CUM = {}; for (const c in D.cur) { let s = Array(14).fill(0); CUM[c] = [s]; for (const l of D.cur[c]) { s = [...s]; for (const [k, v] of l) s[k] += v; CUM[c].push(s); } }
const C0 = Object.fromEntries(D.P.map(([id, n, sp, m, g, c, cv]) => [id, { id, n, sp, m, g, c, cv }])), need = (p, l) => (l < 1 ? 0 : D.exp[l - 1]) * (p.sp > 1 ? 3 : 1);
// worth of a change in stats, in percent better fights, for a character with stats t
const worth = (a, b, w, t, j) => { let s = 0; for (let k = 0; k < 4; k++) s += 10 * w[k] * ((b[k] - a[k]) / t[k] + D.sh[j][k] * (b[k + 4] - a[k + 4]) / 1e4); for (let k = 8; k < 14; k++) s += 20 * w[k - 4] * (b[k] - a[k]) / 1e4; return s; };
const power = (a, b, t, j) => { let s = 0; for (let k = 0; k < 4; k++) s += D.score[k] * (b[k] - a[k] + D.sh[j][k] * t[k] * (b[k + 4] - a[k + 4]) / 1e4); const R = [0, 1, 2, 3].reduce((x, k) => x + D.score[k] * t[k] * D.sh[j][k], 0); for (let k = 8; k < 14; k++) s += D.pscore[k - 8] * (b[k] - a[k]) / 1e4 * R; return s; };
// your stats on this island with the companion levels you have: the typical character plus what your companions add
const sheet = (isl, lv) => { const t = [...D.base[isl]]; for (const id in lv) if (lv[id] && C0[id].m <= isl) { const s = CUM[C0[id].cv][lv[id]]; for (let k = 0; k < 4; k++) t[k] += s[k]; } return t; };
// ---- the whole game ----
// days on each island (server ranks) and the free Affinity you can give there, from people_income.py: Crucible of Hieromon, tasks, events, talks. By day 11 it gives 92-115K; a real account had given 105K
const DAYS = [3, 8, 35, 67, 101, 101, 101, 101], AFF = [22100, 92500, 408900, 778500, 1264700, 1070600, 1057800, 1005800];
// how much better fights go on island j with these companion stats on top of the typical character there
const V = (j, w, s) => { const t = D.base[j]; let v = 0; for (let k = 0; k < 4; k++) v += 10 * w[k] * Math.log(1 + s[k] / t[k] + D.sh[j][k] * s[k + 4] / 1e4); for (let k = 8; k < 14; k++) v += 20 * w[k - 4] * s[k] / 1e4; return v; };
// one tier for the whole game: what someone gives per Affinity next to the best one you can have, on every island from where you meet them to the last one, by how long you are there
const TIERS = {}, tiersAll = cls => TIERS[cls] ??= (w => { const P = Object.values(C0), r = (p, j) => worth(CUM[p.cv][0], CUM[p.cv][D.cap[j]], w, D.base[j], j) / need(p, D.cap[j]), top = DAYS.map((_, j) => Math.max(...P.filter(p => p.m <= j && p.sp < 2).map(p => r(p, j)))); return Object.fromEntries(P.map(p => { let a = 0, b = 0; for (let j = p.m; j < 8; j++) { a += DAYS[j] * r(p, j) / top[j]; b += DAYS[j]; } return [p.id, a / b]; })); })(D.worth[cls]);
// nobody stops at 10: the first stop is 20, where the first Damage bonus is
const FIRST = 20;
// from here to the last island: every time the stop (10, 20, 30 ...) that does most per Affinity over all the days still to come. now = one row per person for this island, at = levels when you leave each island, seq = everyone in the order they first get gifts
const route = (isl, cls, lv0, xp) => { const w = D.worth[cls], lv = { ...lv0 }, at = [], now = [], seq = []; let bank = 0; const had = i => need(C0[i], lv[i]) + (lv[i] === lv0[i] ? xp[i] || 0 : 0), S = Array(14).fill(0); for (const i in lv) CUM[C0[i].cv][lv[i]].forEach((v, k) => S[k] += v);
  for (let j = isl; j < 8; j++) { for (const i in C0) if (C0[i].m <= j && C0[i].sp < 2) lv[i] ??= 0; bank += AFF[j]; const W = DAYS.map((d, k) => k < j ? 0 : k === j ? d / 2 : d);
    for (let g = 0; g < 300; g++) { const v0 = W.map((x, k) => x ? V(k, w, S) : 0); let b = null; for (const i in lv) { const p = C0[i]; if (p.sp > 1 && !lv[i]) continue; const C = CUM[p.cv], h = had(i); for (let m = lv[i] < FIRST ? FIRST : Math.floor(lv[i] / 10) * 10 + 10; m <= D.cap[j] && m <= lv[i] + 30; m += 10) { const c = need(p, m) - h, T = S.map((x, k) => x + C[m][k] - C[lv[i]][k]); let u = 0; for (let k = j; k < 8; k++) u += W[k] * (V(k, w, T) - v0[k]); if (!b || u / c > b.r) b = { id: +i, to: m, c, r: u / c, T }; } }
      if (!b || b.c > bank) break; bank -= b.c; if (!seq.includes(b.id)) seq.push(b.id); if (j === isl) { const t = sheet(isl, {}).map((x, k) => x + S[k]), C = CUM[C0[b.id].cv], A = C[lv[b.id]], B = C[b.to], d = B.map((v, k) => v - A[k]), pw = power(A, B, t, isl), q = now.find(x => x.id === b.id); if (q) { q.to = b.to; q.cost += b.c; q.pw += pw; q.d = q.d.map((v, k) => v + d[k]); } else now.push({ id: b.id, from: lv[b.id], to: b.to, cost: b.c, pw, d }); }
      for (let k = 0; k < 14; k++) S[k] = b.T[k]; lv[b.id] = b.to; }
    at[j] = { ...lv }; }
  return { now, at, seq }; };
