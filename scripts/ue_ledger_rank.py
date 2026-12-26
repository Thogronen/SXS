"""Rank the OPEN items of the completeness ledger by which fights reach them, each with its reason.

    python scripts\\ue_ledger_rank.py     # writes notes\\ue_ledger_ranked.md

Reach is traced from the tables: a skill, monster, stage or effect points at fight entities, those point at
further entities (any entity id of 10000 or more inside a component), and an item is reached when one of them
carries it. Props are traced by the tables that name them. Read-only on game data.
"""
import collections, json, os, re, sqlite3, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "scripts"), os.path.join(ROOT, "sim_port")]
import royale_export as R   # noqa: E402  (component decoder)
import ue_ledger as L       # noqa: E402

USER_CLASS = "Sorcerer"     # the user's class (class_skill_pools.json key)
TIERS = (
    "Your Sorcerer Techniques and your own unit",
    "Things you can equip or bring (gear, relics, Fantomons, companions, food, account stats)",
    "Everyday map fights (Main, dungeon, material and other solo stages)",
    "Other players (other classes' skills, PvP and team modes)",
    "Shared bosses",
    "Other modes (events, story, companion adventure, minigames)",
    "Nothing traced",
)
YOURS, BRING, DAILY, PLAYERS, BOSSES, OTHER, NONE = range(7)
SHARED = {"JointStrike", "DemonBattlefield", "MapDemonBattle", "VoidFissure", "LegionBoss", "DemonKing",
          "ActivityFestivalBoss"}
GROUP_TABLES = (  # table name prefix -> (tier, what it is)
    ("TbTreasure", BRING, "relics"), ("TbEquip", BRING, "gear"), ("decoded_equip", BRING, "gear sets"),
    ("equip_", BRING, "gear sets"), ("TbPet", BRING, "Fantomons"), ("TbNpc", BRING, "companions"),
    ("decoded_companion", BRING, "companions"), ("TbCooking", BRING, "cooking"), ("TbProfession", BRING, "class levels"),
    ("TbMonster", DAILY, "monster stats"), ("TbStage", OTHER, "stage rows"),
    ("TbSummon", DAILY, "summoned monster stats"), ("decoded_monster", DAILY, "monster stats"),
)
# tables that define props or give defaults rather than hand one to anyone
NOT_A_SOURCE = {"TbLevelPropDefaultValue", "TbGameSettings", "TbEntityProp", "decoded_status_effects", "TbSkillInfo",
                "decoded_stat_skill_thresholds"}


def ints(v):
    if isinstance(v, bool):
        return
    if isinstance(v, int):
        yield v
    elif isinstance(v, str) and v.isdigit():
        yield int(v)
    elif isinstance(v, dict):
        for k, x in v.items():
            yield from ints(k)
            yield from ints(x)
    elif isinstance(v, (list, tuple)):
        for x in v:
            yield from ints(x)


def arr(text):
    return json.loads(text or "[]") or []


class Reach:
    def __init__(self, db):
        self.db = db
        with open(L.path("data", "entities", "fight_entities_current.jsonl"), encoding="utf-8") as fh:
            rows = [json.loads(line) for line in fh]
        self.ent = {d["id"]: d["comps"] for d in rows}
        self.characters = [d["id"] for d in rows if d["file"].startswith("FightCharacter")]
        R.ENT.clear()
        R.ENT.update(self.ent)
        self.names = dict(db.execute("select id, name from items"))
        self.monsters = {m: (t, n) for m, t, n in db.execute("select Id, TempEntityId, Memo_en from TbMonsterInfo")}
        self.skills = {}
        for row in db.execute("select ClassId, EcEntityId, DirectionEcEntityId, RandomSkillEntityId, "
                              "PassiveStatusIdList, UserType from TbSkillInfo"):
            roots = [x for v in row[1:4] for x in ints(v)] + arr(row[4])
            self.skills[row[0]] = (roots, row[5])
        self.groups = {(m, g): arr(a) + arr(p) for m, g, a, p in db.execute(
            "select MonsterId, GroupNo, ActiveSkills, PassiveSkills from TbMonsterGroupInfo")}
        self.links, self.seen = {}, {}
        self.props = collections.defaultdict(set)       # entity id -> prop names it gives (TbEntityProp)
        for eid, text in db.execute("select EntityId, PropFactors from TbEntityProp"):
            self.props[eid].update(re.findall(r"[A-Za-z]\w+", text or ""))
        self.monster_props = collections.defaultdict(set)
        for mid, a, b in db.execute("select MonsterId, PropCfg, ExtraProps from TbMonsterGroupInfo"):
            self.monster_props[mid].update(re.findall(r"[A-Za-z]\w+", "%s %s" % (a, b)))
        self.prop = collections.defaultdict(lambda: collections.defaultdict(dict))  # prop -> tier -> {user: level}
        self.comp = collections.defaultdict(lambda: collections.defaultdict(dict))  # comp -> tier -> {user: level}

    def next(self, eid):
        if eid not in self.links:
            out = set()
            for name, v in self.ent[eid].items():
                if isinstance(v, dict) and "_raw" in v:
                    v = R.dec(eid, name)
                for x in ints(v):
                    if x >= 10000 and x in self.ent:
                        out.add(x)
                    elif "Summon" in name and x in self.monsters:
                        out.update(self.monster_roots(x, 0))
            self.links[eid] = out - {eid}
        return self.links[eid]

    def monster_roots(self, mid, group):
        roots = [self.monsters[mid][0]]
        for sid in self.groups.get((mid, group), self.groups.get((mid, 0), [])):
            roots += self.skills.get(sid, ([],))[0]
        return [r for r in roots if r in self.ent]

    def closure(self, roots):
        key = tuple(sorted({r for r in roots if r in self.ent}))
        if key not in self.seen:
            done, todo = set(), list(key)
            while todo:
                e = todo.pop()
                if e not in done:
                    done.add(e)
                    todo += self.next(e)
            self.seen[key] = ({c for e in done for c in self.ent[e]},
                              {p for e in done for p in self.props.get(e, ())})
        return self.seen[key]

    def use(self, roots, tier, who, level=0):
        comps, props = self.closure(roots)
        for table, names in ((self.comp, comps), (self.prop, props)):
            for c in names:
                d = table[c][tier]
                d[who] = min(level, d.get(who, level))

    def mode_tier(self, stage_type, pvp, everyday):
        if stage_type in SHARED:
            return BOSSES
        if stage_type in pvp:
            return PLAYERS
        if stage_type in everyday:
            return DAILY
        return OTHER

    def trace(self):
        db = self.db
        scopes = {i: set(arr(t)) for i, t in db.execute("select Id, StageTypes from TbStatusEffectScopeInfo")}
        pvp, everyday = scopes[1], scopes[2] | scopes[4]
        with open(L.path("sim_port", "data", "class_skill_pools.json"), encoding="utf-8") as fh:
            mine = set(json.load(fh)[USER_CLASS])
        for sid, (roots, user) in self.skills.items():
            name = R.skill_name(sid)
            if sid in mine:
                self.use(roots, YOURS, name)
            elif user == "Player":
                self.use(roots, PLAYERS, name)
            elif user == "Equip":
                self.use(roots, BRING, "gear skill " + name)
            elif user == "Pet":
                self.use(roots, BRING, "Fantomon skill " + name)
        for eid in self.characters:
            self.use([eid], YOURS, "your character unit")
        for (cid, eid) in db.execute("select ClassId, FightEntityClassId from TbPetInfo"):
            self.use([eid], BRING, "Fantomon " + self.names.get(cid, str(cid)))
        for a, p in db.execute("select ActiveSkills, PassiveSkills from TbNpcProfessionDetailInfo"):
            for sid in arr(a) + arr(p):
                self.use(self.skills.get(sid, ([],))[0], BRING, "companion skill " + R.skill_name(sid))
        # stages: monsters, the map entity, the stage status set
        sets = {}
        cols = [c[1] for c in db.execute("pragma table_info(TbFightStageStatusInfo)") if not c[1].endswith("_en")]
        for row in db.execute("select %s from TbFightStageStatusInfo" % ",".join(cols)):
            r = dict(zip(cols, row))
            sets[r["ClassId"]] = sorted({x for c in cols if c.endswith("Status") and c != "ViewStatusBlackList"
                                         for v in [json.loads(r[c] or "null")]
                                         for x in ints(list(v.values()) if isinstance(v, dict) else v or [])
                                         if x >= 10000})
        set_use = collections.defaultdict(lambda: collections.defaultdict(dict))
        for stype, waves, game, group, level, status in db.execute(
                "select Type, WaveMonsterIds, GameId, MonsterGroupNo, Level, Status from TbStageInfo"):
            tier = self.mode_tier(stype, pvp, everyday)
            level = int(float(level or 0))
            for mid in {m for wave in arr(waves) for m in ints(wave) if m in self.monsters}:
                who = "%s (%s)" % (self.monsters[mid][1] or "monster %d" % mid, stype)
                self.use(self.monster_roots(mid, group or 0), tier, who, level)
                for p in self.monster_props.get(mid, ()):
                    d = self.prop[p][tier]
                    d[who] = min(level, d.get(who, level))
            self.use([int(game or 0)], tier, "%s map" % stype, level)
            if status in sets:
                self.use(sets[status], tier, "%s stage rule" % stype, level)
                d = set_use[status][tier]
                d[stype] = d.get(stype, 0) + 1
        for (s,) in db.execute("select distinct BuffId from TbActivityFestivalBossNpcInfo"):
            if s in sets:
                self.use(sets[s], BOSSES, "festival boss companion buff")
                set_use[s][BOSSES]["festival boss buff"] = 1
        effects = {}
        for cid, fight, sc in db.execute("select ClassId, FightStatusIds, Scopes from TbStatusEffectInfo"):
            types = set().union(*[scopes.get(i, set()) for i in arr(sc)] or [set()])
            tiers = {self.mode_tier(t, pvp, everyday) for t in types}
            effects[str(cid)] = (tiers, types)
            if arr(fight):
                self.use(arr(fight), BRING, "a temporary buff")
        return sets, set_use, effects


def named(users, limit=2):
    """'A, B, C and 9 more', earliest level first."""
    order = sorted(users, key=lambda u: (users[u], u))
    text = ", ".join(order[:limit])
    if len(order) > limit:
        text += " and %d more" % (len(order) - limit)
    low = users[order[0]]
    return text + (" (from stage level %d)" % low if low > 1 else "")


def rank():
    led = L.build()
    db = sqlite3.connect("file:%s?mode=ro" % L.path("data", "sxs.db").replace("\\", "/"), uri=True)
    reach = Reach(db)
    sets, set_use, effects = reach.trace()
    wanted = {r[1] for r in led.rows if r[0] == "prop" and r[2] == L.OPEN}
    prop_tables = collections.defaultdict(set)
    for (table,) in db.execute("select name from sqlite_master where type='table'").fetchall():
        if table.startswith("_") or table in ("TbPropCfgInfo", "TbEntityProp", "strings", "links",
                                                  "item_flows"):
            continue
        for row in db.execute('select * from "%s"' % table):
            for v in row:
                if isinstance(v, str) and len(v) < 100000:
                    for w in re.findall(r"[A-Za-z]\w+", v):
                        if w in wanted:
                            prop_tables[w].add(table)
    status_sets = collections.defaultdict(list)
    for sid, ids in sets.items():
        for i in ids:
            status_sets[str(i)].append(sid)

    out = []        # (kind, name, tier, weight, why ranked, why open)
    for kind, name, verdict, detail, _use in led.rows:
        if verdict != L.OPEN:
            continue
        tiers, weight = {}, 0
        if kind == "component":
            for t, users in reach.comp.get(name, {}).items():
                tiers[t] = named(users)
                weight += len(users)
        elif kind == "prop":
            found = collections.defaultdict(list)
            for t, users in reach.prop.get(name, {}).items():
                found[t].append(named(users))
                weight += len(users)
            account = collections.defaultdict(set)
            for table in prop_tables.get(name, ()):
                for prefix, t, label in GROUP_TABLES:
                    if table.startswith(prefix):
                        account[t].add(label)
                        break
                else:
                    if table not in NOT_A_SOURCE:
                        account[BRING].add(table)
            if name.startswith(("Base", "System")):
                account[BRING].add("account stat total")
            for t, labels in account.items():
                found[t].append("from " + ", ".join(sorted(labels)))
                weight += len(labels)
            tiers = {t: "; ".join(v) for t, v in found.items()}
            if "formula" in _use:
                note = "the damage formula reads it"
                if tiers:
                    tiers[min(tiers)] = note + "; " + tiers[min(tiers)]
                else:
                    detail += "; no skill, monster or account table gives it to anyone"
        elif kind in ("stage status set", "stage status"):
            modes = collections.defaultdict(collections.Counter)
            for sid in [int(name)] if kind == "stage status set" else status_sets[name]:
                for t, types in set_use.get(sid, {}).items():
                    modes[t].update(types)
            for t, types in modes.items():
                tiers[t] = "set on " + ", ".join("%s %d" % kv for kv in types.most_common(3))
                weight += sum(types.values())
        elif kind == "temporary effect":
            found, types = effects[name]
            weight = len(types)
            if found:
                tiers[BRING] = "a buff you can carry into %s" % ", ".join(
                    x for x, t in (("everyday maps", DAILY), ("PvP", PLAYERS), ("shared bosses", BOSSES),
                                   ("other modes", OTHER)) if t in found)
        elif kind == "stage type":
            modes = [reach.mode_tier(name, *reach_modes(db))]
            tiers = {modes[0]: _use}
            weight = int(_use.split()[0])
        best = min(tiers) if tiers else NONE
        why = "; ".join("%s: %s" % (SHORT[t], tiers[t]) for t in sorted(tiers)[:3]) or \
            "no skill, monster, stage, effect or account table traced to it"
        out.append((kind, name, best, weight, why, detail))
    out.sort(key=lambda r: (r[2], -r[3], r[0], r[1]))
    return out


SHORT = ("Sorcerer", "bring", "everyday", "other players", "shared boss", "other modes", "none")


def reach_modes(db):
    scopes = {i: set(arr(t)) for i, t in db.execute("select Id, StageTypes from TbStatusEffectScopeInfo")}
    return scopes[1], scopes[2] | scopes[4]


def report(rows):
    n = collections.Counter((r[2], r[0]) for r in rows)
    out = ["# Open ledger items ranked by the fights that reach them (scripts\\ue_ledger_rank.py, do not edit)", "",
           "Rank is the first group below that reaches the item; inside a group, more users rank higher. "
           "Every item stays on the to-do list: the rank is the order, not a cut.", "",
           "Limits: \"bring\" means it exists in the game, not that you own it. Links between entities are read as any "
           "entity id inside a component, so a reach can be a false positive. Relic effects coded outside the fight "
           "entities are only seen through their stats. Props are traced by name. Where a reason says (from its "
           "name), what the component does was not checked in the game code.", "",
           "| Rank group | " + " | ".join(L.KINDS) + " | All |", "|---|" + "---|" * (len(L.KINDS) + 1)]
    for t, title in enumerate(TIERS):
        counts = [n[t, k] for k in L.KINDS]
        out.append("| %d. %s | %s | %d |" % (t + 1, title, " | ".join(map(str, counts)), sum(counts)))
    out += ["", "## Crossed off (%d)" % len(L.D.DONE), ""]
    out += ["- ~~%s %s~~: %s" % row for row in L.D.DONE]
    number = 0
    for t, title in enumerate(TIERS):
        group = [r for r in rows if r[2] == t]
        if not group:
            continue
        out += ["", "## %d. %s (%d)" % (t + 1, title, len(group)), "",
                "| # | Kind | Item | Why it ranks here | Why it is open |", "|---|---|---|---|---|"]
        for kind, name, _t, _w, why, detail in group:
            number += 1
            out.append("| %d | %s | %s | %s | %s |" % (number, kind, name, why.replace("|", "/"),
                                                       detail.replace("|", "/")))
    return "\n".join(out) + "\n"


def main():
    rows = rank()
    with open(L.path("notes", "ue_ledger_ranked.md"), "w", encoding="utf-8") as fh:
        fh.write(report(rows))
    n = collections.Counter((r[2], r[0]) for r in rows)
    for t, title in enumerate(TIERS):
        print(t + 1, title, {k: n[t, k] for k in L.KINDS if n[t, k]})
    print("no reason written:", [r[1] for r in rows if r[5] == "no engine reads it and no decision"])


if __name__ == "__main__":
    main()
