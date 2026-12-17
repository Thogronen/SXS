// Screenshot reader: port of scripts/import_screens.py (keep it in step; engine/test/compare_import.mjs checks it).
// Pure: an image ({width, height, data: RGBA bytes}) and engine/data/import.json in, what the screen shows out.
// Nothing here touches the network or the page. Reads a Skill page (icons, ranks, Lv numbers, Power, level) and a
// profile card (Power, level, ATK/DEF/HP/SPD) of a phone screenshot about 9:20 (1080x2400).

const pyRound = (x) => { const f = Math.floor(x), d = x - f; return d < .5 ? f : d > .5 ? f + 1 : (f % 2 === 0 ? f : f + 1); };

// ---------------------------------------------------------------- resampling (area average, like PIL's BOX)
/** Average the part of `src` (Float64 channels, h x w x c) under box [x0,y0,x1,y1) (ints) into outW x outH. Outside = 0. */
function boxResize(get, x0, y0, x1, y1, outW, outH, channels) {
  const w = x1 - x0, h = y1 - y0, out = new Float64Array(outW * outH * channels);
  const wx = axis(w, outW), wy = axis(h, outH);
  for (let oy = 0; oy < outH; oy++) {
    const [ys, yw] = wy[oy];
    for (let ox = 0; ox < outW; ox++) {
      const [xs, xw] = wx[ox];
      for (let c = 0; c < channels; c++) {
        let acc = 0;
        for (let j = 0; j < ys.length; j++) {
          let row = 0;
          for (let i = 0; i < xs.length; i++) row += get(x0 + xs[i], y0 + ys[j], c) * xw[i];
          acc += row * yw[j];
        }
        out[(oy * outW + ox) * channels + c] = acc;
      }
    }
  }
  return out;
}

function axis(n, outN) {
  const scale = n / outN, res = [];
  for (let o = 0; o < outN; o++) {
    const a = o * scale, b = (o + 1) * scale, idx = [], wt = [];
    let sum = 0;
    for (let i = Math.floor(a); i < Math.min(n, Math.ceil(b)); i++) {
      const wgt = Math.min(b, i + 1) - Math.max(a, i);
      if (wgt > 0) { idx.push(i); wt.push(wgt); sum += wgt; }
    }
    res.push([idx, wt.map(v => v / sum)]);
  }
  return res;
}

const rgbGetter = (img) => (x, y, c) => (x < 0 || y < 0 || x >= img.width || y >= img.height) ? 0 : img.data[(y * img.width + x) * 4 + c];

// ---------------------------------------------------------------- colour helpers
function rgbToHsv(r, g, b) {                     // colorsys.rgb_to_hsv, inputs 0..1
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), v = mx, d = mx - mn;
  if (mn === mx) return [0, 0, v];
  const s = d / mx, rc = (mx - r) / d, gc = (mx - g) / d, bc = (mx - b) / d;
  let h = r === mx ? bc - gc : g === mx ? 2 + rc - bc : 4 + gc - rc;
  h = (h / 6) % 1;
  if (h < 0) h += 1;
  return [h, s, v];
}

export class ScreenReader {
  /** data = engine/data/import.json as parsed. */
  constructor(data) {
    this.d = data;
    const { N, tw, th } = data;
    this.N = N; this.tw = tw; this.th = th;
    this.glyphs = data.glyphs.map(g => ({ c: g.c, ar: g.ar, t: Float64Array.from(g.g, ch => Number(ch) / 9) }));
    this.mask = [];
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++)
      if ((x - (N - 1) / 2) ** 2 + (y - (N - 1) / 2) ** 2 < (.39 * N) ** 2) this.mask.push(y * N + x);
    this.icons = data.icons.map(ic => ({
      id: ic.id, name: ic.name,
      v: ic.v.map(b64 => {
        const bin = atob(b64), f = new Float64Array(bin.length);
        let n = 0;
        for (let i = 0; i < bin.length; i++) { const v = (bin.charCodeAt(i) << 24) >> 24; f[i] = v; n += v * v; }
        n = Math.sqrt(n);
        if (n) for (let i = 0; i < f.length; i++) f[i] /= n;
        return f;
      }),
    }));
  }

  // ------------------------------------------------------------ icons
  /** Unit vector of the masked, channel-centred pixels of a box, N x N (import_skills.vec). */
  vec(img, box) {
    const N = this.N, px = boxResize(rgbGetter(img), box[0], box[1], box[2], box[3], N, N, 3);
    for (let i = 0; i < px.length; i++) px[i] = Math.min(255, Math.max(0, pyRound(px[i])));
    const n = this.mask.length, out = new Float64Array(n * 3), mean = [0, 0, 0];
    this.mask.forEach((p, i) => { for (let c = 0; c < 3; c++) { out[i * 3 + c] = px[p * 3 + c]; mean[c] += px[p * 3 + c]; } });
    for (let c = 0; c < 3; c++) mean[c] /= n;
    let norm = 0;
    for (let i = 0; i < out.length; i++) { out[i] -= mean[i % 3]; norm += out[i] * out[i]; }
    norm = Math.sqrt(norm);
    if (norm) for (let i = 0; i < out.length; i++) out[i] /= norm;
    return out;
  }

  matchIcon(img, cx, cy, R) {
    let best = null, score = -1, off = [0, 0];
    for (const dx of this.d.offsets) for (const dy of this.d.offsets) for (const rad of this.d.radii) {
      const c = this.vec(img, [Math.trunc(cx + dx - R * rad), Math.trunc(cy + dy - R * rad), Math.trunc(cx + dx + R * rad), Math.trunc(cy + dy + R * rad)]);
      for (const ic of this.icons) {
        for (const v of ic.v) {
          let s = 0;
          for (let i = 0; i < v.length; i++) s += c[i] * v[i];
          if (s > score) { best = ic; score = s; off = [dx, dy]; }
        }
      }
    }
    return { icon: best, score, off };
  }

  border(img, cx, cy, R) {
    const hs = [];
    for (let k = 0; k < 36; k++) {
      const a = k * 10;
      if (a >= 150 && a <= 260) continue;
      const x = Math.trunc(cx + .93 * R * Math.cos(a * Math.PI / 180)), y = Math.trunc(cy + .93 * R * Math.sin(a * Math.PI / 180));
      const g = rgbGetter(img), [h, s, v] = rgbToHsv(g(x, y, 0) / 255, g(x, y, 1) / 255, g(x, y, 2) / 255);
      if (s > .35 && v > .35) hs.push(h * 360);
    }
    if (!hs.length) return "none";
    hs.sort((p, q) => p - q);
    const m = hs.length >> 1, h = hs.length % 2 ? hs[m] : (hs[m - 1] + hs[m]) / 2;
    return (h < 50 || h > 340) ? "orange" : (h >= 240 && h <= 330) ? "purple" : (h >= 180 && h < 240) ? "blue" : `other(${Math.trunc(h)})`;
  }

  /** Star marks on the rim: blob count of the stars' pale fill at the expected positions (same as scripts\\import_skills.py stars). */
  stars(img, cx, cy, R, col) {
    const g = rgbGetter(img);
    const x0 = Math.trunc(cx - 1.3 * R), x1 = Math.trunc(cx - .62 * R), y0 = Math.trunc(cy - .5 * R), y1 = Math.trunc(cy + .8 * R);
    const W = x1 - x0, H = y1 - y0;
    const fill = (r, gg, b) => {
      const mx = Math.max(r, gg, b), mn = Math.min(r, gg, b);
      if (mx < .88 * 255 || mx === mn) return false;
      const s = (mx - mn) / mx, d = mx - mn;
      const h = (mx === r ? (((gg - b) / d) % 6 + 6) % 6 : mx === gg ? (b - r) / d + 2 : (r - gg) / d + 4) * 60;
      if (col === "purple") return h > 240 && h < 320 && s > .15 && s < .55;
      if (col === "blue") return h > 180 && h < 250 && s > .2 && s < .6;
      return h > 20 && h < 55 && s > .3 && s < .62;
    };
    const m = new Uint8Array(W * H), seen = new Uint8Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) m[y * W + x] = fill(g(x0 + x, y0 + y, 0), g(x0 + x, y0 + y, 1), g(x0 + x, y0 + y, 2)) ? 1 : 0;
    const blobs = [];
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (!m[y * W + x] || seen[y * W + x]) continue;
      const q = [[x, y]]; let area = 0, sx = 0, sy = 0, edge = false;
      seen[y * W + x] = 1;
      while (q.length) {
        const [u, v] = q.pop();
        area++; sx += u; sy += v;
        if (u === W - 1) edge = true;
        for (const [du, dv] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          const a = u + du, b = v + dv;
          if (a >= 0 && a < W && b >= 0 && b < H && m[b * W + a] && !seen[b * W + a]) { seen[b * W + a] = 1; q.push([a, b]); }
        }
      }
      if (!edge) blobs.push([area, Math.atan2(-(y0 + sy / area - cy), -(x0 + sx / area - cx)) * 180 / Math.PI]);
    }
    const max = { blue: 1, purple: 2, orange: 3 }[col] || 0;
    let n = 0;
    for (let j = 0; j < max; j++) {
      const ang = 19 - 15.5 * j, need = [.013, .014, .0215][Math.min(j, 2)] * R * R;
      if (blobs.some(([ar, a]) => Math.abs(a - ang) <= (j === 0 ? 8 : 6) && ar >= need)) n++; else break;
    }
    return n;
  }

  // ------------------------------------------------------------ digits
  /** Text in a box given in the 900-wide frame. light = pale text on a dark ground. */
  readText(img, box, scale, { light = true, thr = 170, chars = "0123456789.,KM" } = {}) {
    const b = box.map(v => Math.trunc(v * scale)), w = b[2] - b[0], h = b[3] - b[1];
    const g = rgbGetter(img);
    let mask = [];
    for (let y = 0; y < h; y++) {
      const row = new Uint8Array(w);
      for (let x = 0; x < w; x++) {
        const r = g(b[0] + x, b[1] + y, 0), gg = g(b[0] + x, b[1] + y, 1), bb = g(b[0] + x, b[1] + y, 2);
        const lum = (r + gg + bb) / 3, sat = Math.max(r, gg, bb) - Math.min(r, gg, bb);
        row[x] = light ? (lum > thr && sat < 60 ? 1 : 0) : (lum < 110 && sat < 70 ? 1 : 0);
      }
      mask.push(row);
    }
    for (let y = 0; y < h; y++) {                       // drop long horizontal bars (frames)
      let best = 0, run = 0;
      for (let x = 0; x < w; x++) { run = mask[y][x] ? run + 1 : 0; if (run > best) best = run; }
      if (best >= .5 * w) mask[y].fill(0);
    }
    const gs = this.splitTouching(mask, w, h, this.segments(mask, w, h));
    if (!gs.length) return "";
    const H = Math.max(...gs.map(q => q[3] - q[2]));
    let txt = "";
    for (const [s, e, y0, y1] of gs) {
      const hh = y1 - y0;
      if (hh < .4 * H) { if (chars.includes(".") && hh >= 2) txt += "."; continue; }
      if (e - s < 3) continue;
      const n = this.norm(mask, s, e);
      let bestC = null, bestS = Infinity;
      for (const t of this.glyphs) {
        if (!chars.includes(t.c)) continue;
        let sum = 0;
        for (let i = 0; i < n.grid.length; i++) { const d = n.grid[i] - t.t[i]; sum += d * d; }
        const sc = sum / n.grid.length + .5 * Math.abs(Math.log(n.ar / t.ar));
        if (sc < bestS) { bestS = sc; bestC = t.c; }
      }
      txt += bestC;
    }
    return txt;
  }

  segments(mask, w, h) {
    const out = [];
    let x = 0;
    const colHas = (c) => { for (let y = 0; y < h; y++) if (mask[y][c]) return true; return false; };
    while (x < w) {
      if (colHas(x)) {
        const s = x;
        while (x < w && colHas(x)) x++;
        out.push([s, x, ...this.rows(mask, s, x, h)]);
      } else x++;
    }
    return out;
  }

  rows(mask, s, e, h) {
    let y0 = -1, y1 = -1;
    for (let y = 0; y < h; y++) for (let x = s; x < e; x++) if (mask[y][x]) { if (y0 < 0) y0 = y; y1 = y + 1; break; }
    return [y0, y1];
  }

  splitTouching(mask, w, h, gs) {
    const H = gs.reduce((m, q) => Math.max(m, q[3] - q[2]), 0), out = [];
    for (const [s, e, y0, y1] of gs) {
      const wd = e - s, k = (y1 - y0) >= .6 * H ? pyRound(wd / (.62 * H)) : 1;
      if (k < 2) { out.push([s, e, y0, y1]); continue; }
      const col = new Array(wd).fill(0);
      for (let y = 0; y < h; y++) for (let x = 0; x < wd; x++) col[x] += mask[y][s + x];
      const cuts = [s];
      for (let j = 1; j < k; j++) {
        const c = pyRound(j * wd / k), lo = Math.max(1, c - Math.trunc(.18 * wd)), hi = Math.min(wd - 1, c + Math.trunc(.18 * wd) + 1);
        let am = lo;
        for (let i = lo; i < hi; i++) if (col[i] < col[am]) am = i;
        cuts.push(s + am);
      }
      cuts.push(e);
      for (let i = 0; i + 1 < cuts.length; i++) {
        const [a, b] = [cuts[i], cuts[i + 1]], [r0, r1] = this.rows(mask, a, b, h);
        if (r0 >= 0) out.push([a, b, r0, r1]);
      }
    }
    return out;
  }

  /** import_screens.norm: ink box of mask columns [s,e), resized to tw x th. */
  norm(mask, s, e) {
    const h = mask.length;
    let y0 = -1, y1 = -1, x0 = 1e9, x1 = -1;
    for (let y = 0; y < h; y++) for (let x = s; x < e; x++) if (mask[y][x]) { if (y0 < 0) y0 = y; y1 = y + 1; if (x < x0) x0 = x; if (x + 1 > x1) x1 = x + 1; }
    if (y0 < 0) return null;
    const get = (x, y) => mask[y][x] ? 255 : 0;
    const px = boxResize((x, y) => get(x, y), x0, y0, x1, y1, this.tw, this.th, 1);
    return { grid: px.map(v => Math.min(255, Math.max(0, pyRound(v))) / 255), ar: (x1 - x0) / (y1 - y0) };
  }

  // ------------------------------------------------------------ screens
  readScreen(img, kind, { thr = 190, onSlot = () => {} } = {}) {
    const k = img.width / 900, res = { kind, size: [img.width, img.height] };
    if (kind === "profile") {
      res.power = number(this.readText(img, [88, 470, 200, 520], k, { thr: 170 }));
      res.level = number(this.readText(img, [775, 652, 825, 690], k, { light: false, chars: "0123456789" }));
      res.stats = {};
      for (const [key, b] of [["Attack", [330, 950, 410, 985]], ["Defence", [730, 950, 810, 985]], ["MaxHp", [330, 985, 410, 1020]], ["Speed", [730, 985, 810, 1020]]])
        res.stats[key] = number(this.readText(img, b, k, { light: false }));
      res.slots = [];
      return res;
    }
    res.level = lvNumber(this.readText(img, [35, 197, 105, 225], k, { thr: 170, chars: "0123456789.Lv" }));
    res.power = number(this.readText(img, [193, 180, 288, 213], k, { thr: 170 }));
    const coords = [];
    for (const y of [420, 565, 710, 855]) coords.push(["equipped Technique", 118, y]);
    for (const y of [420, 565, 710, 855]) coords.push(["equipped Charm", 785, y]);
    for (let r = 0; r < 3; r++) for (let c = 0; c < 5; c++) coords.push(["owned", 128 + 160.5 * c, 1210 + 152 * r]);
    const R = 66 * k;
    res.slots = [];
    coords.forEach(([where, x, y], i) => {
      let cx = x * k, cy = y * k;
      const m = this.matchIcon(img, cx, cy, R);
      onSlot(i, coords.length);
      if (m.score < this.d.min_match) return;
      cx += m.off[0]; cy += m.off[1];
      const col = this.border(img, cx, cy, R), st = this.stars(img, cx, cy, R, col);
      const first = { blue: 1, purple: 3, orange: 6 }[col];
      res.slots.push({ i, where, id: m.icon.id, name: m.icon.name, match: Math.round(m.score * 100) / 100, border: col, stars: st,
        rank: first ? first + st : null,
        lv: lvNumber(this.readText(img, [x - 20, y + 25, x + 52, y + 55], k, { thr, chars: "0123456789.Lv" })) });
    });
    return res;
  }
}

export function number(txt) {
  const m = /^(\d+(?:\.\d+)?)([KM]?)$/.exec(txt);
  return m ? Math.round(parseFloat(m[1]) * { "": 1, K: 1e3, M: 1e6 }[m[2]]) : null;
}

export function lvNumber(txt) {
  const t = txt.includes(".") ? txt.split(".").pop() : txt, d = t.replace(/[^0-9]/g, "");
  return d ? parseInt(d, 10) : null;
}
