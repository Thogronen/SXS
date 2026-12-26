"""Completeness ledger for the unified fight engine (prep task A3, scout report section 3.4).

    python scripts\\ue_ledger.py          # writes notes\\ue_ledger.md
    python scripts\\test_ue_ledger.py     # fails while anything is neither handled nor left out

Items come from the game data: component types on the fight entities, the PropType enum plus the prop
table, stage types (enum plus TbStageInfo), stage status sets with their statuses, and temporary
effects. Verdicts: table rules below, then scripts\\ue_ledger_decisions.py. Read-only on game data.
"""
import collections, json, os, re, sqlite3, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import ue_ledger_decisions as D  # noqa: E402

HANDLED, LEFT, OPEN = "handled", "left out", "OPEN"
KINDS = ("component", "prop", "stage type", "stage status set", "stage status", "temporary effect")
# engine and exporter sources searched for prop names, and the engine each belongs to
PROP_SOURCES = [
    ("grid", "sim_port/rules/engine_rules.mjs"), ("grid", "sim_port/rust/src/rules_engine.rs"),
    ("grid", "sim_port/rules/extract_rules.py"), ("grid", "sim_port/rules/mechanics.py"),
    ("grid", "sim_port/rules/kit.py"), ("grid", "sim_port/rules/kit_lines.py"), ("grid", "sim_port/rules/summons.py"),
    ("grid", "sim_port/export_stage.py"), ("grid", "sim_port/monster_stats.py"),
    ("arena", "sim_port/rust/src/royale.rs"), ("arena", "scripts/royale_export.py"),
    ("arena", "sim_port/rust/src/rules_engine/guest.rs"), ("timeline", "sim_port/rust/src/battle.rs"),
]
_files = {}


def path(*p):
    return os.path.join(ROOT, *p)


def lines(rel):
    if rel not in _files:
        with open(path(rel), encoding="utf-8", errors="replace") as fh:
            _files[rel] = fh.read().split("\n")
    return _files[rel]


def find(rel, rx):
    r = re.compile(rx)
    for n, line in enumerate(lines(rel), 1):
        if r.search(line):
            return n
    return None


class Ledger:
    def __init__(self):
        self.rows = []          # (kind, name, verdict, detail, use)
        self.broken = []        # decisions that no longer match code or data

    def add(self, kind, name, verdict, detail, use=""):
        self.rows.append((kind, name, verdict, detail, use))

    def evidence(self, kind, name, refs):
        out = []
        for engine, rel, rx in refs:
            n = find(rel, rx)
            if n is None:
                self.broken.append("%s %s: no match for %r in %s" % (kind, name, rx, rel))
            else:
                out.append("%s `%s:%d`" % (engine, rel, n))
        return "; ".join(out)

    def stale(self, kind, decided, universe):
        for name in sorted(set(decided) - set(universe)):
            self.broken.append("%s %s: decided but not in the game data" % (kind, name))

    # ------------------------------------------------------------ components
    def components(self):
        count = collections.Counter()
        with open(path("data", "entities", "fight_entities_current.jsonl"), encoding="utf-8") as fh:
            for line in fh:
                count.update(json.loads(line)["comps"].keys())
        for name, n in sorted(count.items()):
            refs = D.COMPONENT_HANDLED.get(name)
            use = "%d entities" % n
            if sum(name in t for t in (D.COMPONENT_HANDLED, D.COMPONENT_LEFT_OUT, D.COMPONENT_OPEN)) > 1:
                self.broken.append("component %s: more than one verdict" % name)
            if name in D.COMPONENT_OPEN:
                self.add("component", name, OPEN, D.COMPONENT_OPEN[name], use)
            elif refs:
                detail = self.evidence("component", name, refs)
                self.add("component", name, HANDLED if detail else OPEN, detail or "evidence gone", use)
            elif name in D.COMPONENT_LEFT_OUT:
                self.add("component", name, LEFT, D.COMPONENT_LEFT_OUT[name], use)
            else:
                self.add("component", name, OPEN, "no engine reads it and no decision", use)
        for table in (D.COMPONENT_HANDLED, D.COMPONENT_LEFT_OUT, D.COMPONENT_OPEN):
            self.stale("component", table, count)

    # ------------------------------------------------------------ props
    def props(self, db):
        enum = re.findall(r"^\s*(\w+) = \d+", "\n".join(lines("decompiled/src_Console/Common/PropType.cs")), re.M)
        battle = {r[0]: r[1] for r in db.execute("select PropType, IsBattleProp from TbPropCfgInfo")}
        names = [n for n in dict.fromkeys(enum + sorted(battle)) if n != "None"]
        formula = set(re.findall(r"PropType\.(\w+)",
                                 "\n".join(lines("decompiled/src_Console/Common/BattleFormulaHandler.cs"))))
        used = collections.defaultdict(set)     # prop name -> tables that mention it
        wanted = set(names)
        for (table,) in db.execute("select name from sqlite_master where type='table'").fetchall():
            if table.startswith("_") or table in ("TbPropCfgInfo", "strings", "links", "item_flows"):
                continue
            cols = [c[1] for c in db.execute('pragma table_info("%s")' % table)]
            for row in db.execute('select * from "%s"' % table):
                for col, v in zip(cols, row):
                    if isinstance(v, str) and len(v) < 100000 and not col.endswith(("_en", "_zh")):
                        for w in re.findall(r'[A-Za-z]\w+', v):
                            if w in wanted:
                                used[w].add(table)
        words = {}
        for engine, rel in PROP_SOURCES:
            for n, line in enumerate(lines(rel), 1):
                for w in re.findall(r"[A-Za-z_]\w*", line):
                    if w in wanted:
                        words.setdefault(w, {}).setdefault(engine, "`%s:%d`" % (rel, n))
        for name in names:
            tables = used.get(name, set())
            use = ", ".join(x for x in (("formula" if name in formula else ""),
                                        ("%d tables" % len(tables) if tables else "")) if x) or "unused"
            if name in D.PROP_OPEN:
                self.add("prop", name, OPEN, D.PROP_OPEN[name], use)
            elif name in D.PROP_HANDLED:
                self.add("prop", name, HANDLED, D.PROP_HANDLED[name], use)
            elif name in D.PROP_LEFT_OUT:
                self.add("prop", name, LEFT, D.PROP_LEFT_OUT[name], use)
            elif name in words:
                self.add("prop", name, HANDLED, "; ".join("%s %s" % kv for kv in sorted(words[name].items())), use)
            elif name.startswith("HangUp"):
                self.add("prop", name, LEFT, "idle (hang-up) income, not a fight input", use)
            elif name not in formula and not battle.get(name, 0):
                self.add("prop", name, LEFT, "not a battle prop (TbPropCfgInfo.IsBattleProp) and the battle formula "
                         "never reads it: idle income, rewards or account totals", use)
            elif name not in formula and not tables:
                self.add("prop", name, LEFT, "no table carries it and the battle formula never reads it", use)
            elif name.startswith(("Base", "System")):
                self.add("prop", name, OPEN, "account stat sum: needs the account-to-unit builder (task A5)", use)
            elif name.startswith("EquipSpecialParam"):
                self.add("prop", name, OPEN, "per-item placeholder that status settings point at; no engine names it", use)
            else:
                self.add("prop", name, OPEN, "read by the battle formula, named by no engine" if name in formula
                         else "battle prop used by %s, named by no engine" % ", ".join(sorted(tables)[:3]), use)
        self.stale("prop", D.PROP_OPEN, names)

    # ------------------------------------------------------------ stage status
    def statuses(self, db):
        cols = [c[1] for c in db.execute("pragma table_info(TbFightStageStatusInfo)") if not c[1].endswith("_en")]
        sets = {}
        for row in db.execute("select %s from TbFightStageStatusInfo" % ",".join(cols)):
            r = dict(zip(cols, row))
            ids = set()
            for col in cols:
                if col.endswith("Status") and col != "ViewStatusBlackList":
                    v = json.loads(r[col] or "null")
                    for lst in (v.values() if isinstance(v, dict) else [v or []]):
                        ids.update(lst)
            sets[r["ClassId"]] = sorted(ids)
        use = collections.defaultdict(list)
        for s, t, n in db.execute("select Status, Type, count(*) from TbStageInfo where Status<>0 group by 1,2"):
            use[s].append("%s %d" % (t, n))
        for (s,) in db.execute("select distinct BuffId from TbActivityFestivalBossNpcInfo"):
            use[s].append("festival boss companion buff")
        for s in use:
            if s and s not in sets:
                self.broken.append("stage status %s is used but has no set" % s)
        set_verdict = {}
        with open(path("sim_port", "rules", "out", "rules_db.json"), encoding="utf-8") as fh:
            built = json.load(fh).get("stage_sets", {})          # what both rules engines apply (extract_rules.stage_sets)
        for sid, ids in sorted(sets.items()):
            u = ", ".join(use.get(sid, [])) or "no stage or buff table"
            if not use.get(sid):
                verdict, detail = LEFT, "no stage or buff table points at it (retired or server-picked)"
            elif not ids:
                verdict, detail = LEFT, "the set holds no status"
            else:
                e = built.get(str(sid))
                if e is None:
                    verdict, detail = OPEN, "no engine reads it; statuses %s" % ", ".join(map(str, ids))
                elif e.get("unsupported"):
                    verdict, detail = OPEN, "not built by the engines: %s" % "; ".join(e["unsupported"])
                else:
                    verdict, detail = HANDLED, "grid: built as stage variant name@%d, in Rust and JS%s" % (sid, " (companions are not fought by the engines)" if e.get("no_companions") else "")
            set_verdict[sid] = verdict
            self.add("stage status set", str(sid), verdict, detail, u)
        owners = collections.defaultdict(list)
        for sid, ids in sets.items():
            for i in ids:
                owners[i].append(sid)
        for i, sids in sorted(owners.items()):
            u = "sets %s" % ", ".join(map(str, sorted(sids)))
            if all(set_verdict[s] == LEFT for s in sids):
                self.add("stage status", str(i), LEFT, "only in sets nothing points at", u)
            elif all(set_verdict[s] in (LEFT, HANDLED) for s in sids):
                self.add("stage status", str(i), HANDLED, "grid: applied through its stage set, in Rust and JS", u)
            else:
                self.add("stage status", str(i), OPEN, "a set that gives it is not fully built (arena and Battle Royale "
                         "type some of these numbers by hand)", u)
        return sets, set_verdict

    def effects(self, db):
        with open(path("sim_port", "rules", "out", "rules_db.json"), encoding="utf-8") as fh:
            built = json.load(fh).get("effects", {})          # extract_rules.status_effects
        for cid, fight, scopes in db.execute("select ClassId, FightStatusIds, Scopes from TbStatusEffectInfo order by 1"):
            if not json.loads(fight or "[]"):
                self.add("temporary effect", str(cid), LEFT, "no fight status: map only", "scopes %s" % scopes)
            elif str(cid) in built and not built[str(cid)].get("partial"):
                self.add("temporary effect", str(cid), HANDLED, "both engines: whole-battle statuses from the table (opts.effects); not checked in game", "scopes %s" % scopes)
            else:
                self.add("temporary effect", str(cid), OPEN, "no engine reads TbStatusEffectInfo; fight statuses %s" % fight,
                         "scopes %s" % scopes)

    # ------------------------------------------------------------ stage types
    def stage_types(self, db, sets, set_verdict):
        enum = re.findall(r"^\s*(\w+) = \d+", "\n".join(lines("decompiled/src_Console/Common/StageType.cs")), re.M)
        with open(path("sim_port", "data", "monster_stats.json"), encoding="utf-8") as fh:
            built = {int(s) for s in json.load(fh)["stages"]}
        rows = collections.defaultdict(list)
        q = "select Id, Type, WaveArrayIds, Status, MaxPlayerAmount, JoinInMiddle, SupportTeam from TbStageInfo"
        for sid, t, waves, status, players, join, team in db.execute(q):
            rows[t or "None"].append((sid, len(json.loads(waves or "[]")), status, players or 0, join, team))
        names = list(dict.fromkeys(enum + sorted(rows)))
        arena = find("sim_port/rust/src/royale.rs", r"HP_SCALE")
        for t in names:
            have = rows.get(t, [])
            use = "%d stages" % len(have)
            if not have:
                self.add("stage type", t, LEFT, "no stage of this type in TbStageInfo", use)
                continue
            if t in D.STAGE_TYPE_LEFT_OUT:
                self.add("stage type", t, LEFT, D.STAGE_TYPE_LEFT_OUT[t], use)
                continue
            gaps = []
            waved = sum(1 for r in have if r[1])
            ok = sum(1 for r in have if r[0] in built)
            if not waved:
                gaps.append("no monsters placed by the table (players or server fill it)")
            elif ok < waved:
                gaps.append("%d of %d monster stages have stats to build" % (ok, waved))
            multi = sum(1 for r in have if r[1] > 1)
            if multi:
                gaps.append("%d with several waves (grid engine has none)" % multi)
            unread = sorted({r[2] for r in have if r[2] and set_verdict.get(r[2]) not in (LEFT, HANDLED)})
            if unread:
                gaps.append("status sets %s unread" % ", ".join(map(str, unread)))
            party = sum(1 for r in have if r[3] > 1)
            if party:
                gaps.append("%d for more than one player" % party)
            join = sum(1 for r in have if r[4])
            if join:
                gaps.append("%d allow joining midway" % join)
            team = sum(1 for r in have if r[5])
            if team:
                gaps.append("%d let a team in (no engine plays several players)" % team)
            if t in D.STAGE_TYPE_NEEDS:
                gaps.append(D.STAGE_TYPE_NEEDS[t])
            if t in D.STAGE_TYPE_NOTE:
                gaps.append(D.STAGE_TYPE_NOTE[t])
            if t == "BattleRoyale" and arena:
                gaps.append("runs in royale.rs with typed scales `sim_port/rust/src/royale.rs:%d`" % arena)
            if gaps:
                self.add("stage type", t, OPEN, "; ".join(gaps), use)
            else:
                self.add("stage type", t, HANDLED, "grid: every stage builds (`sim_port/export_stage.py:%d`), one wave, "
                         "solo, any stage rules built" % find("sim_port/export_stage.py", r"^def stage\("), use)
        for table in (D.STAGE_TYPE_LEFT_OUT, D.STAGE_TYPE_NOTE, D.STAGE_TYPE_NEEDS):
            self.stale("stage type", table, names)


def build():
    led = Ledger()
    db = sqlite3.connect("file:%s?mode=ro" % path("data", "sxs.db").replace("\\", "/"), uri=True)
    led.components()
    led.props(db)
    sets, verdicts = led.statuses(db)
    led.effects(db)
    led.stage_types(db, sets, verdicts)
    db.close()
    return led


def report(led):
    n = collections.Counter((r[0], r[2]) for r in led.rows)
    out = ["# Completeness ledger (unified engine prep A3, generated by scripts\\ue_ledger.py, do not edit)", "",
           "Verdicts live in `scripts\\ue_ledger_decisions.py`; `python scripts\\test_ue_ledger.py` fails while "
           "anything is OPEN.", "",
           "- **handled**: a code path in an engine or exporter reads it. This is per type, not proof that every "
           "entity using it is right (see skill_coverage.md, class_coverage.md). Prop verdicts rest on a name match.",
           "- **left out**: deliberately not modelled, with the reason.",
           "- **OPEN**: neither. Includes partial handling. This is what is unaccounted for.", "",
           "Not covered here: unmodelled parts of single monster variants (task A4), account stat sources (A5), "
           "hand-set rows (A6).", "", "## Totals", "", "| Kind | Items | Handled | Left out | OPEN |", "|---|---|---|---|---|"]
    for k in KINDS:
        out.append("| %s | %d | %d | %d | %d |" % (k, sum(n[k, v] for v in (HANDLED, LEFT, OPEN)),
                                                   n[k, HANDLED], n[k, LEFT], n[k, OPEN]))
    out += ["", "Decisions that no longer match code or data: %s" % (led.broken or "none")]
    for verdict, title in ((OPEN, "OPEN (unaccounted for)"), (HANDLED, "Handled"), (LEFT, "Left out")):
        out += ["", "## %s" % title]
        for k in KINDS:
            rows = [r for r in led.rows if r[0] == k and r[2] == verdict]
            if not rows:
                continue
            out += ["", "### %s (%d): %s" % (verdict, len(rows), k), ""]
            if verdict == OPEN and k in ("temporary effect", "stage status"):
                groups = collections.defaultdict(list)
                for r in rows:
                    groups[r[3].split("; fight statuses")[0]].append(r[1])
                out += ["- %s: %s" % (why, ", ".join(ids)) for why, ids in groups.items()]
                continue
            out += ["| Item | Used by | %s |" % ("Where" if verdict == HANDLED else "Why"), "|---|---|---|"]
            out += ["| %s | %s | %s |" % (r[1], r[4], r[3].replace("|", "/")) for r in rows]
    return "\n".join(out) + "\n"


def main():
    led = build()
    with open(path("notes", "ue_ledger.md"), "w", encoding="utf-8") as fh:
        fh.write(report(led))
    n = collections.Counter((r[0], r[2]) for r in led.rows)
    for k in KINDS:
        print("%-18s handled %3d  left out %3d  OPEN %3d" % (k, n[k, HANDLED], n[k, LEFT], n[k, OPEN]))
    for b in led.broken:
        print("BROKEN", b)


if __name__ == "__main__":
    main()
