"""Inject or update the 4 game modes (Bosses, Events_DPS, Packs, PvP_Arena) + Main/Sub-Slot group lineup + My Pets selector in notes/pet_app.html."""
import csv
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "data", "pet_scenarios.csv")
PET_STATS_JSON = os.path.join(ROOT, "sim_port", "data", "pet_stats.json")
HTML_PATH = os.path.join(ROOT, "notes", "pet_app.html")


def main():
    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8")))
    scen_data = [
        {
            "cls": r["Class"],
            "scen": r["Scenario"],
            "rank": int(r["Rank"]),
            "tier": r["Tier"],
            "pet": r["Pet"],
            "q": r["Quality"],
            "score": float(r["Score"]),
            "fast": float(r["FasterPct"]),
            "long": float(r["LongerPct"]),
        }
        for r in rows
    ]
    pet_stats = json.load(open(PET_STATS_JSON, encoding="utf-8"))
    sub_order = sorted(
        [{"pet": p["name"], "q": p["quality"], "role": p["role"], "atk50": p["atk_lv50"], "hp50": p["hp_lv50"], "unlock": p["unlock_pool"]}
         for p in pet_stats if not p["name"].startswith("DNT")],
        key=lambda x: (-x["atk50"], x["pet"]),
    )

    html = open(HTML_PATH, encoding="utf-8").read()

    modes_fn = f"""  const SCEN_ROWS = {json.dumps(scen_data)};
  const SUB_ORDER = {json.dumps(sub_order)};
  let scenMode = "Events_DPS", scenCls = "Sorcerer", scenMineOnly = false;
  function modes(out) {{
    const labels = [["Bosses", "Bosses (1v1)"], ["Events_DPS", "Events / Daily Bosses"], ["Packs", "Map Clear (Packs)"], ["PvP_Arena", "PvP (Arena)"]];
    const classes = ["Sorcerer", "Sage", "Warrior", "Mage"];
    const bar1 = el("div", {{ class: "ctl" }}, el("span", {{}}, "Mode"), el("div", {{ class: "bar" }}, labels.map(([k, l]) => {{
      const b = el("button", {{ class: "chip", "aria-pressed": String(k === scenMode) }}, l);
      b.onclick = () => {{ scenMode = k; draw(); }};
      return b;
    }})));
    const bar2 = el("div", {{ class: "ctl" }}, el("span", {{}}, "Class"), el("div", {{ class: "bar" }}, classes.map(c => {{
      const b = el("button", {{ class: "chip", "aria-pressed": String(c === scenCls) }}, c);
      b.onclick = () => {{ scenCls = c; draw(); }};
      return b;
    }})));
    const bar3 = el("div", {{ class: "ctl" }}, el("span", {{}}, "My Pets"), el("div", {{ class: "bar" }},
      [(() => {{ const b = el("button", {{ class: "chip", "aria-pressed": String(scenMineOnly) }}, `Filter: Only owned (${{OWN.size}})`); b.onclick = () => {{ scenMineOnly = !scenMineOnly; draw(); }}; return b; }})()]
      .concat(SUB_ORDER.map(p => {{
        const on = OWN.has(p.pet);
        const b = el("button", {{ class: "chip", "aria-pressed": String(on) }}, p.pet);
        b.onclick = () => {{ if (OWN.has(p.pet)) OWN.delete(p.pet); else OWN.add(p.pet); draw(); }};
        return b;
      }}))
    ));
    out.append(el("section", {{}}, bar1, bar2, bar3));

    const allList = SCEN_ROWS.filter(r => r.scen === scenMode && r.cls === scenCls).sort((a, b) => a.rank - b.rank);
    const list = scenMineOnly ? allList.filter(r => OWN.has(r.pet)) : allList;
    const bestMain = list[0];
    const subPool = (scenMineOnly ? SUB_ORDER.filter(p => OWN.has(p.pet)) : SUB_ORDER).filter(p => !bestMain || p.pet !== bestMain.pet).slice(0, 3);
    out.append(el("section", {{}},
      html("h2", `Recommended 4-Slot Group <span>Main (1.0x + skill) &amp; Sub-Slots 2–4 (0.5x stats)</span>`),
      html("p", bestMain
        ? `<b>Slot 1 (Main):</b> ${{bestMain.pet}} (Score ${{bestMain.score.toFixed(1)}}, +${{bestMain.fast.toFixed(1)}}% fast) &nbsp;&middot;&nbsp; <b>Slots 2–4 (Sub-slots):</b> ${{subPool.map(p => `${{p.pet}} (${{p.q}})`).join(", ") || "select at least 4 owned pets above"}}`
        : "No owned pets selected for this mode — toggle pets in My Pets above.")
    ));

    for (const t of ["S", "A", "B", "C"]) {{
      const sub = list.filter(r => r.tier === t);
      if (!sub.length) continue;
      out.append(el("section", {{}},
        html("h2", `Main Slot Tier ${{t}} <span>${{scenMode.replace("_", " ")}} &middot; ${{scenCls}}</span>`),
        el("div", {{ class: "icons" }}, sub.map(r => {{
          const p = PETS.find(x => x.name === r.pet);
          const col = p ? (QCOL[p.quality] || "#888") : "#888";
          return el("div", {{ class: "r", style: `--q:${{col}};width:118px;padding:6px;text-align:center` }},
            p ? el("img", {{ src: p.img }}) : el("div", {{}}),
            html("div", `<div class="nm"><b>${{r.pet}}</b></div><div style="font-size:11px;color:var(--dim)">#${{r.rank}} &middot; Score ${{r.score.toFixed(1)}}<br>+${{r.fast.toFixed(1)}}% fast / +${{r.long.toFixed(1)}}% long</div>`)
          );
        }}))
      ));
    }}

    out.append(el("section", {{}},
      html("h2", `Sub-Slots 2–4 Tier List (0.5x Stats) <span>Gold (5082 = 2.0x) &gt; Orange (5081 = 1.5x) &gt; Purple (5080 = 1.0x)</span>`),
      html("div", `<p style="font-size:13px">${{(scenMineOnly ? SUB_ORDER.filter(p => OWN.has(p.pet)) : SUB_ORDER).map((p, i) => `${{i + 1}}. <b>${{p.pet}}</b> (${{p.q}} ${{p.role}}, Lv50 ATK ${{p.atk50}} / HP ${{p.hp50}}${{p.unlock !== "standard" ? ", " + p.unlock : ""}})`).join("<br>")}}</p>`)
    ));
  }}
"""

    if "const SCEN_ROWS =" in html:
        html = re.sub(r"  const SCEN_ROWS = .*?(?=  // ------------------------------------------------------------ chrome)", modes_fn + "\n", html, flags=re.S)
    else:
        old_tabs = '[["tiers", "Tier list"], ["lineup", "Lineup"],'
        new_tabs = '[["tiers", "Tier list"], ["modes", "Game modes"], ["lineup", "Lineup"],'
        assert old_tabs in html, "tabs marker not found"
        html = html.replace(old_tabs, new_tabs, 1)

        old_dispatch = '({ tiers, invest, keepup, plan, unlocks, lineup: lineupView, feed: feedPlan })[view](out);'
        new_dispatch = '({ tiers, modes, invest, keepup, plan, unlocks, lineup: lineupView, feed: feedPlan })[view](out);'
        assert old_dispatch in html, "dispatch marker not found"
        html = html.replace(old_dispatch, new_dispatch, 1)

        marker = "  // ------------------------------------------------------------ chrome"
        assert marker in html, "chrome marker not found"
        html = html.replace(marker, modes_fn + "\n" + marker, 1)

    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated Game modes tab in {HTML_PATH} with My Pets selector + Main/Sub-Slot tiers")


if __name__ == "__main__":
    main()
