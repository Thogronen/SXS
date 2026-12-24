"""Generate a test scenario JSON with monsters from decoded_monster_passives and verify element passive damage in engine_rules.mjs."""
import copy
import json
import os
import sqlite3
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SXS_SIM = os.path.join(ROOT, "sim_port", "data", "sxs_sim.json")
OUT_SCEN = os.path.join(ROOT, "sim_port", "data", "test_element_passives.json")
DB_PATH = os.path.join(ROOT, "data", "sxs.db")

PROPS = ["WindDamageReduce", "WaterDamageReduce", "FireDamageReduce", "LightDamageReduce", "DarkDamageReduce"]


def main():
    with open(SXS_SIM, "r", encoding="utf-8") as f:
        base = json.load(f)

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    samples = {}
    for row in cur.execute(f"SELECT monster_name, {', '.join(PROPS)} FROM decoded_monster_passives WHERE monster_name IN ('Voltjaw Beast', 'Bellflower') AND group_id = 0"):
        samples[row[0]] = {p: int(row[i + 1]) / 10000.0 for i, p in enumerate(PROPS)}
    con.close()

    test_data = copy.deepcopy(base)
    template_stage = copy.deepcopy(base["stages"]["Golem"])
    new_stages = {}
    for nm, mults in samples.items():
        st = copy.deepcopy(template_stage)
        st["kinds"][0]["name"] = nm
        for p, m in mults.items():
            st["kinds"][0]["stats"][p] = st["kinds"][0]["stats"].get(p, 204.0) * m
        new_stages[nm] = st
    test_data["stages"] = new_stages

    with open(OUT_SCEN, "w", encoding="utf-8") as f:
        json.dump(test_data, f, separators=(",", ":"))

    js_code = """
import fs from "fs";
import * as E from "./sim_port/rules/engine_rules.mjs";
const data = JSON.parse(fs.readFileSync("./sim_port/data/test_element_passives.json", "utf8"));
const rules = JSON.parse(fs.readFileSync("./sim_port/rules/out/rules_all.json", "utf8"));
const M = E.buildModel(data, rules);
const ids = data.search.ids;
for (const stage of Object.keys(data.stages)) {
  for (const [label, sk] of [["Light (Light of Dawn)", "Light of Dawn"], ["Fire (Fireball)", "Fireball"], ["Wind (Cyclone)", "Cyclone"], ["Water (Water Shot)", "Water Shot"]]) {
    const r = E.runFight(M, [ids[sk]], [], stage, 101, 12);
    console.log(stage, "|", label, "-> dealt:", Math.round(r[0]));
  }
}
"""
    res = subprocess.run(["node", "--input-type=module", "-e", js_code], cwd=ROOT, capture_output=True, text=True, check=True)
    print(res.stdout.strip())


if __name__ == "__main__":
    main()
