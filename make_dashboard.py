#!/usr/bin/env python3
"""Generate a self-contained HTML dashboard from tier_dashboard_data.json."""
import json

data = json.load(open("tier_dashboard_data.json", encoding="utf-8"))
CLASS_NAME = data["meta"]["classes"]
REGIONS = data["regions"]
CHARMS_DEFAULT = data["meta"]["charms_default"]
CHARM_POOL = data["meta"]["charm_pool"]

cls_options = "".join(f'<option value="{c}">{CLASS_NAME[c]}</option>' for c in ["Fashi","Doushi","Shushi"])
# Region options sorted by recommended_cr
region_keys = sorted(REGIONS.keys(), key=lambda k: REGIONS[k]["recommended_cr"] or 0)
region_options = "".join(
    f'<option value="{k}">{REGIONS[k]["name"]} ({k}) · rec {REGIONS[k]["recommended_cr"] if REGIONS[k]["recommended_cr"] is not None else "—"}</option>'
    for k in region_keys
)
data_json = json.dumps(data, ensure_ascii=False)
cls_name_json = json.dumps(CLASS_NAME)
region_meta_json = json.dumps(REGIONS, ensure_ascii=False)

template = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SXS Solo Skill-Loadout Tier List</title>
<style>
:root {
  --bg: #0f172a; --panel: #1e293b; --text: #f8fafc; --muted: #94a3b8;
  --border: #334155; --accent: #38bdf8; --radius: 8px;
}
* { box-sizing: border-box; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: var(--bg); color: var(--text); margin: 0; padding: 20px;
}
h1 { font-size: 1.5rem; margin: 0 0 8px 0; display: flex; align-items: center; gap: 10px; }
h2 { font-size: 1.15rem; margin: 24px 0 12px 0; border-bottom: 1px solid var(--border); padding-bottom: 6px; }
h3 { font-size: 1rem; margin: 18px 0 8px 0; color: var(--accent); }
p { color: var(--muted); margin: 6px 0; }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }

.controls {
  background: var(--panel); border: 1px solid var(--border); border-radius: var(--radius);
  padding: 16px; margin-bottom: 20px; display: flex; flex-wrap: wrap; gap: 16px; align-items: end;
}
.control-group { display: flex; flex-direction: column; gap: 6px; }
.control-group label { font-size: 0.85rem; color: var(--muted); font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }
.control-group select, .control-group input {
  background: #0f172a; color: var(--text); border: 1px solid var(--border); border-radius: 6px;
  padding: 8px 12px; font-size: 0.95rem; min-width: 140px;
}
.control-group select:focus, .control-group input:focus { outline: 2px solid var(--accent); border-color: var(--accent); }
.control-group button { cursor: pointer; background: var(--accent); color: #000; font-weight: 700; border:none; padding: 8px 16px; border-radius: 6px; font-size: 0.95rem; }
.control-group button:hover { background: #7dd3fc; }

.card { background: var(--panel); border: 1px solid var(--border); border-radius: var(--radius); padding: 16px; margin-bottom: 16px; }

table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 0.9rem; }
th { background: var(--panel); color: var(--muted); text-align: left; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.5px; padding: 8px 10px; border-bottom: 2px solid var(--border); }
td { padding: 8px 10px; border-bottom: 1px solid var(--border); }
tr:hover { background: rgba(56, 189, 248, 0.06); }

.tier { display: inline-block; width: 24px; height: 24px; line-height: 24px; text-align: center; border-radius: 4px; font-weight: 800; font-size: 0.85rem; color: #000; vertical-align: middle; }
.tier-S { background: #22c55e; }
.tier-A { background: #3b82f6; }
.tier-B { background: #f59e0b; }
.tier-C { background: #ef4444; }
.tier-D { background: #9ca3af; }
.best-tag { font-size: 0.7rem; background: #10b981; color: #fff; padding: 1px 6px; border-radius: 9px; vertical-align: middle; margin-left: 6px; }
.note { font-size: 0.75rem; font-style: italic; color: #ef4444; font-weight: 700; }

/* Toggle chips */
.chip-wrap { display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0; }
.chip {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 6px 10px; border-radius: 20px; font-size: 0.85rem; font-weight: 600;
  border: 1px solid var(--border); background: #0f172a; color: var(--text); cursor: pointer;
  transition: all 0.15s;
}
.chip.on { background: var(--accent); color: #000; border-color: var(--accent); }
.chip.off { background: #334155; color: var(--muted); border-color: #475569; }
.chip .remove { font-weight: 900; font-size: 1.1rem; line-height: 1; cursor: pointer; }
.chip.on .remove { color: #000; }

.build-row { display: flex; gap: 8px; align-items: center; padding: 8px 10px; border-bottom: 1px solid var(--border); }
.build-rank { font-weight: 800; color: var(--accent); width: 24px; text-align: center; }
.build-skills { font-family: monospace; font-size: 0.85rem; flex: 1; color: #cbd5e1; }
.build-charms { font-size: 0.8rem; color: var(--muted); flex: 1; }
.build-score { font-weight: 700; color: var(--accent); width: 110px; text-align: right; }

.alt-box { background: #0f172a; border: 1px dashed var(--border); border-radius: 6px; padding: 10px; margin: 8px 0; }
.alt-box .alt-title { font-weight: 700; color: var(--accent); margin-bottom: 4px; }
.alt-box .alt-body { font-size: 0.85rem; color: #cbd5e1; }

.legend { display: flex; gap: 12px; margin: 12px 0; font-size: 0.85rem; color: var(--muted); flex-wrap: wrap; }
.legend-item { display: flex; align-items: center; gap: 6px; }

.missing-badge { background: #ef4444; color: #fff; font-size: 0.7rem; padding: 2px 8px; border-radius: 9px; margin-left: 6px; }
.have-badge { background: #22c55e; color: #000; font-size: 0.7rem; padding: 2px 8px; border-radius: 9px; margin-left: 6px; }

.disclaimer { font-size: 0.8rem; color: var(--muted); background: var(--panel); border: 1px solid var(--border); border-radius: var(--radius); padding: 12px; margin-top: 20px; }
code { background: #334155; padding: 1px 6px; border-radius: 4px; font-size: 0.85rem; }
.basis { font-size: 0.7rem; color: var(--muted); font-style: italic; }

.empty-state { text-align: center; color: var(--muted); padding: 40px; font-size: 1.1rem; }
</style>
</head>
<body>
<h1>⚔️ SXS Solo Skill-Loadout Tier List</h1>
<p>Rules-engine survival model (not verified against live game). Build tiers = build score ÷ best build of group. S ≥ 98%, A ≥ 94%, B ≥ 88%, C ≥ 78%, else D. Tap a skill/charm chip to exclude builds containing it.</p>

<div class="controls">
  <div class="control-group">
    <label>Class</label>
    <select id="cls">__CLS_OPTIONS__</select>
  </div>
  <div class="control-group">
    <label>Region</label>
    <select id="region">__REGION_OPTIONS__</select>
  </div>
  <div class="control-group">
    <label>Death Penalty</label>
    <select id="pen"><option value="0.5">0.5 (moderate)</option><option value="0.9">0.9 (severe)</option></select>
  </div>
  <div class="control-group">
    <label>Skill Rank</label>
    <select id="rank"><option value="6">L0 · 0 stars</option><option value="7">L1 · 1 star</option><option value="9">L3 · 3 stars</option></select>
  </div>
  <div class="control-group" style="min-width:120px">
    <button onclick="exportCSV()">Export CSV</button>
  </div>
</div>

<div id="skills-wrap" class="card" style="display:none;">
  <h2 style="margin-top:0">Skills you DON'T have</h2>
  <p class="basis">Tap a skill to exclude all builds containing it. Tap again to restore.</p>
  <div id="skill-chips" class="chip-wrap"></div>
</div>

<div id="charms-wrap" class="card" style="display:none;">
  <h2 style="margin-top:0">Charms you DON'T have</h2>
  <p class="basis">Tap a charm to exclude all builds containing it. Tap again to restore.</p>
  <div id="charm-chips" class="chip-wrap"></div>
</div>

<div id="root"></div>

<div class="disclaimer"><strong>Caveats:</strong> (1) Stats scaled from your level-45 block (exponent 0.78) — approximate. (2) Charms at same rank as skills (assumed). (3) Mage skills usable by Sorcerer/Sage (assumed). (4) Warrior/Duelist/Knight/Arcanist not run — no stat block. (5) Healing free but competes for 4 slots. (6) Tier cut-offs assumed convention.</div>

<script>
const DATA = __DATA_JSON__;
const REGION_META = __REGION_META_JSON__;
const RANK_LABEL = {6:"L0 (0 stars)",7:"L1 (1 star)",9:"L3 (3 stars)"};
const SCENARIO_LABEL = {"packs":"Packs","bosses":"Bosses","shielded":"Shielded"};
const CLS_NAME = __CLS_NAME_JSON__;

let state = { cls: "Fashi", region: "11:75", pen: 0.5, rank: 6, missing_skills: new Set(), missing_charms: new Set() };

function $(id) { return document.getElementById(id); }
function getData() { return DATA.classes[state.cls][state.region].levels[state.rank][state.pen]; }
function getRegion() { return REGION_META[state.region] || {}; }

function tierColor(t) { return {S:"#22c55e",A:"#3b82f6",B:"#f59e0b",C:"#ef4444",D:"#9ca3af"}[t] || "#9ca3af"; }

function render() {
  const d = getData();
  const rm = getRegion();
  const root = $("root");
  let html = '';

  const rec = rm.recommended_cr != null ? rm.recommended_cr.toLocaleString() : "—";
  html += `<div class="card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
    <div>
      <h2 style="margin:0">${CLS_NAME[state.cls]} · ${rm.name || state.region} · rec CP ${rec} · ${RANK_LABEL[state.rank]} · Penalty ${state.pen}</h2>
      <p class="basis">Model expected values, not in-game verified</p>
    </div>
  </div>`;

  // ---- Toggle chips ----
  const allSkills = new Set();
  const allCharms = new Set();
  for (const s of ["packs","bosses","shielded"]) {
    for (const b of d[s].builds) {
      b.set.forEach(x => allSkills.add(x));
      b.charms.forEach(x => allCharms.add(x));
    }
  }

  // Skill chips
  const skillsWrap = $("skills-wrap");
  const skillChips = $("skill-chips");
  if (allSkills.size > 0) {
    skillsWrap.style.display = "block";
    skillChips.innerHTML = Array.from(allSkills).sort().map(sk => {
      const off = state.missing_skills.has(sk);
      return `<span class="chip ${off?'off':'on'}" onclick="toggleSkill('${sk}')">${sk}<span class="remove">${off?'+':'—'}</span></span>`;
    }).join('');
  } else {
    skillsWrap.style.display = "none";
  }

  // Charm chips
  const charmsWrap = $("charms-wrap");
  const charmChips = $("charm-chips");
  if (allCharms.size > 0) {
    charmsWrap.style.display = "block";
    charmChips.innerHTML = Array.from(allCharms).sort().map(ch => {
      const off = state.missing_charms.has(ch);
      return `<span class="chip ${off?'off':'on'}" onclick="toggleCharm('${ch}')">${ch}<span class="remove">${off?'+':'—'}</span></span>`;
    }).join('');
  } else {
    charmsWrap.style.display = "none";
  }

  // ---- Filtered builds per scenario ----
  html += `<h2>1 · Top Builds per Scenario</h2>`;
  for (const s of ["packs","bosses","shielded"]) {
    const builds = d[s].builds.filter(b => {
      return !b.set.some(sk => state.missing_skills.has(sk)) &&
             !b.charms.some(ch => state.missing_charms.has(ch));
    });
    html += `<div class="card"><h3>${SCENARIO_LABEL[s]}${builds.length === 0 ? ' <span style="color:#ef4444">— no builds match</span>' : ''}</h3>`;
    if (builds.length === 0) { html += `</div>`; continue; }
    html += `<table><thead><tr><th>#</th><th>Tier</th><th>Skills (cast order)</th><th>Charms</th><th>Score</th><th>Deaths</th><th>Dmg taken</th><th>HP cleared t4/t12</th></tr></thead><tbody>`;
    builds.slice(0,5).forEach((b,i) => {
      const sL3 = b.score_by_rank ? b.score_by_rank["9"] : b.score;
      const sL1 = b.score_by_rank ? b.score_by_rank["7"] : b.score;
      const sL0 = b.score;
      const gain = ((sL3/sL0 - 1)*100).toFixed(1);
      const tc = tierColor(b.tier);
      html += `<tr class="build-row">
        <td class="build-rank">${i+1}</td>
        <td><span class="tier tier-${b.tier}" style="background:${tc}">${b.tier}</span></td>
        <td class="build-skills">${b.order.join(" &gt; ")}</td>
        <td class="build-charms">${b.charms.join(", ")}</td>
        <td class="build-score">${sL0.toLocaleString()}<br><span style="font-size:0.75rem;color:var(--muted)">L1: ${sL1.toLocaleString()} · L3: ${sL3.toLocaleString()} (+${gain}%)</span></td>
        <td>${(b.death_rate*100).toFixed(0)}%</td>
        <td>${b.taken_pct_maxhp.toFixed(0)}%</td>
        <td>${b.hp_cleared_t4_pct.toFixed(0)}% / ${b.hp_cleared_t12_pct.toFixed(0)}%</td>
      </tr>`;
    });
    html += `</tbody></table>`;
    html += `<div style="margin-top:8px"><strong>Styles:</strong> ${Object.entries(d[s].styles).map(([st,b]) => `<span class="basis">${st}: ${b.order.join("+")} (${b.score.toLocaleString()})</span>`).join("  |  ")}</div></div>`;
  }

  // ---- All builds by tier (unfiltered reference) ----
  html += `<h2>2 · All Builds by Tier (reference)</h2>`;
  for (const s of ["packs","bosses","shielded"]) {
    html += `<div class="card"><h3>${SCENARIO_LABEL[s]}</h3>`;
    const byTier = {"S":[],"A":[],"B":[],"C":[],"D":[]};
    d[s].builds.forEach(b => byTier[b.tier].push(b));
    for (const t of ["S","A","B","C","D"]) {
      if (byTier[t].length === 0) continue;
      html += `<div style="margin:8px 0"><strong>${t} tier</strong> (${byTier[t].length} builds):</div>`;
      html += `<table><thead><tr><th>#</th><th>Skills (cast order)</th><th>Charms</th><th>Score</th><th>Deaths</th><th>Dmg taken</th><th>Charm default→best</th></tr></thead><tbody>`;
      byTier[t].slice(0,10).forEach((b,i) => {
        const cv = b.charm_variants;
        const charmGain = pc(100 * (cv.best_score / cv.default_score - 1));
        html += `<tr class="build-row">
          <td class="build-rank">${i+1}</td>
          <td class="build-skills">${b.order.join(" &gt; ")}</td>
          <td class="build-charms">${b.charms.join(", ")}</td>
          <td class="build-score">${f0(b.score)}</td>
          <td>${(100 * b.death_rate).toFixed(0)}%</td>
          <td>${b.taken_pct_maxhp.toFixed(0)}%</td>
          <td>${charmGain}</td>
        </tr>`;
      });
      html += `</tbody></table>`;
    }
    html += `</div>`;
  }

  html += `<div class="disclaimer"><strong>Caveats:</strong> (1) Stats scaled from your level-45 block (exponent 0.78) — approximate. (2) Charms at same rank as skills (assumed). (3) Mage skills usable by Sorcerer/Sage (assumed). (4) Warrior/Duelist/Knight/Arcanist not run — no stat block. (5) Healing free but competes for 4 slots. (6) Tier cut-offs assumed convention.</div>`;
  root.innerHTML = html;
}

function toggleSkill(sk) {
  if (state.missing_skills.has(sk)) state.missing_skills.delete(sk);
  else state.missing_skills.add(sk);
  render();
}
function toggleCharm(ch) {
  if (state.missing_charms.has(ch)) state.missing_charms.delete(ch);
  else state.missing_charms.add(ch);
  render();
}

$("cls").onchange = e => { state.cls = e.target.value; render(); };
$("region").onchange = e => { state.region = e.target.value; render(); };
$("pen").onchange = e => { state.pen = parseFloat(e.target.value); render(); };
$("rank").onchange = e => { state.rank = parseInt(e.target.value); render(); };

function f0(x) { return Math.round(x).toLocaleString("en-US"); }
function pc(x, d = 1) { return (x >= 0 ? "+" : "") + x.toFixed(d) + "%"; }

function exportCSV() {
  const d = getData();
  const rm = getRegion();
  let csv = "Region,Class,Scenario,Tier,Skills,Charms,Score,Deaths,DmgTaken\n";
  for (const s of ["packs","bosses","shielded"]) for (const b of d[s].builds) csv += `${rm.name},${CLS_NAME[state.cls]},${s},${b.tier},"${b.order.join(">")}","${b.charms.join(",")}",${b.score},${b.death_rate},${b.taken_pct_maxhp}\n`;
  const blob = new Blob([csv], {type:"text/csv"});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = `tier_${CLS_NAME[state.cls]}_${state.region}_r${state.rank}_p${state.pen}.csv`;
  a.click();
}

render();
</script>
</body>
</html>"""

# Replace Python placeholders
template = template.replace("__DATA_JSON__", data_json)
template = template.replace("__REGION_META_JSON__", region_meta_json)
template = template.replace("__CLS_NAME_JSON__", cls_name_json)
template = template.replace("__CLS_OPTIONS__", cls_options)
template = template.replace("__REGION_OPTIONS__", region_options)

with open("tier_dashboard.html", "w", encoding="utf-8") as f:
    f.write(template)

print("wrote tier_dashboard.html")
