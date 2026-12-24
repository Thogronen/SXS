"""Extra tables loaded into data\\sxs.db by build_db.py (after strategy_tables.build).  Also runnable alone:
    python scripts\\extra_tables.py        # reloads all extra tables into the existing data\\sxs.db

AUTO-DISCOVERY: every data\\<name>.csv becomes table <name> (RENAME maps a few file names to decoded_* names; EXCLUDE lists
the CSVs that are not loaded).  To add a new export: have your script write data\\<name>.csv, rebuild.  Nothing to register.  Columns get INTEGER/REAL/TEXT by inspecting values
(empty cell -> NULL in numeric columns, '' in text columns).  A missing CSV is skipped with a warning (never crashes the build).
The three JSON-sourced decoded_* tables (arena, battle royale, autoplayer) come from add_decoded_to_db.load_json_tables.
Notes: notes\\db_build.md."""
import csv, os, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")

# CSV stem -> table name, where the table name differs from the file name (decoded_* naming kept for existing consumers)
RENAME = {"class_stats": "decoded_class_stats", "stat_breakpoints": "decoded_stat_breakpoints",
          "class_promotions": "decoded_class_promotions", "class_change_awards": "decoded_class_change_awards",
          "companion_adventure_tiers": "decoded_companion_adventure_tiers", "companion_adventure_nodes": "decoded_companion_adventure_nodes",
          "companion_talent_trees": "decoded_companion_talent_trees", "counter_skills": "decoded_counter_skills",
          "equip_suit_skills": "decoded_equip_suit_skills", "fantasia_floors": "decoded_fantasia_floors",
          "fantasia_rank_scale": "decoded_fantasia_rank_scale", "monster_element_passives": "decoded_monster_passives",
          "status_effects_decoded": "decoded_status_effects", "stage_stat_targets": "decoded_stage_stat_targets",
          "stat_skill_thresholds": "decoded_stat_skill_thresholds", "treasure_sources": "decoded_treasure_sources",
          "treasure_source_links": "decoded_treasure_source_links", "wish_drop_tables": "decoded_wish_drop_tables",
          "wishes_per_promotion": "decoded_wishes_per_promotion", "xp_thresholds": "decoded_xp_thresholds",
          "bed_exp_curve": "decoded_bed_exp_curve", "subrank_level_caps": "decoded_subrank_level_caps",
          "battle_engine_todos": "decoded_battle_engine_todos"}
# export scripts that write these as decoded_* themselves; the rebuild must use the same names
RENAME.update({n: "decoded_" + n for n in (
    "aeonic_gacha_pools",
    "aeonic_gacha_strategy",
    "astral_pact_levels",
    "crucible_rotation",
    "event_schedule",
    "home_furniture",
    "market_catalog",
    "market_guide_table",
    "mopup_realms",
    "pvp_skill_tiers",
    "season_primostar_config",
    "season_ranking_awards",
    "season_score_grades",
    "summon_stats",)})

# CSVs that are NOT loaded: already in the db, huge, input tables owned by strategy_tables, or not wanted yet
EXCLUDE = {"items", "strings_en_zh", "level_props", "game_names", "player_state", "commission_targets"}
EXCLUDE_PREFIX = ("pet_", "_")


def discover():
    """[(table, stem)] for every data\\*.csv not excluded, sorted by file name."""
    out = []
    for fn in sorted(os.listdir(DATA)):
        stem, ext = os.path.splitext(fn)
        if ext.lower() != ".csv" or stem in EXCLUDE or stem.startswith(EXCLUDE_PREFIX): continue
        out.append((RENAME.get(stem, stem), stem))
    # these are read under both the plain and the decoded_ name (pet_ files are otherwise excluded)
    for stem in ("class_region_tiers", "pet_scenarios", "shop_by_rank", "shop_value"):
        if os.path.exists(os.path.join(DATA, stem + ".csv")): out.append(("decoded_" + stem, stem))
    return out


def _kind(vals):
    k = "INTEGER"
    for v in vals:
        if v == "": continue
        if k == "INTEGER":
            try: int(v); continue
            except ValueError: k = "REAL"
        if k == "REAL":
            try: float(v); continue
            except ValueError: return "TEXT"
    return k


def _conv(v, k):
    if v == "": return "" if k == "TEXT" else None
    return int(v) if k == "INTEGER" else float(v) if k == "REAL" else v


def load_csv(con, table, path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rd = csv.reader(f); head = next(rd); rows = [r for r in rd if r]
    rows = [r + [""] * (len(head) - len(r)) for r in rows]
    kinds = [_kind([r[i] for r in rows]) for i in range(len(head))]
    con.execute(f'DROP TABLE IF EXISTS "{table}"')
    con.execute(f'CREATE TABLE "{table}" (' + ", ".join(f'"{h}" {k}' for h, k in zip(head, kinds)) + ")")
    con.executemany(f'INSERT INTO "{table}" VALUES ({",".join("?" * len(head))})',
                    [[_conv(r[i], kinds[i]) for i in range(len(head))] for r in rows])
    return len(rows)


def derive_equip_suits(con):
    """decoded_equip_suits = data\\equip_suits.csv + TbEquipAttributes* props (same logic as export_equip_suits_json.py, db only;
    that script also writes sim_port\\data\\equip_suits.json, which the build must not touch)."""
    import json
    props = {i: json.loads(p or "[]") for i, p in con.execute("SELECT Id, Props FROM TbEquipAttributesPropsInfo")}
    passv = dict(con.execute("SELECT Id, SkillId FROM TbEquipAttributesPassiveSkillInfo").fetchall())
    def scaled(i):
        o = {}
        for d in props.get(i, []):
            for k, v in d.items(): o[k] = o.get(k, 0.0) + v / 10000.0
        return o
    rows = []
    with open(os.path.join(DATA, "equip_suits.csv"), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            a2, a4 = int(r["Attr2_Id"]), int(r["Attr4_Id"])
            rows.append((int(r["SuitId"]), r["SuitName_en"], r["Ranks"], a2, json.dumps(scaled(a2)), a4, r["Type4"],
                         json.dumps(scaled(a4)), passv.get(a4, 0), r["Bonus2"], r["Bonus4"]))
    con.execute("DROP TABLE IF EXISTS decoded_equip_suits")
    con.execute("CREATE TABLE decoded_equip_suits (suit_id INT PRIMARY KEY, name TEXT, ranks TEXT, attr2_id INT, stats2 TEXT, attr4_id INT, type4 TEXT, stats4 TEXT, passive4_skill_id INT, bonus2_desc TEXT, bonus4_desc TEXT)")
    con.executemany("INSERT INTO decoded_equip_suits VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    return len(rows)


def load_wiki(con):
    """Shop wiki tables (data\\shop_wiki.db, built by shop_wiki.py) other than the kingdom_* ones, copied as wiki_<name>."""
    path = os.path.join(DATA, "shop_wiki.db")
    out = {}
    if not os.path.exists(path):
        return out, ["wiki_*: data\\shop_wiki.db missing (run scripts\\shop_wiki.py)"]
    con.commit(); con.execute("ATTACH DATABASE ? AS w", (path,))
    try:
        for (t,) in con.execute("SELECT name FROM w.sqlite_master WHERE type='table' AND name NOT LIKE 'kingdom_%'").fetchall():
            con.execute(f'DROP TABLE IF EXISTS main."wiki_{t}"')
            con.execute(f'CREATE TABLE main."wiki_{t}" AS SELECT * FROM w."{t}"')
            out["wiki_" + t] = con.execute(f'SELECT count(*) FROM main."wiki_{t}"').fetchone()[0]
        con.commit()
    finally:
        con.execute("DETACH DATABASE w")
    return out, []


def build(con):
    """Load every registry table. Returns (loaded {table: rows}, warnings [str])."""
    loaded, warn = {}, []
    # names owned by other build steps are never overwritten: Luban tables, all views, ledger/meta, strategy tables
    taken = {r[0] for r in con.execute("SELECT name FROM _tables")} | {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='view'")}
    taken |= {"_tables", "_columns", "strings", "links", "item_flows", "commission_groups", "commission_series", "commission_regions",
              "commission_partners", "commission_targets", "player_state"}
    for table, stem in discover():
        if table in taken:
            warn.append(f"{table}: name already used by the build, data\\{stem}.csv skipped (rename it or add to RENAME)"); continue
        path = os.path.join(DATA, stem + ".csv")
        if not os.path.exists(path):
            warn.append(f"{table}: data\\{stem}.csv missing (run its export script)"); continue
        try: loaded[table] = load_csv(con, table, path)
        except Exception as e: warn.append(f"{table}: {type(e).__name__}: {e}")
    try: loaded["decoded_equip_suits"] = derive_equip_suits(con)
    except Exception as e: warn.append(f"decoded_equip_suits: {type(e).__name__}: {e}")
    try:
        sys.path.insert(0, HERE)
        import add_decoded_to_db
        loaded.update(add_decoded_to_db.load_json_tables(con))
    except Exception as e:
        warn.append(f"decoded JSON tables (arena/battle royale/autoplayer): {type(e).__name__}: {e}")
    try:
        n, w = load_wiki(con); loaded.update(n); warn += w
    except Exception as e: warn.append(f"wiki_*: {type(e).__name__}: {e}")
    con.commit()
    for w in warn: print("extra_tables WARNING:", w)
    print(f"extra_tables: {len(loaded)} tables loaded, {len(warn)} warnings")
    return loaded, warn


if __name__ == "__main__":
    c = sqlite3.connect(os.path.join(DATA, "sxs.db")); build(c); c.close()
