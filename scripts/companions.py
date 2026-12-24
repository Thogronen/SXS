"""Pets (Fantomons) and partners for battle_sim / grid_sim. Config: companions.json. Notes: notes\\companions.md

  python scripts\\companions.py     # what each configured partner and a what-if pet give in stats
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
PARTNER_IDS = {"Akane": 8402, "Chief": 8404, "Hermes": 8406, "Qin": 8408, "Killian": 8409, "Karlos": 8421}

# Assist (support) skill of each pet, childhood form. area = enemies one trigger can hit (gridless),
# radius = squares around the chosen target (grid). Limits are from the in-game skill descriptions.
PETS = {
    "Falko":      dict(id=1600, skill=16000, on="damage", el="None", area=3, radius=1),
    "Boaro":      dict(id=1601, skill=16001, on="hurt", step=.15, max=5, entity=24302),
    "Mandragora": dict(id=1602, skill=16002, on="ally", entity=50020),
    "Zeioletus":  dict(id=1603, skill=16003, on="damage", el="Light", area=3, radius=1, limit=(2, 2), large=.2),
    "Terragon":   dict(id=1604, skill=16004, on="damage", el="None", area=1, radius=0, limit=(1, 1), weaken=(.5, 24350)),
    "Sylvaerie":  dict(id=1605, skill=16005, on="turn_end", entity=24352),
    "Kels":       dict(id=1606, skill=16006, on="damage", el="Water", area=1, radius=0, limit=(1, 1)),
    "Armopi":     dict(id=1607, skill=16007, on="turn_end", entity=24353, shield=24354, stacks=3),
    "Herbote":    dict(id=1608, skill=16008, on="low_hp", below=.8, entity=50080),
}
# Partner active skills. Area sizes are enemies hit (gridless), read from the skill descriptions.
AREA = {10035: 3, 10005: 3, 10006: 5, 10001: 1, 10015: 3, 10043: 3, 10052: 5, 10003: 3, 10028: 3}
FALLOFF = {10003: .25, 10036: .35}


def load(path=None):
    with open(path or os.path.join(HERE, "companions.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg.setdefault("pet", {"name": None})
    cfg.setdefault("party", [])
    cfg.setdefault("partners", {})
    cfg.setdefault("partner_level", 44)
    return cfg


def none_config():
    return {"pet": {"name": None}, "party": [], "partners": {}, "partner_level": 44}


FLAT = [1801]      # level curve of a pet skill's flat values = TbEntityPropGroupLevelInfo group 1 at the region's sub-rank (1801 up to Bronze3; later ranks have their own, longer tables)

class Companions:
    """bs is the battle_sim module (tables, curves and combat helpers)."""

    def __init__(self, bs, cfg):
        self.bs, self.cfg = bs, cfg
        unknown = [n for n in cfg["party"] if n not in PARTNER_IDS]
        name = cfg["pet"].get("name")
        if unknown or (name and name not in PETS):
            raise SystemExit("unknown companion: %s. Partners: %s. Pets: %s" % (
                ", ".join(unknown) or name, ", ".join(PARTNER_IDS), ", ".join(PETS)))

    # ------------------------------------------------------------ table helpers
    def one(self, sql, *a):
        return self.bs.q(sql, *a)[0]

    def curve_raw(self, cid, lv):
        return self.bs.CURVES.get((cid, lv), {})

    def entity(self, eid):
        rp, fac = self.one("select RankPropId, PropFactors from TbEntityProp where EntityId=?", eid)
        return rp, json.loads(fac)

    def skill_rank(self, sid, override=None):
        """First rank of the skill item's colour (unupgraded), unless overridden."""
        if override:
            return override
        quality = self.one("select quality from items where id=?", sid)[0]
        return self.one("select min(Rank) from TbSkillRankInfo where Quality=?", quality)[0]

    def part(self, eid, rank, level, ratio, fixed, lv_fixed=None):
        """(ratio, fixed value) of one effect of an entity at a rank and level."""
        rp, fac = self.entity(eid)
        r = self.curve_raw(rp, rank)
        frac = fac.get(ratio, 0) / 10000 * r.get(ratio, 10000) / 10000
        flat = self.curve_raw(FLAT[0], level).get(lv_fixed or fixed, 0) * r.get(fixed, 10000) / 10000 * fac.get(fixed, 0) / 10000
        return frac, flat

    # ------------------------------------------------------------ stats given to the player
    def pet_stats(self, name, level):
        """Stats of one pet in the main slot (100%), no ability-tree nodes, no potential."""
        lp = json.loads(self.one("select LevelPropId from TbPetInfo where ClassId=?", PETS[name]["id"])[0])["1"]
        return self.bs.curve(lp, level)

    def partner_stats(self, name, level):
        lp = self.one("select LevelPropId from TbNpcInfo where Id=?", PARTNER_IDS[name])[0]
        return {p: v for p, v in self.bs.curve(lp, level).items() if not p.startswith("Travel")}

    def add_to_player(self, stats, eff):
        """Only a what-if pet adds stats: partner affinity stats are already in the panel numbers."""
        s = dict(stats)
        pet = self.cfg["pet"]
        if pet.get("name") and not pet.get("in_panel"):
            self.bs.add(s, self.pet_stats(pet["name"], pet.get("level", 30)))
        return s

    # ------------------------------------------------------------ pet assist skill
    def pet(self):
        cfg = self.cfg["pet"]
        if not cfg.get("name"):
            return None
        p = dict(PETS[cfg["name"]], name=cfg["name"])
        rank = self.skill_rank(p["skill"], cfg.get("skill_rank"))
        level = cfg.get("skill_level", 38)
        p["rank"] = rank
        if p["on"] == "damage":
            ec = self.one("select EcEntityId from TbSkillInfo where ClassId=?", p["skill"])[0]
            p["hit"] = self.part(ec, rank, level, "SkillAttack1", "SkillFixedAttack1")
            if "weaken" in p:
                chance, eid = p["weaken"]
                rp, fac = self.entity(eid)
                p["weaken"] = (chance, -fac["AttackScale"] / 10000 * self.curve_raw(rp, rank).get("AttackScale", 10000) / 10000)
        elif p["on"] == "hurt":
            p["amount"] = (self.part(p["entity"], rank, level, "ShieldByDefence", "SkillFixedShield"),)
        elif p["on"] in ("ally", "low_hp"):
            p["heal"] = self.part(p["entity"], rank, level, "SkillCureByHp", "SkillFixedCure")
        elif p["skill"] == 16005:
            p["buff"] = {"Attack": self.part(p["entity"], rank, level, "AttackScale", "FixedAttack"),
                         "Speed": self.part(p["entity"], rank, level, "SpeedScale", "FixedSpeed")}
        elif p["skill"] == 16007:
            p["buff"] = {"Defence": self.part(p["entity"], rank, level, "DefenceScale", "FixedDefence")}
            p["shield_amount"] = self.part(p["shield"], rank, level, "ShieldByDefence", "SkillFixedShield")
        return p

    # ------------------------------------------------------------ partners as fighters
    def passive_stats(self, sid, rank, level):
        """BattleFormulaHandler.CalcSkillProps: level curve x rank curve x factor x rank factor."""
        rp, group, rf, fac = self.one("select PassiveRankPropId, PassiveGroupLevelPropId, PassiveRankFactorId, "
                                      "PassivePropFactors from TbSkillInfo where ClassId=?", sid)
        fac = json.loads(fac) if fac else {}
        if not fac:
            return {}
        lp = self.one("select LevelPropId from TbEntityPropGroupLevelInfo where GroupId=? and SubRank=?",
                      group, self.bs.SUBRANK)[0]
        out = {}
        for p, f in fac.items():
            base = self.curve_raw(lp, level).get(p, 0)
            v = base * self.curve_raw(rp, rank).get(p, 10000) / 10000 * f / 10000
            v *= self.curve_raw(rf, rank).get(p, 10000) / 10000
            out[p] = self.bs.scaled(p, v)
        return out

    def detail(self, name):
        level = self.cfg["partner_level"]
        rank = self.bs.SUBRANK.rstrip("0123456789")
        pg, det = self.one("select PropGroupId, ProfessionDetailId from TbNpcLevelDetailInfo "
                           "where ClassId=? and Rank=? and MinLevel<=? and MaxLevel>=?",
                           PARTNER_IDS[name], rank, level, level)
        cols = self.one("select ActiveSkills, ActiveSkillRanks, PassiveSkills, PassiveSkillRanks, SkillLevelOffset, "
                        "PropFactors, Profession from TbNpcProfessionDetailInfo where ClassId=?", det)
        a, ar, p, pr, off, fac, prof = cols
        return dict(group=pg, active=list(zip(json.loads(a), json.loads(ar))),
                    passive=list(zip(json.loads(p), json.loads(pr))), level=level, skill_level=level + off,
                    factors=json.loads(fac), profession=prof)

    def partner_base(self, name):
        """(stats, detail). Same formula as a monster: role curve x factors (NpcFightData), plus stat passives."""
        bs, d = self.bs, self.detail(name)
        lp = self.one("select LevelPropID from TbRolePropGroupInfo where ID=? and SubRank=?", d["group"], bs.SUBRANK)[0]
        curve = {}
        for (cid, lv), props in bs.CURVES.items():
            if cid == lp and lv == d["level"]:
                curve = {p: bs.scaled(p, v) for p, v in props.items()}
        stats = {p: v * d["factors"].get(p, 0) / 10000 for p, v in curve.items()}
        for sid, rank in d["passive"]:
            bs.add(stats, self.passive_stats(sid, rank, d["skill_level"]))
        return stats, d

    def active_hits(self, sid, rank, level):
        """[(attack fraction, fixed)], cooldown in turns."""
        ec = self.one("select EcEntityId from TbSkillInfo where ClassId=?", sid)[0]
        rp, fac = self.entity(ec)
        r = {k: v / 10000 for k, v in self.curve_raw(rp, rank).items()}
        lv = self.curve_raw(1801, level)
        out = []
        for i in (1, 2):
            a, f = "SkillAttack%d" % i, "SkillFixedAttack%d" % i
            if a in fac:
                out.append((fac[a] / 10000 * r.get(a, 1.0), lv.get(f, 0) * r.get(f, 1.0) * fac.get(f, 0) / 10000))
        return out, fac.get("CD", 0) // 10000

    def partner_skills(self, name, d):
        skills = []
        for sid, rank in d["active"]:
            level = d["skill_level"]
            hits, cd = self.active_hits(sid, rank, level)
            s = dict(id=sid, el="None", hits=hits[:1], area=AREA.get(sid, 1), falloff=FALLOFF.get(sid, 0), cd=cd,
                     ctrl=0)
            s["el"] = {10035: "Water", 10003: "Water", 10028: "Fire", 10006: "Wind", 10005: "Wind", 10001: "Wind",
                       10043: "Wind", 10036: "Wind"}.get(sid, "None")
            if sid == 10001:                                  # Tempest Sphere: 5 hits on one enemy
                s["hits"] = hits[:1] * 5
            elif sid == 10036:                                # same guess as battle_sim for Wind's Delight
                r = {k: v / 10000 for k, v in self.curve_raw(2010, rank).items()}
                fixed = self.curve_raw(1801, level)["SkillFixedAttack1"] * r["SkillFixedAttack1"] * self.bs.WIND_WAVE
                s["hits"], s["area"] = [(self.bs.WIND_WAVE * r["SkillAttack1"], fixed)] * 7, 3
            elif sid == 10020:                                # Healing Touch: lowest-HP ally
                s["ally_heal"] = self.part(self.one("select EcEntityId from TbSkillInfo where ClassId=?", sid)[0],
                                           rank, level, "SkillCureByHp", "SkillFixedCure")
            elif sid == 10060:                                # Void Blessing: max HP buff before the fight
                s["prebuff"] = self.part(24190, rank, level, "StatusAdd1", "StatusFixedAdd2")
            elif sid == 10051:                                # Boiling Bloodlust: crit buff for 4 turns
                rate = self.part(24214, rank, level, "CritRatePercent", "FixedCritPower")
                s["selfbuff"] = dict(turns=4, stats={"CritRatePercent": rate[0], "CritPowerPercent": rate[1] / 10000})
            elif sid == 10019:                                # Stonechief: battle_sim's summon guess
                s["summon"] = (.45, 5)
            if not (s["hits"] or any(k in s for k in ("ally_heal", "prebuff", "selfbuff", "summon"))):
                raise SystemExit("partner skill %d is not modelled" % sid)
            s["hits"] = s["hits"] or [(0, 0)]
            skills.append(s)
        return skills


def main():
    import battle_sim as bs
    c = Companions(bs, load())
    keys = ("MaxHp", "Attack", "Defence", "Speed")
    print("Affinity stats each partner gives you (already in your panel numbers), now and +10 levels:")
    for name, lv in c.cfg["partners"].items():
        now, nxt = c.partner_stats(name, lv), c.partner_stats(name, min(50, lv + 10))
        print("  %-8s affinity %2d: %s" % (name, lv, "; ".join(
            "%s %g -> %g" % (p, round(now.get(p, 0), 4), round(nxt[p], 4)) for p in sorted(nxt, key=lambda p: p not in keys))))
    total = {}
    for name, lv in c.cfg["partners"].items():
        bs.add(total, c.partner_stats(name, lv))
    print("  total now: " + ", ".join("%s %g" % (p, round(v, 4)) for p, v in total.items()))
    print("What-if pet at level 30, main slot, no ability nodes: " + "; ".join(
        "%s %s" % (n, "/".join("%d" % c.pet_stats(n, 30)[k] for k in keys)) for n in ("Falko", "Terragon")) +
        " (HP/ATK/DEF/SPD; purple, orange)")


if __name__ == "__main__":
    main()
