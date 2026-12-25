"""Build the spending-strategy runner: a private, patched copy of the planner in scripts/spend/work.
sim_port is only read. The model is built from the RELEASED data (data/public_root).

  python scripts/spend/setup.py            copy, patch, build models (mage, warrior) and the binary
"""
import json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(HERE, "work")
PUB = os.path.join(ROOT, "data", "public_root")


def p(*a):
    return os.path.join(*a)


def patch(path, old, new, count=1):
    text = open(path, encoding="utf-8").read()
    found = text.count(old)
    if found != count:
        sys.exit(f"patch anchor found {found} times, not {count}, in {path}: {old[:80]!r}")
    open(path, "w", encoding="utf-8", newline="\n").write(text.replace(old, new))


def copy():
    shutil.rmtree(p(WORK, "rust"), ignore_errors=True)
    shutil.rmtree(p(WORK, "data"), ignore_errors=True)
    os.makedirs(p(WORK, "rust"))
    for f in ("Cargo.toml", "Cargo.lock"):
        shutil.copy(p(ROOT, "sim_port", "rust", f), p(WORK, "rust", f))
    shutil.copytree(p(ROOT, "sim_port", "rust", "src"), p(WORK, "rust", "src"), ignore=shutil.ignore_patterns("bin"))
    os.makedirs(p(WORK, "data"))
    for f in os.listdir(p(PUB, "sim_port", "data")):
        if f.endswith(".json") and not f.startswith("sim_region"):
            shutil.copy(p(PUB, "sim_port", "data", f), p(WORK, "data", f))
    os.makedirs(p(WORK, "rust", "src", "bin"))
    shutil.copy(p(HERE, "runner.rs"), p(WORK, "rust", "src", "bin", "spend.rs"))
    shutil.copy(p(HERE, "spend.rs"), p(WORK, "rust", "src", "planner", "spend.rs"))


def patches():
    src = p(WORK, "rust", "src")
    f = p(src, "planner.rs")
    patch(f, "pub mod model;\n", "pub mod model;\npub mod spend;\n")
    patch(f, "fn on_offer(s: &State, o: &model::DawnOffer, bought: i64) -> Option<(f64, f64)> {\n",
          "fn on_offer(s: &State, o: &model::DawnOffer, bought: i64) -> Option<(f64, f64)> {\n    if let Some(x) = spend::on_offer(s, o, bought) { return x; }\n")
    patch(f, "        let roll = ((k + 1) as f64 * 0.618_033_988_749_895).fract();\n",
          "        let roll = spend::visit_roll(day, k).unwrap_or_else(|| ((k + 1) as f64 * 0.618_033_988_749_895).fract());\n")
    patch(f, "            let Some((mut price, mut count)) = on_offer(&s, o, bought[k]) else { continue };\n",
          "            if !spend::allowed(o) { continue; }\n            let Some((mut price, mut count)) = on_offer(&s, o, bought[k]) else { continue };\n            if !spend::price_ok(&s, o, price / count) { continue; }\n")
    patch(f, "            let score = s.worth(o.item).power * count / price;\n", "            let score = spend::score(&s, o, price / count).unwrap_or_else(|| s.worth(o.item).power * count / price);\n")
    patch(f, "        let (keep, why) = s.dawn_reserve(score, |s, i| s.worth(i));\n", "        let (keep, why) = if spend::fixed() { (s.hold(DAWN), String::new()) } else { s.dawn_reserve(score, |s, i| s.worth(i)) };\n")
    patch(f, "        if w.power > 0.0 { s.dawn_rate = score; }\n", "        if w.power > 0.0 { s.dawn_rate = w.power * count / price; }\n")
    patch(f, "if let Some((rate, dish, price)) = s.dish_offer().filter(", "if let Some((rate, dish, price)) = s.dish_offer().filter(|_| spend::dishes()).filter(")

    f = p(src, "planner", "decide.rs")
    patch(f, "        let t = (self.day + k) as f64;\n",
          "        if !crate::planner::spend::allowed(o) { return vec![]; }\n        if let Some(x) = crate::planner::spend::coming(self, o, k) { return x; }\n        let t = (self.day + k) as f64;\n")
    patch(f, "    /// Power at the goal one unit of `item` adds (see `goal_value`).\n",
          "    /// Power at the goal per tier 5 gem of `item`, judged `n` at a time.\n    pub(crate) fn gem_gain(&self, item: i64, n: f64) -> f64 {\n        let at = self.goal_state();\n        let mut t = at.0.clone_light();\n        t.give(item, n);\n        (t.power() - at.1).max(0.0) / n\n    }\n\n    /// Power at the goal one unit of `item` adds (see `goal_value`).\n")

    f = p(src, "planner", "walk.rs")
    patch(f, "    pub fn build(&self) -> Build {\n", """    /// Power at the goal per Mythic shard while the best dungeon has not yet given all five pieces.
    pub(crate) fn shard_worth(&self) -> f64 {
        let m = model();
        let Some(i) = (0..m.gear_dungeons.len()).filter(|&i| self.has_entered(m.gear_dungeons[i].map)).max_by_key(|&i| m.gear_dungeons[i].map) else { return 0.0 };
        if self.mythics[i] >= 5.0 { return 0.0; }
        let mut t = self.clone_light();
        t.mythics[i] = 5.0;
        t.gear_rev = stamp();
        (t.power() - self.power()).max(0.0) * self.goal_scale() / ((5.0 - self.mythics[i]) * 100.0)
    }

    pub fn build(&self) -> Build {
""")
    patch(f, "let gross = n * t.std;", "let gross = n * crate::planner::spend::sell_price(t);", 2)
    patch(f, "        let m = model();\n        let day = self.day;\n        for t in m.market.iter().filter(|t| t.kind == \"Gem\" && day >= t.opens) {",
          "        let m = model();\n        let day = self.day;\n        if crate::planner::spend::keeps_gems() { return; }\n        for t in m.market.iter().filter(|t| t.kind == \"Gem\" && day >= t.opens) {")
    patch(f, "                if t.std * (1.0 - tax / 100.0) * self.dawn_rate <= kept * price { break; }",
          "                if !crate::planner::spend::sell_all() && crate::planner::spend::sell_price(t) * (1.0 - tax / 100.0) * self.dawn_rate <= kept * price { break; }")
    patch(f, "                gross += t.std;\n", "                gross += crate::planner::spend::sell_price(t);\n")
    patch(f, "                if value > raw * self.dawn_rate && best.is_none_or(|b| value > b.0) { best = Some((value, k, rolla, if sold > eat { sale } else { 0.0 })); }",
          "                let now = crate::planner::spend::sell_all() && sale > raw && sale > 0.0;\n                let value = if now { 1e12 + sale } else { value };\n                if (now || value > raw * self.dawn_rate) && best.is_none_or(|b| value > b.0) { best = Some((value, k, rolla, if now || sold > eat { sale } else { 0.0 })); }")
    patch(f, "        if melted > 0.0 { for &(item, k) in &d.melt { self.give(item, k * melted); } }\n",
          "        if melted > 0.0 {\n            if crate::planner::spend::sells_shards() {\n                if let Some(&(item, _)) = d.melt.first() { let net = crate::planner::spend::shard_sale(item, melted); self.give(DAWN, net); self.sold += net; }\n            } else { for &(item, k) in &d.melt { self.give(item, k * melted); } }\n        }\n")

    patch(f, "            self.give(t.item, -n);\n            self.give(DAWN, net);\n", "            self.give(t.item, -n);\n            self.give(DAWN, net);\n            crate::planner::spend::count(0, net);\n")
    patch(f, "if sale > 0.0 { self.give(DAWN, sale); self.sold += sale; }", "if sale > 0.0 { self.give(DAWN, sale); self.sold += sale; crate::planner::spend::count(1, sale); }")
    patch(f, "            let net = gross * (1.0 - tax / 100.0);\n            self.give(DAWN, net);\n", "            let net = gross * (1.0 - tax / 100.0);\n            self.give(DAWN, net);\n            crate::planner::spend::count(2, net);\n")
    patch(f, "self.give(DAWN, net); self.sold += net; }", "self.give(DAWN, net); self.sold += net; crate::planner::spend::count(3, net); }")

    f = p(src, "planner", "model.rs")
    patch(f, 'const TEXT: &str = include_str!("../../../data/planner_model.json");',
          'static TEXT: std::sync::LazyLock<String> = std::sync::LazyLock::new(|| std::fs::read_to_string(std::env::var("SPEND_MODEL").expect("SPEND_MODEL")).expect("model"));')
    patch(f, "parse(TEXT)", "parse(&TEXT)")


def models():
    os.makedirs(p(WORK, "models"), exist_ok=True)
    mage = p(WORK, "models", "mage.json")
    exe = p(ROOT, "sim_port", "builder", "target", "release", "sxs-builder.exe")
    subprocess.run([exe, "build", PUB, mage], check=True)
    d = json.load(open(mage, encoding="utf-8"))
    warrior(d)
    json.dump(d, open(p(WORK, "models", "warrior.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


def warrior(d):
    """The planner only knows the Mage line. For a second class the Mage/Sorcerer entries are filled with the
    Warrior/Knight ones: class percentages and level curves, relic fight values, and four Warrior skills."""
    import sqlite3
    prof = d["prof"]
    a, b = prof["Zhanshi"], prof["Huwei"]
    prof["Zhanshi"], prof["Fashi"], prof["Shushi"] = prof["Fashi"], a, b
    modes = json.load(open(p(PUB, "scripts", "hub_design", "relics_modes.json"), encoding="utf-8"))
    for ours, theirs in (("Fashi", "Zhanshi"), ("Shushi", "Huwei")):
        d["relic_fight"][ours] = [modes.get(str(i), {}).get("bosses", {}).get(theirs, {}).get("r", {}) for i in range(8)]
    con = sqlite3.connect(p(PUB, "data", "sxs.db"))
    cols = [r[1] for r in con.execute("pragma table_info(TbSkillRankInfo)")]
    assert "Quality" in cols and "Rank" in cols, cols
    kit = []
    for sid, el, hits, area, each in [(10052, "None", 1, 4, False), (10014, "None", 4, 3, True), (10009, "None", 1, 1, False), (10011, "None", 3, 1, False)]:
        base = dict(d["kit"][0])
        fac, rp = skill_entry(con, sid)
        quality = con.execute("select Quality from TbItemInfo where ClassId=?", (sid,)).fetchone()[0]
        start = con.execute("select min(Rank) from TbSkillRankInfo where Quality=?", (quality,)).fetchone()[0]
        base.update(id=sid, el=el, n_hits=hits, area=area, each=each, fac=fac, rp=rp, start_rank=start)
        kit.append(base)
    d["kit"] = kit


def skill_entry(con, sid):
    """Damage factors and rank curve of a skill, from the rows the builder uses (TbSkillInfo, TbEntityProp)."""
    ec = con.execute("select EcEntityId from TbSkillInfo where ClassId=? limit 1", (sid,)).fetchone()[0]
    fac, rp = con.execute("select PropFactors, RankPropId from TbEntityProp where EntityId=? limit 1", (ec,)).fetchone()
    fac = {k: v for k, v in json.loads(fac).items() if k.startswith("Skill") or k == "CD"}
    return fac, rp


def build():
    subprocess.run(["cargo", "build", "--release", "--offline", "--bin", "spend", "-j", "6"], cwd=p(WORK, "rust"), check=True)


if __name__ == "__main__":
    copy()
    patches()
    if "--no-model" not in sys.argv:
        models()
    build()
