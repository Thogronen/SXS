"""Can you beat the next world-map fights? Uses battle_sim's model. Read-only.

  python scripts\\battle_check.py

Monsters are scaled to the region the fight sits in (stage rows carry a dummy level).
Player stats are battle_sim.SHEET; relic slot bonuses are whatever that sheet already contains.
"""
import json, math, random
import battle_sim as B

# label, stage id, region level, region sub rank (notes\region_requirements.md)
FIGHTS = [("stage 102 story fight (region 12:32)", 102, 50, "Bronze2"),
          ("Cyclopean Geocrusher, stage 1293 (12:20)", 1293, 51, "Bronze1")]


def load_curves(ids):
    wanted = {str(i) for i in ids}
    with open(B.ROOT + "/data/level_props.csv", encoding="utf-8") as f:
        next(f)
        for line in f:
            cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
            if cid in wanted:
                B.CURVES.setdefault((int(cid), int(lv)), {})[prop] = int(raw)


def spec(stage_id, level, subrank):
    waves, group, rounds = B.q("select WaveMonsterIds, MonsterGroupNo, MaxRound from TbStageInfo where Id=?", stage_id)[0]
    B.SUBRANK = subrank
    load_curves(r[0] for r in B.q("select LevelPropID from TbRolePropGroupInfo where SubRank=?", subrank))
    mons = [(B.monster(m, group, level), level) for m in json.loads(waves)[0]]
    B.SUBRANK = "Bronze1"
    return mons, rounds


def fight(stats, mons, rounds, level, n=400):
    """(win rate, average share of enemy HP removed when the fight ends, your turns used)."""
    wins = share = turns = 0.0
    for i in range(n):
        rng = random.Random(1000 + i)
        me = B.Unit(stats, B.LOADOUT["Fashi"], level, 0, True, B.PROCS["Fashi"])
        them = B.foes(mons)
        start = me.t
        B.run([me] + them, False, rng, rounds)
        wins += me.hp > 0 and all(u.hp <= 0 for u in them)
        share += sum(u.max - max(0, u.hp) for u in them) / sum(u.max for u in them)
        turns += round((me.t - start) / me.interval)
    return wins / n, share / n, turns / n


def scaled(stats, keys, k):
    return dict(stats, **{p: stats[p] * k for p in keys})


def needed(stats, keys, mons, rounds, level):
    """Smallest multiplier on those stats that wins half the fights (None if 4x is not enough)."""
    if fight(scaled(stats, keys, 4), mons, rounds, level, 100)[0] < .5:
        return None
    lo, hi = .5, 4.0
    for _ in range(10):
        mid = (lo + hi) / 2
        if fight(scaled(stats, keys, mid), mons, rounds, level, 100)[0] >= .5:
            hi = mid
        else:
            lo = mid
    return hi


def main():
    st, _ = B.character("Fashi")
    core = ("Attack", "Defence", "MaxHp")
    for label, sid, lv, rank in FIGHTS:
        mons, rounds = spec(sid, lv, rank)
        print("\n%s: monsters level %d %s, you level %d, limit %d rounds" % (label, lv, rank, B.LEVEL, rounds))
        for m, _ in mons:
            s = m["stats"]
            print("   %-24s HP %6.0f  ATK %5.0f  DEF %5.0f  SPD %5.0f" % (m["name"], s["MaxHp"], s["Attack"], s["Defence"], s["Speed"]))
        w, share, turns = fight(st, mons, rounds, B.LEVEL)
        print("   now: win %3.0f%%, removes %3.0f%% of enemy HP, %.1f of your turns" % (100 * w, 100 * share, turns))
        k = needed(st, core, mons, rounds, B.LEVEL)
        print("   ATK+DEF+HP multiplier needed for 50%% wins: %s" % ("%.2f" % k if k else "over 4"))
        print("   one change at a time:                win   enemy HP removed")
        changes = [("ATK +10%", scaled(st, ["Attack"], 1.1), B.LEVEL),
                   ("DEF +10%", scaled(st, ["Defence"], 1.1), B.LEVEL),
                   ("HP +10%", scaled(st, ["MaxHp"], 1.1), B.LEVEL),
                   ("SPD +10%", scaled(st, ["Speed"], 1.1), B.LEVEL),
                   ("level +1 (level gap only)", st, B.LEVEL + 1),
                   ("level +3 (level gap only)", st, B.LEVEL + 3),
                   ("level %d (gap closed, stats unchanged)" % lv, st, lv)]
        for name, s, level in changes:
            w, share, _ = fight(s, mons, rounds, level)
            print("     %-36s %3.0f%%   %3.0f%%" % (name, 100 * w, 100 * share))
        for p, names in (("ATK alone", ["Attack"]), ("DEF alone", ["Defence"]), ("HP alone", ["MaxHp"])):
            k = needed(st, names, mons, rounds, B.LEVEL)
            print("   %s needed: %s" % (p, "x%.2f" % k if k else "over x4"))


if __name__ == "__main__":
    main()
