"""Generate notes/class_tier_app.html in the style of notes/pet_app.html using simulated class_kit_sims.json."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIMS_JSON = os.path.join(ROOT, "sim_port", "data", "class_kit_sims.json")
OUT_HTML = os.path.join(ROOT, "notes", "class_tier_app.html")

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sword x Staff — Class &amp; Kit Tiers (Simulated)</title>
<style>
:root{--bg:#f6f4ef;--panel:#fff;--ink:#22201c;--dim:#6b665c;--line:#ddd8cc;--S:#c8452d;--A:#c98a12;--B:#3d7a5a;--C:#3a6ea8}
@media (prefers-color-scheme:dark){:root{--bg:#17161a;--panel:#211f25;--ink:#eeebe4;--dim:#a29d93;--line:#38353f;--S:#f0735c;--A:#e8b04a;--B:#6cbd93;--C:#72a8e0}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,sans-serif}
main{max-width:980px;margin:0 auto;padding:16px}
h1{font-size:22px;margin:4px 0}
p{color:var(--dim);margin:4px 0 12px}
.views{display:flex;margin:10px 0;border-bottom:2px solid var(--line);flex-wrap:wrap}
.views button{font:700 15px system-ui,sans-serif;background:none;border:0;border-bottom:3px solid transparent;margin-bottom:-2px;color:var(--dim);padding:8px 16px;cursor:pointer}
.views button[aria-pressed=true]{color:var(--ink);border-bottom-color:var(--ink)}
.bar{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
button.chip{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--panel);color:var(--ink);border-radius:999px;padding:5px 12px;cursor:pointer}
button.chip[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
section{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}
h2{font-size:16px;margin:0 0 8px}
h2 span{color:var(--dim);font-weight:400;font-size:13px}
.caps{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:8px;margin-top:8px}
.cap-box{border:1px solid var(--line);border-radius:8px;padding:8px 10px;font-size:13px}
.cap-box b{display:block;font-size:15px}
.cap-box span{color:var(--dim);font-size:12px}
.row{display:flex;gap:12px;align-items:flex-start;padding:10px 0;border-top:1px solid var(--line)}
.tier{font-weight:800;font-size:18px;width:36px;padding-top:6px;text-align:center;flex:none}
.t-S{color:var(--S)} .t-A{color:var(--A)} .t-B{color:var(--B)} .t-C{color:var(--C)}
.cards{flex:1;display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px}
.card{border:1px solid var(--line);border-radius:9px;padding:10px 12px}
.card-top{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.card-top b{font-size:15px}
.pct{font:700 13px system-ui,sans-serif}
.pos{color:#2f8f5b} .neg{color:#c0432f}
.sub{font-size:12px;color:var(--dim);margin:3px 0}
.targets{font-size:12px;margin-top:6px;padding-top:6px;border-top:1px dashed var(--line)}
.targets code{background:color-mix(in srgb,var(--ink) 8%,transparent);padding:1px 5px;border-radius:4px}
</style>
</head>
<body>
<main>
  <h1>Sword x Staff — Class &amp; Kit Tiers (Simulated)</h1>
  <p>Simulated via <code>engine_rules.mjs</code> (<code>rules_all.json</code>) on gear-backed region characters (<code>region_characters.json</code>). Ranked by DPS vs. the region-scenario average.</p>

  <div class="views" id="scenTabs"></div>
  <div class="bar" id="regBar"></div>

  <section>
    <h2 id="capTitle">Region Caps &amp; What They Mean</h2>
    <div class="caps" id="caps"></div>
  </section>

  <section>
    <h2 id="tierTitle">Class &amp; Kit Rankings</h2>
    <div id="tierRows"></div>
  </section>
</main>
<script>
const DATA = __DATA__;
const SCENS = [
  ["Packs", "Map Clear (Packs + Elites)"],
  ["Bosses", "Bosses (1v1)"],
  ["Events_DPS", "Events / Daily Bosses"],
  ["PvP_Arena", "PvP (Arena)"],
];
let curScen = "Packs";
let curReg = 1;

const scenTabs = document.getElementById("scenTabs");
SCENS.forEach(([id, label]) => {
  const b = document.createElement("button");
  b.textContent = label;
  b.setAttribute("aria-pressed", id === curScen);
  b.onclick = () => { curScen = id; [...scenTabs.children].forEach(x => x.setAttribute("aria-pressed", x === b)); render(); };
  scenTabs.appendChild(b);
});

const regBar = document.getElementById("regBar");
for (let r = 0; r < 8; r++) {
  const row = DATA.find(d => d.region_id === r);
  const b = document.createElement("button");
  b.className = "chip";
  b.textContent = `${r + 1} · ${row.island_name}`;
  b.setAttribute("aria-pressed", r === curReg);
  b.onclick = () => { curReg = r; [...regBar.children].forEach(x => x.setAttribute("aria-pressed", x === b)); render(); };
  regBar.appendChild(b);
}

function render() {
  const rows = DATA.filter(d => d.region_id === curReg && d.scenario === curScen);
  const r0 = rows[0];
  document.getElementById("capTitle").innerHTML = `${r0.island_name} Caps <span>(${r0.subrank}, median player Lv ${r0.level}, Map ${r0.map_id})</span>`;
  const gemNote = r0.equip_cap < 130 ? "Gems max Lv 12; sockets 1–4 open at Equip Lv 130+" : `Max Lv ${r0.gem_limit}; sockets open at 1/130/160/190/250`;
  document.getElementById("caps").innerHTML = `
    <div class="cap-box"><b>Skill Cap: ${r0.skill_cap}</b><span>Matches player Lv ${r0.level}</span></div>
    <div class="cap-box"><b>Equip Cap: ${r0.equip_cap}</b><span>Rank plateau (ahead of Lv ${r0.level})</span></div>
    <div class="cap-box"><b>Pet Cap: ${r0.pet_cap}</b><span>Top of sub-rank (4 slots)</span></div>
    <div class="cap-box"><b>Relic Cap: ${r0.relic_cap}</b><span>Sub-rank index (20 slots)</span></div>
    <div class="cap-box"><b>Gems: Lv ${r0.gem_limit}</b><span>${gemNote}</span></div>
  `;

  document.getElementById("tierTitle").innerHTML = `${r0.scenario_label} <span>— ${rows.length} class kits</span>`;
  const byTier = {};
  for (const t of ["S", "A", "B", "C"]) byTier[t] = rows.filter(x => x.tier === t);
  document.getElementById("tierRows").innerHTML = ["S", "A", "B", "C"].filter(t => byTier[t].length).map(t => `
    <div class="row">
      <div class="tier t-${t}">${t}</div>
      <div class="cards">${byTier[t].map(x => `
        <div class="card">
          <div class="card-top">
            <b>${x.kit_key.replace("_", " · ")} (${x.class_name})</b>
            <span class="pct ${x.pct_vs_avg >= 0 ? "pos" : "neg"}">${x.pct_vs_avg >= 0 ? "+" : ""}${x.pct_vs_avg}%</span>
          </div>
          <div class="sub">Sim DPS: <b>${x.dps.toLocaleString()}</b> (${x.dealt.toLocaleString()} in ${x.time_s}s)</div>
          <div class="sub"><b>Kit:</b> ${x.skills_desc}</div>
          <div class="sub"><b>Gear Sets:</b> ${x.suit_rec}</div>
          <div class="targets">
            <div><b>Aim for:</b> Crit <code>${x.target_crit_pct}%</code> (${x.gear_crit_needed_pct}% gear) · ${x.target_block_pct ? `Block <code>${x.target_block_pct}%</code> (${x.gear_block_needed_pct}% gear)` : `Block Pen <code>${x.target_block_pierce_pct}%</code>`}</div>
            <div><b>SPD steps:</b> <code>${x.spd_12t}</code> (12T) · <code>${x.spd_16t}</code> (16T)</div>
            <div class="sub" style="margin-top:4px">${x.stat_priority}</div>
          </div>
        </div>
      `).join("")}</div>
    </div>
  `).join("");
}
render();
</script>
</body>
</html>
"""


def main():
    data = json.load(open(SIMS_JSON, encoding="utf-8"))
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(TEMPLATE.replace("__DATA__", json.dumps(data)))
    print(f"Wrote {OUT_HTML} ({len(data)} rows)")


if __name__ == "__main__":
    main()
