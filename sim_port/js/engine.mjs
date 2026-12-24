// SXS fast build simulation: grid fight (port of sim_fast: grid4.fight + fastchoose + cls_sim/mine damage).
// Plain ES module, no Node-only imports: the same file runs in Node and in a browser / Web Worker.
// Data comes from sim_port/export_data.py (sxs_sim.json); nothing is hard-coded here except the rules of the model.

const PAD = 24, GW = 69, GH = 69, GN = GW * GH;
const FACES = [[0, 1], [0, -1], [-1, 0], [1, 0]];
const EL = { Wind: 0, Water: 1, Fire: 2, Light: 3, Dark: 4, None: 5 };
const ELN = ["Wind", "Water", "Fire", "Light", "Dark"];
// priority rules
const R_MORE_HIT = 1, R_SAFER = 2, R_MOVE = 3, R_TDIST = 4, R_LOWHP = 5, R_ENEMYPOS = 6, R_PRIOR_TARGET = 7;
const RULE = { MoreHitCount: R_MORE_HIT, SaferPos: R_SAFER, ShorterMoveDist: R_MOVE, LeastMoveNearTarget: R_MOVE,
  ShorterTargetDist: R_TDIST, LowerTargetHp: R_LOWHP, ShorterEnemyTargetPosDistAndSameDir: R_ENEMYPOS, PriorTargetEntityPos: R_PRIOR_TARGET };

export class Rng {                 // mulberry32 (fast, 32 bit state); fights are compared as distributions, not bit for bit
  constructor(seed) { this.s = (seed * 2654435761 + 1013904223) >>> 0; this.next(); this.next(); }
  random() { let t = (this.s += 0x6D2B79F5) >>> 0; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
  next() { return this.random(); }
  int(n) { return Math.floor(this.random() * n); }
}

function roundHalfEven(x) {        // Python round() on floats
  const f = Math.floor(x), d = x - f;
  if (d < 0.5) return f;
  if (d > 0.5) return f + 1;
  return (f % 2 === 0) ? f : f + 1;
}
let RX = 0, RY = 0;
function rotate(x, y, d, cx, cy) {   // rotate a cell written for "facing up" to facing d about (cx,cy); result in RX, RY
  x -= cx; y -= cy;
  let a, b;
  switch (d) { case 0: a = x; b = y; break; case 1: a = -x; b = -y; break; case 3: a = y; b = -x; break; default: a = -y; b = x; }
  RX = roundHalfEven(a + cx); RY = roundHalfEven(b + cy);
}
function facingIdx(vx, vy, def) {
  if (Math.abs(vx) < .1 && Math.abs(vy) < .1) return def;
  if (Math.abs(vx) > Math.abs(vy)) return vx > 0 ? 3 : 2;
  return vy > 0 ? 0 : 1;
}
const faceOf = (fx, fy) => FACES.findIndex(f => f[0] === fx && f[1] === fy);

// ------------------------------------------------------------------ model
export function buildModel(data) {
  const M = { data, ground: new Uint8Array(GN), prio: {}, shapes: {}, skills: {}, stages: {}, ctxCache: new Map() };
  for (const [x, y] of data.ground) M.ground[(x + PAD) * GH + y + PAD] = 1;
  for (const [id, rules] of Object.entries(data.prio)) M.prio[id] = rules.map(r => RULE[r] || 0).filter(r => r);
  const mkShape = s => ({ range: s.range, near: s.near, anchor: s.anchor, waves: s.waves || 0, pick: s.pick || null, areas: s.areas });
  for (const [id, s] of Object.entries(data.shapes)) M.shapes[id] = mkShape(s);
  const R = data.ranks;
  for (const [id, s] of Object.entries(data.skills)) {
    const rk = R[s.rank];
    const fr = s.factor * rk.SkillAttack1, fx = data.fixed_base * rk.SkillFixedAttack1 * s.factor;
    M.skills[id] = { id: +id, name: s.name, el: EL[s.el], cd: s.cd, nhits: s.nhits, kw: s.kw, fr, fx, shape: mkShape(s.shape), geo: new Map() };
  }
  M.procs = {};
  for (const [id, p] of Object.entries(data.procs)) {
    const rk = R[p.rank]; M.procs[id] = { fr: p.factor * rk.SkillAttack1, fx: data.fixed_base * rk.SkillFixedAttack1 * p.factor };
  }
  for (const [name, st] of Object.entries(data.stages)) {
    const kinds = st.kinds.map(k => {
      const o = { name: k.name, stats: k.stats, move: k.move, body: k.body, prio: k.prio, interval: 100000 / Math.sqrt(Math.max(1, k.stats.Speed)),
        centre: [k.body.reduce((a, c) => a + c[0], 0) / k.body.length, k.body.reduce((a, c) => a + c[1], 0) / k.body.length],
        resil: !!k.stats.Resilience,
        skills: k.skills.map(s => ({ id: s.id, cd: s.cd, last0: s.last, near: s.near, shape: M.shapes[s.id], geo: new Map() })) };
      return o;
    });
    M.stages[name] = { name, kinds, units: st.units, level: st.level };
  }
  M.playerBody = data.player.body;
  M.playerCentre = [data.player.body.reduce((a, c) => a + c[0], 0) / data.player.body.length, data.player.body.reduce((a, c) => a + c[1], 0) / data.player.body.length];
  M.wave = data.wind_wave;
  return M;
}

// ------------------------------------------------------------------ player context: stats of a charm set, damage tables
function playerStats(M, charms, order) {
  const P = M.data.player, A = Object.assign({}, P.stats);
  for (const c of charms) {
    const cs = P.charm_stats[c];
    if (cs) for (const [k, v] of Object.entries(cs[P.charm_rank[c]])) A[k] = (A[k] || 0) + v;
    if (c === P.harmony_id) {
      const els = new Set(order.map(o => M.skills[o].el).filter(e => e !== EL.None));
      A.ElementMaster = (A.ElementMaster || 0) + P.harmony[P.charm_rank[c]] * Math.min(4, els.size);
    }
  }
  return A;
}

function kindTables(M, A, kind, st) {      // hit_damage for player (attacker) vs this monster kind, split into factors
  const F = M.data.formula, D = kind.stats, g = (o, k) => (o[k] || 0);
  const crit_p = Math.min(1, Math.max(0, .05 + g(A, "CritRatePercent") + g(A, "CritRatePercentValue") / A.BaseCritRatePercentValue - g(D, "CritAvoidPercent") - g(D, "CritAvoidPercentValue") / D.BaseCritAvoidPercentValue));
  const block_p = Math.min(1, Math.max(0, g(D, "BlockPercent") + g(D, "BlockPercentValue") / D.BaseBlockPercentValue - g(A, "BlockAvoidPercent") - g(A, "BlockAvoidPercentValue") / A.BaseBlockAvoidPercentValue));
  const flat = g(A, "DmgAdd") - g(D, "DmgReduce");
  const mel = new Float64Array(6);
  const diff = M.data.player.level - st.level, LO = F.LEVEL_OFFSET, maxLO = Math.max(...Object.values(LO));
  const lk = 1 + (LO[Math.abs(diff)] !== undefined ? LO[Math.abs(diff)] : maxLO);
  const gap = M.data.player.rank_scale - (D.RankScale !== undefined ? D.RankScale : M.data.player.rank_scale);
  const cm = Math.max(F.MIN_CRIT, 1 + g(A, "CritPowerPercent") - g(D, "CritAvoidPercent"));
  const bm = Math.max(F.MIN_BLOCK, 1 + g(D, "BlockValuePercent") - g(A, "BlockAvoidPercent"));
  for (let e = 0; e < 6; e++) {
    let add_, red, ma, mr;
    if (e === 5) {
      add_ = ELN.reduce((s, n) => s + g(A, n + "DamageAdd"), 0) / 5 / D.BaseElementReduce;
      red = ELN.reduce((s, n) => s + g(D, n + "DamageReduce"), 0) / 5 / A.BaseElementAdd;
      ma = Math.max(0, g(A, "KongFuMaster") / D.BaseKongFuResistance); mr = Math.max(0, g(D, "KongFuResistance") / A.BaseKongFuMaster);
    } else {
      const n = ELN[e];
      add_ = g(A, n + "DamageAdd") / D.BaseElementReduce; red = g(D, n + "DamageReduce") / A.BaseElementAdd;
      ma = Math.max(0, g(A, "ElementMaster") / D.BaseElementResistance); mr = Math.max(0, g(D, "ElementResistance") / A.BaseElementMaster);
    }
    let n = (1 + add_ + ma) / (1 + red + mr);
    n *= (1 + g(A, "DmgAddPercent") + g(A, "MonsterDmgAddScale")) / Math.max(.1, 1 + g(D, "DmgReducePercent") + g(D, "PlayerDmgReduceScale"));
    n = diff > 0 ? n * lk : n / lk;
    n = gap > 0 ? n * (1 + gap) : n / (1 - gap);
    mel[e] = n * (block_p / bm + (1 - block_p) * (1 + crit_p * (cm - 1)));
  }
  const ec = base => Math.min(1, base * (1 + g(A, "EffectRate") / A.BaseEffectRate) / Math.max(.1, 1 + g(D, "EffectDodge") / D.BaseEffectDodge));
  return { den: A.Attack / (A.Attack + D.Defence), mel, flat, atk: A.Attack, ec };
}

function makeCtx(M, charms, order) {
  const P = M.data.player;
  const A = playerStats(M, charms, order);
  const set = new Set(charms);
  return { A, interval: 100000 / Math.sqrt(Math.max(1, A.Speed)), set, has502: set.has(10502), has512: set.has(10512), has569: set.has(10569),
    has576: set.has(10576), has578: set.has(10578), stage: new Map(), status_per: M.data.formula.status_per, FL: M.data.formula.FIXED_LIMIT, P };
}
function getCtx(M, charms, order) {
  const P = M.data.player;
  const harmony = charms.includes(P.harmony_id);
  const key = charms.slice().sort().join(",") + (harmony ? "|" + new Set(order.map(o => M.skills[o].el).filter(e => e !== EL.None)).size : "");
  let c = M.ctxCache.get(key);
  if (!c) { c = makeCtx(M, charms, order); M.ctxCache.set(key, c); }
  return c;
}

// ------------------------------------------------------------------ geometry (per skill shape, unit body centre, facing)
function geometry(unit, s) {
  const key = unit.face;                       // geo cache lives on the (kind, skill) pair; centre is fixed per kind
  let g = s.geo.get(key);
  if (g) return g;
  const sh = s.shape, cx0 = unit.centre[0], cy0 = unit.centre[1];
  const C = sh.range.length, cells = new Int32Array(C * 2), same = new Uint8Array(C);
  let K, NP = 0, OFF, PICK = null;
  if (sh.waves) { NP = sh.pick.length; K = sh.areas[0].length; OFF = new Int32Array(C * NP * K * 2); PICK = new Int32Array(C * NP * 2); }
  else { K = sh.areas.reduce((a, b) => a + b.length, 0); OFF = new Int32Array(C * K * 2); }
  let R = 0;
  for (let c = 0; c < C; c++) {
    const [x, y] = sh.range[c]; cells[2 * c] = x; cells[2 * c + 1] = y;
    const d = facingIdx(x - cx0, y - cy0, unit.face);
    same[c] = d !== unit.face ? 1 : 0;
    if (sh.waves) {
      for (let j = 0; j < NP; j++) {
        rotate(sh.pick[j][0], sh.pick[j][1], d, 0, 0);
        const px = x + RX, py = y + RY;
        PICK[(c * NP + j) * 2] = px; PICK[(c * NP + j) * 2 + 1] = py;
        for (let k = 0; k < K; k++) {
          const ox = px + sh.areas[0][k][0], oy = py + sh.areas[0][k][1], o = ((c * NP + j) * K + k) * 2;
          OFF[o] = ox; OFF[o + 1] = oy; R = Math.max(R, Math.abs(ox) + Math.abs(oy));
        }
      }
    } else {
      let k = 0;
      for (const area of sh.areas) for (const cell of area) {
        if (sh.anchor === 0 && s.id !== 14074) { rotate(cell[0], cell[1], d, 0, 0); RX += x; RY += y; }
        else rotate(cell[0], cell[1], d, cx0, cy0);
        const o = (c * K + k) * 2; OFF[o] = RX; OFF[o + 1] = RY; R = Math.max(R, Math.abs(RX) + Math.abs(RY)); k++;
      }
    }
  }
  g = { C, cells, same, OFF, K, NP, PICK, R };
  s.geo.set(key, g);
  return g;
}

// ------------------------------------------------------------------ grid helpers
let GEN = 0;
const takenG = new Int32Array(GN), enemyG = new Int32Array(GN), seenG = new Int32Array(GN);
const Mval = new Uint32Array(GN);
const idx = (x, y) => (x + PAD) * GH + y + PAD;
const DX = [0, 0, -1, 1], DY = [1, -1, 0, 0];

// reach buffers
let RPX = new Int32Array(512), RPY = new Int32Array(512), RST = new Int32Array(512), RN = 0;
let BX = new Int32Array(512), BY = new Int32Array(512), BS = new Int32Array(512), BN = 0;

function reachable(M, g, units, budget) {
  const gen = ++GEN, gr = M.ground, body = g.kind.body, nb = body.length;
  for (const o of units) if (o !== g) {
    const b = o.kind.body;
    for (let i = 0; i < b.length; i++) { const k = idx(o.x + b[i][0], o.y + b[i][1]); takenG[k] = gen; if (o.side !== g.side) enemyG[k] = gen; }
  }
  BN = 0;
  BX[0] = g.x; BY[0] = g.y; BS[0] = 0; BN = 1; seenG[idx(g.x, g.y)] = gen;
  let fs = 0, fe = 1;
  for (let n = 1; n <= budget; n++) {
    const ne = BN;
    for (let f = fs; f < fe; f++) {
      const px = BX[f], py = BY[f];
      for (let d = 0; d < 4; d++) {
        const qx = px + DX[d], qy = py + DY[d], qi = idx(qx, qy);
        if (seenG[qi] === gen) continue;
        let ok = true;
        for (let i = 0; i < nb; i++) { const ci = idx(qx + body[i][0], qy + body[i][1]); if (!gr[ci] || enemyG[ci] === gen) { ok = false; break; } }
        if (!ok) continue;
        seenG[qi] = gen;
        if (BN >= BX.length) { const nx = new Int32Array(BN * 2); nx.set(BX); BX = nx; const ny = new Int32Array(BN * 2); ny.set(BY); BY = ny; const ns = new Int32Array(BN * 2); ns.set(BS); BS = ns; }
        BX[BN] = qx; BY[BN] = qy; BS[BN] = n; BN++;
      }
    }
    fs = fe; fe = BN;
    if (ne === BN) break;
  }
  if (RPX.length < BN) { RPX = new Int32Array(BN * 2); RPY = new Int32Array(BN * 2); RST = new Int32Array(BN * 2); }
  RN = 0;
  for (let i = 0; i < BN; i++) {
    let free = true;
    for (let j = 0; j < nb; j++) if (takenG[idx(BX[i] + body[j][0], BY[i] + body[j][1])] === gen) { free = false; break; }
    if (free) { RPX[RN] = BX[i]; RPY[RN] = BY[i]; RST[RN] = BS[i]; RN++; }
  }
}

function approach(M, g, units, budget) {
  reachable(M, g, units, budget);
  let bd = 1e9, bn = 0, bx = g.x, by = g.y, found = false;
  const body = g.kind.body;
  for (let i = 0; i < RN; i++) {
    let d = 1e9;
    for (const o of units) if (o.side !== g.side) {
      const ob = o.kind.body;
      for (let a = 0; a < body.length; a++) { const x = RPX[i] + body[a][0], y = RPY[i] + body[a][1];
        for (let b = 0; b < ob.length; b++) { const v = Math.abs(x - o.x - ob[b][0]) + Math.abs(y - o.y - ob[b][1]); if (v < d) d = v; } }
    }
    const n = RST[i], px = RPX[i], py = RPY[i];
    if (!found || d < bd || (d === bd && (n < bn || (n === bn && (px < bx || (px === bx && py < by)))))) { found = true; bd = d; bn = n; bx = px; by = py; }
  }
  return found ? [bx, by] : null;
}

// ------------------------------------------------------------------ the chooser (fastchoose.choose_fast)
let CP = new Int32Array(1 << 14), CC = new Int32Array(1 << 14), CH = new Uint32Array(1 << 14), CV = new Float64Array(1 << 14);
const popcount = v => { v = v - ((v >>> 1) & 0x55555555); v = (v & 0x33333333) + ((v >>> 2) & 0x33333333); return (((v + (v >>> 4)) & 0x0F0F0F0F) * 0x01010101) >>> 24; };
const touched = [];
// result: sets CHOSEN = {pos index, cell index, n ties}; tieOut (optional array) receives all ties as [px,py,cx,cy]
export function choose(M, g, s, units, budget, prioId, rng, tieOut) {
  const geo = geometry(g, s), gx = g.x, gy = g.y, lim = budget + geo.R;
  let near = false;
  const foes = [];
  for (const o of units) if (o.side !== g.side) foes.push(o);
  for (const o of foes) { for (const c of o.kind.body) if (Math.abs(o.x + c[0] - gx) + Math.abs(o.y + c[1] - gy) <= lim) { near = true; break; } if (near) break; }
  if (!near) return null;
  reachable(M, g, units, budget);
  const PN = RN; if (!PN) return null;
  const C = geo.C, OFF = geo.OFF, cells = geo.cells, K = geo.K, NP = geo.NP, PICK = geo.PICK, gr = M.ground;
  // foe occupancy bitmask grid
  for (let i = 0; i < foes.length; i++) { const o = foes[i], b = o.kind.body, bit = (1 << i) >>> 0;
    for (let j = 0; j < b.length; j++) { const k = idx(o.x + b[j][0], o.y + b[j][1]); Mval[k] |= bit; touched.push(k); } }
  if (CP.length < PN * C) { const n = Math.max(PN * C, CP.length * 2); CP = new Int32Array(n); CC = new Int32Array(n); CH = new Uint32Array(n); CV = new Float64Array(n); }
  let nc = 0;
  for (let pi = 0; pi < PN; pi++) {
    const px = RPX[pi] + PAD, py = RPY[pi] + PAD;
    for (let c = 0; c < C; c++) {
      if (!gr[idx(RPX[pi] + cells[2 * c], RPY[pi] + cells[2 * c + 1])]) continue;
      let hit = 0;
      if (NP) {
        for (let j = 0; j < NP; j++) {
          const q = (c * NP + j) * 2;
          if (!Mval[(px + PICK[q]) * GH + py + PICK[q + 1]]) continue;
          for (let k = 0; k < K; k++) { const o = (q * K / 2 + k) * 2; hit |= Mval[(px + OFF[o]) * GH + py + OFF[o + 1]]; }
        }
      } else {
        for (let k = 0; k < K; k++) { const o = (c * K + k) * 2; hit |= Mval[(px + OFF[o]) * GH + py + OFF[o + 1]]; }
      }
      if (hit) { CP[nc] = pi; CC[nc] = c; CH[nc] = hit; nc++; }
    }
  }
  let result = null;
  if (nc) {
    const rules = M.prio[prioId] || [];
    let cand = nc;                                           // candidates are CP/CC/CH[0..cand) (compacted in place)
    const narrow = (valFn) => {
      let mn = Infinity;
      for (let i = 0; i < cand; i++) { const v = (CV[i] = valFn(i)); if (v < mn) mn = v; }
      let w = 0;
      for (let i = 0; i < cand; i++) if (CV[i] === mn) { CP[w] = CP[i]; CC[w] = CC[i]; CH[w] = CH[i]; w++; }
      cand = w;
    };
    const saferMin = new Map(), saferSum = new Map();
    const safer = pi => {
      if (saferMin.has(pi)) return;
      let mn = 1e9, sum = 0;
      for (const o of foes) {
        let gp = 1e9;
        for (const m of g.kind.body) { const x = RPX[pi] + m[0], y = RPY[pi] + m[1];
          for (const fc of o.kind.body) { const d = Math.abs(x - o.x - fc[0]) + Math.abs(y - o.y - fc[1]); if (d < gp) gp = d; } }
        if (gp < mn) mn = gp; sum += gp;
      }
      saferMin.set(pi, -mn); saferSum.set(pi, -sum);
    };
    for (const rule of rules) {
      if (cand === 1) break;
      switch (rule) {
        case R_MORE_HIT: narrow(i => -popcount(CH[i])); break;
        case R_SAFER: narrow(i => { safer(CP[i]); return saferMin.get(CP[i]); }); narrow(i => saferSum.get(CP[i])); break;
        case R_MOVE: narrow(i => RST[CP[i]]); break;
        case R_TDIST: narrow(i => { const tx = RPX[CP[i]] + cells[2 * CC[i]], ty = RPY[CP[i]] + cells[2 * CC[i] + 1]; let d = 1e9;
          for (const b of g.kind.body) { const v = Math.abs(tx - g.x - b[0]) + Math.abs(ty - g.y - b[1]); if (v < d) d = v; } return d; }); break;
        case R_LOWHP: narrow(i => { let h = Infinity; const m = CH[i]; for (let b = 0; b < foes.length; b++) if ((m >>> b) & 1) if (foes[b].hp < h) h = foes[b].hp; return h; }); break;
        case R_ENEMYPOS:
          narrow(i => { const tx = RPX[CP[i]] + cells[2 * CC[i]], ty = RPY[CP[i]] + cells[2 * CC[i] + 1]; let d = 1e9;
            for (const b of g.kind.body) { const v = Math.abs(tx - RPX[CP[i]] - b[0]) + Math.abs(ty - RPY[CP[i]] - b[1]); if (v < d) d = v; } return d; });
          narrow(i => geo.same[CC[i]]); break;
        case R_PRIOR_TARGET: narrow(i => Mval[idx(RPX[CP[i]] + cells[2 * CC[i]], RPY[CP[i]] + cells[2 * CC[i] + 1])] === 0 ? 1 : 0); break;
      }
    }
    if (cand > 1) narrow(i => RST[CP[i]]);
    else if (cand === 1) { /* done */ }
    if (tieOut) for (let i = 0; i < cand; i++) tieOut.push([RPX[CP[i]], RPY[CP[i]], cells[2 * CC[i]], cells[2 * CC[i] + 1]]);
    const pick = cand > 1 ? Math.floor(rng.random() * cand) : 0;
    result = { x: RPX[CP[pick]], y: RPY[CP[pick]], steps: RST[CP[pick]], cx: cells[2 * CC[pick]], cy: cells[2 * CC[pick] + 1], nties: cand };
  }
  for (const k of touched) Mval[k] = 0; touched.length = 0;
  return result;
}

// ------------------------------------------------------------------ fight
function makeUnit(kind, side, x, y, face, interval) {
  return { kind, side, x, y, face, t: interval, interval, round: 0, hp: kind.stats ? kind.stats.MaxHp : 1e9, ctrl_p: 0, ctrl_acc: 0, burn: null, skills: null };
}

const MON_ID_NEAR = "MonsterNearAiPriorityId";

export function newFight(M, order, charms, stageName) {
  const D = M.data, st = M.stages[stageName], ctx = getCtx(M, charms, order);
  const meKind = { body: M.playerBody, centre: M.playerCentre, move: D.player.move, stats: null };
  const me = makeUnit(meKind, 0, D.player.pos[0], D.player.pos[1], faceOf(D.player.face[0], D.player.face[1]), ctx.interval);
  me.skills = order.map(id => { const sk = M.skills[id]; return { id, sk, cd: sk.cd, last: 0, shape: sk.shape, geo: sk.geo, near: false, el: sk.el }; });
  me.centre = M.playerCentre; me.burst = 0; me.windhits = 0; me.dealt = 0; me.prio = [D.ai.PlayerAiPriorityId, D.ai.PlayerLastAiPriorityId];
  let tabs = ctx.stage.get(stageName);
  if (!tabs) { tabs = st.kinds.map(k => kindTables(M, ctx.A, k, st)); ctx.stage.set(stageName, tabs); }
  const units = [me];
  for (const u of st.units) {
    const kind = st.kinds[u.kind];
    const m = makeUnit(kind, 1, u.pos[0], u.pos[1], faceOf(u.face[0], u.face[1]), kind.interval);
    m.skills = kind.skills.map(s => ({ id: s.id, cd: s.cd, last: s.last0, shape: s.shape, geo: s.geo, near: s.near }));
    m.centre = kind.centre; m.tab = tabs[u.kind]; m.prio = kind.prio; m.move = kind.move; m.uk = u.kind;
    units.push(m);
  }
  me.move = D.player.move;
  return { M, ctx, me, units, st };
}

function baseDmg(ctx, tab, fr, fx, el) {
  const n0 = (tab.atk * fr + fx) * tab.den;
  return (n0 + Math.max(-ctx.FL * n0, tab.flat * fr)) * tab.mel[el];
}

// Fight.hit as modified by mine.py (expected values: rng is None in the reference)
function hit(F, d, fr, fx, el, tech, mult) {
  const ctx = F.ctx, me = F.me;
  if (tech && ctx.has578) {
    const n = ((d.burn && d.burn.turns > 0) ? 1 : 0) + (d.ctrl_p > 0 ? 1 : 0);
    mult *= 1 + ctx.status_per * Math.min(3, n);
  }
  const dmg = baseDmg(ctx, d.tab, fr, fx, el) * mult;
  d.hp -= dmg; me.dealt += dmg;
  if (!tech) return;
  const P = F.M.procs;
  if (ctx.has502) hit(F, d, P[10502].fr, P[10502].fx, EL.Light, false, .3);
  if (ctx.has569 && el === EL.Wind) {
    me.windhits += 1;
    if (me.windhits >= 3) {
      me.windhits -= 3;
      hit(F, d, P[10569].fr, P[10569].fx, EL.Wind, false, .3);
      if (!d.kind.resil) d.t += .2 * d.interval * d.tab.ec(.5) * .3;
    }
  }
  if (ctx.has512) hit(F, d, .40, 0, EL.Wind, false, .25);
}

function control(F, d, base) {
  if (d.kind.resil) return;
  const p = d.tab.ec(base);
  d.ctrl_p = 1 - (1 - d.ctrl_p) * (1 - p);
}

function freeAt(M, o, x, y, units) {
  const b = o.kind.body;
  for (const c of b) if (!M.ground[idx(x + c[0], y + c[1])]) return false;
  for (const u of units) if (u !== o) for (const c of u.kind.body) for (const d of b)
    if (u.x + c[0] === x + d[0] && u.y + c[1] === y + d[1]) return false;
  return true;
}
const cellIn = (o, mark, gen) => { for (const c of o.kind.body) if (mark[idx(o.x + c[0], o.y + c[1])] === gen) return true; return false; };
const areaMark = new Int32Array(GN); let AGEN = 0;

function gap(a, b) {
  let d = 1e9;
  for (const c of a.kind.body) for (const e of b.kind.body) { const v = Math.abs(a.x + c[0] - b.x - e[0]) + Math.abs(a.y + c[1] - b.y - e[1]); if (v < d) d = v; }
  return d;
}

function cast(F, s, px, py, cx, cy, rng) {
  const { M, me, units, ctx } = F, sk = s.sk, sh = s.shape;
  const tx = px + cx, ty = py + cy;
  const rx = cx - me.centre[0], ry = cy - me.centre[1];
  const d = facingIdx(rx, ry, me.face);
  me.face = d;
  const foes = units.filter(o => o.side !== me.side);
  // areas as arrays of absolute cells
  let areas, picks = null;
  if (sh.waves) {
    picks = sh.pick.map(c => { rotate(c[0], c[1], d, 0, 0); return [tx + RX, ty + RY]; });
    areas = picks.map(p => sh.areas[0].map(c => [p[0] + c[0], p[1] + c[1]]));
  } else {
    areas = sh.areas.map(a => a.map(c => {
      if (sh.anchor === 0 && s.id !== 14074) { rotate(c[0], c[1], d, 0, 0); return [tx + RX, ty + RY]; }
      rotate(c[0], c[1], d, me.centre[0], me.centre[1]); return [px + RX, py + RY];
    }));
  }
  const kw = sk.kw;
  const boost = 1 + me.burst; me.burst = 0;
  const fall = sh.waves ? .35 : (kw.falloff || 0);
  const seen = new Map(); const struck = [];
  const strike = o => {
    const n = seen.get(o) || 0; seen.set(o, n + 1);
    hit(F, o, sk.fr, sk.fx, sk.el, true, boost * Math.pow(1 - fall, n));
    if (kw.freeze && n === 0) control(F, o, kw.freeze);
    struck.push(o);
    if (ctx.has512 && !o.kind.resil && rng.random() < .25 * .6) {
      const v = [o.x - me.x, o.y - me.y];
      const sd = facingIdx(v[0], v[1], me.face), nx = o.x + FACES[sd][0], ny = o.y + FACES[sd][1];
      if (freeAt(M, o, nx, ny, units)) { o.x = nx; o.y = ny; }
    }
  };
  const inArea = (o, area) => { const g = ++AGEN; for (const c of area) areaMark[idx(c[0], c[1])] = g; return cellIn(o, areaMark, g); };
  const occupied = p => foes.some(o => o.kind.body.some(c => o.x + c[0] === p[0] && o.y + c[1] === p[1]));
  if (sh.waves) {
    for (let i = 0; i < sh.waves; i++) {
      let live = areas.filter((a, j) => occupied(picks[j]));
      if (!live.length) live = areas;
      const area = live[rng.int(live.length)];
      for (const o of foes) if (inArea(o, area)) strike(o);
    }
  } else if (s.id === 10001) {
    const h = foes.filter(o => inArea(o, areas[0]));
    for (let i = 0; i < sk.nhits; i++) if (h.length) strike(h[0]);
  } else {
    const n = kw.each ? sk.nhits : 1;
    for (let i = 0; i < n; i++) {
      const area = areas[Math.min(i, areas.length - 1)];
      for (const o of foes.filter(o => inArea(o, area))) strike(o);
    }
    if (s.id === 10030 && struck.length) {
      let last = struck[0]; const used = new Set([last]);
      for (let j = 0; j < 8; j++) {
        const nearL = foes.filter(o => !used.has(o) && gap(o, last) <= 4);
        if (!nearL.length) break;
        last = nearL[rng.int(nearL.length)]; used.add(last); strike(last);
      }
    }
    if (s.id === 10006) {
      const dd = (p, q) => Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]);
      const tgt = [tx, ty];
      for (const o of [...new Set(struck)].sort((a, b) => dd([a.x, a.y], tgt) - dd([b.x, b.y], tgt))) {
        if (o.kind.resil) continue;
        const spots = [];
        for (let x = -3; x <= 3; x++) for (let y = -3; y <= 3; y++) spots.push([tx + x, ty + y]);
        spots.sort((a, b) => dd(a, tgt) - dd(b, tgt));
        for (const p of spots) {
          if (dd(p, tgt) >= dd([o.x, o.y], tgt)) break;
          if (freeAt(M, o, p[0], p[1], units)) { o.x = p[0]; o.y = p[1]; break; }
        }
      }
    }
  }
  if (sk.el === EL.Fire && ctx.has576 && struck.length) {
    const pr = .2, P = M.procs[10576];
    for (const o of new Set(struck)) {
      hit(F, o, P.fr, P.fx, EL.Fire, false, pr);
      const old = o.burn;
      o.burn = { turns: 3, fr: P.fr, fx: P.fx, pr: 1 - (1 - (old && old.turns > 0 ? old.pr : 0)) * (1 - pr) };
    }
  }
}

export function runFight(M, order, charms, stageName, seed, turns) {
  const F = newFight(M, order, charms, stageName), { me, units } = F, rng = new Rng(seed);
  const ai = M.data.ai;
  let n = 0, early = 0, missed = 0;
  while (n < turns) {
    let g = units[0];
    for (let i = 1; i < units.length; i++) if (units[i].t < g.t) g = units[i];
    g.t += g.interval; g.round++;
    const ready = g.skills.filter(s => g.round - s.last > s.cd);
    let budget = g.move;
    if (g !== me) {
      if (g.burn && g.burn.turns > 0) { hit(F, g, g.burn.fr, g.burn.fx, EL.Fire, false, g.burn.pr); g.burn.turns--; }
      g.ctrl_acc += g.ctrl_p; g.ctrl_p = 0;
      if (g.ctrl_acc >= 1) { g.ctrl_acc -= 1; continue; }
      let best = null;
      if (ready.length) {
        const s = ready[0];
        best = choose(M, g, s, units, budget, s.near ? ai[MON_ID_NEAR] : g.prio[0], rng);
        if (best) { g.x = best.x; g.y = best.y; s.last = g.round; }
      }
      if (!best) { const p = approach(M, g, units, budget); if (p) { g.x = p[0]; g.y = p[1]; } }
      continue;
    }
    let castAny = false;
    for (let k = 0; k < ready.length; k++) {
      const s = ready[k];
      if (s.sk.kw.burst) { me.burst = .5; s.last = g.round; continue; }
      const prio = g.prio[k === ready.length - 1 ? 1 : 0];
      const best = choose(M, g, s, units, budget, prio, rng);
      if (!best) { missed++; continue; }
      g.x = best.x; g.y = best.y; budget -= best.steps;
      cast(F, s, best.x, best.y, best.cx, best.cy, rng); s.last = g.round; castAny = true;
    }
    if (ready.length && !castAny) { const p = approach(M, g, units, budget); if (p) { g.x = p[0]; g.y = p[1]; } }
    n++;
    if (n === 4) early = me.dealt;
  }
  return [me.dealt, early, missed];
}

// state test hook: tie set of one chooser call from a recorded case
export function chooserCase(M, c) {
  const st = M.stages[c.stage];
  const D = M.data;
  const units = [];
  const meKind = { body: M.playerBody, centre: M.playerCentre, move: D.player.move };
  const me = makeUnit(meKind, 0, c.pos[0][0], c.pos[0][1], 0, 1); me.centre = M.playerCentre; me.hp = c.hp[0];
  me.skills = [];
  units.push(me);
  st.units.forEach((u, i) => { const kind = st.kinds[u.kind]; const m = makeUnit(kind, 1, c.pos[i + 1][0], c.pos[i + 1][1], faceOf(u.face[0], u.face[1]), kind.interval); m.centre = kind.centre; m.hp = c.hp[i + 1]; units.push(m); });
  const g = units[c.g]; g.face = faceOf(c.face[0], c.face[1]);
  let s;
  if (c.g === 0) { const sk = M.skills[c.skill]; s = { id: sk.id, shape: sk.shape, geo: new Map() }; }
  else { const ks = g.kind.skills.find(x => x.id === c.skill); s = { id: ks.id, shape: ks.shape, geo: new Map() }; }
  const ties = [];
  const r = choose(M, g, s, units, c.budget, c.prio, { random: () => .5 }, ties);
  return r ? ties : null;
}
