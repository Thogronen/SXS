"""Game data bundle for the JavaScript engine: the table slices that battle_sim.py / companions.py read
when they build units. Raw values only; the logic that combines them lives in engine\\build.js.
Called by engine_export.py. Read-only on the data.
"""
import csv, json, os, re
import battle_sim as b
import companions as C


def rows(sql, *a):
    return b.q(sql, *a)


def curves():
    """{cid: {props: [...], levels: {lv: [raw ints in props order, null = absent]}}} for every curve battle_sim loaded."""
    out = {}
    for (cid, lv), props in sorted(b.CURVES.items()):
        c = out.setdefault(str(cid), {"props": [], "levels": {}})
        for p in props:
            if p not in c["props"]:
                c["props"].append(p)
    for (cid, lv), props in sorted(b.CURVES.items()):
        c = out[str(cid)]
        c["levels"][str(lv)] = [props.get(p) for p in c["props"]]
    return out


def boss_stage_ids():
    """Stages the relic page fights (region bosses and explore bosses, all maps)."""
    ids = set()
    path = os.path.join(b.ROOT, "data", "entities", "region_requirements.csv")
    for row in csv.DictReader(open(path, encoding="utf-8-sig")):
        ids |= {int(s) for s in re.findall(r"stage (\d+)", row["bosses"] + " " + row["explore_boss_stage"])}
    return ids


def bundle():
    stage_ids = {v[0] for v in b.PVE.values()} | {72000, 72001, 72004} | boss_stage_ids()
    stages, monsters = {}, set()
    for sid, lv, waves, grp, typ, team in rows(
            "select Id, Level, WaveMonsterIds, MonsterGroupNo, Type, SupportTeam from TbStageInfo"):
        if sid in stage_ids:
            stages[str(sid)] = dict(level=lv, waves=json.loads(waves), group=grp, type=typ, support_team=team)
            monsters |= {(m, grp) for wave in json.loads(waves) for m in wave}
            monsters |= {(m, 1) for wave in json.loads(waves) for m in wave}      # Battle Test uses group 1
    groups, names, mskills = {}, {}, set()
    for mid, grp, act, cfg in rows("select MonsterId, GroupNo, ActiveSkills, PropCfg from TbMonsterGroupInfo"):
        if (mid, grp) in monsters:
            cfg = json.loads(cfg)
            groups["%d_%d" % (mid, grp)] = dict(skills=json.loads(act), prop_group=cfg["PropGroupId"],
                                                factors=cfg["PropFactors"])
            mskills |= set(json.loads(act))
    for mid, name in rows("select Id, Memo_en from TbMonsterInfo"):
        if any(k.startswith("%d_" % mid) for k in groups):
            names[str(mid)] = name
    skills = {}
    for cid, ec, prp, pgl, prf, pfac in rows("select ClassId, EcEntityId, PassiveRankPropId, PassiveGroupLevelPropId, "
                                            "PassiveRankFactorId, PassivePropFactors from TbSkillInfo"):
        skills[str(cid)] = dict(ec=ec, passive=[prp, pgl, prf, json.loads(pfac) if pfac else {}])
    entities = {str(e): [rp, json.loads(f)] for e, f, rp in rows("select EntityId, PropFactors, RankPropId from TbEntityProp")}
    relic_meta = {int(r["id"]): r for r in csv.DictReader(open(b.ROOT + "/notes/relics_all.csv", encoding="utf-8-sig"))}
    relics = []
    for cid, lp, lprops, sprops, scale in rows(
            "select ClassId, LevelPropId, LevelPropTypes, StarPropTypes, StarScalePropId from TbTreasureInfo"):
        m = relic_meta.get(cid)
        if m:
            relics.append(dict(id=cid, name=m["name"], q=m["quality"], el=m["element"], pools=m["pools"],
                               task=m["task"], level_prop=json.loads(lp), props=json.loads(lprops) + json.loads(sprops),
                               star_scale=scale))
    partner_ids = set(C.PARTNER_IDS.values())
    npc_level = [dict(cls=c, rank=r, min=lo, max=hi, prop_group=pg, detail=det) for c, r, lo, hi, pg, det in rows(
        "select ClassId, Rank, MinLevel, MaxLevel, PropGroupId, ProfessionDetailId from TbNpcLevelDetailInfo")
        if c in partner_ids]
    dets = {d["detail"] for d in npc_level}
    npc_prof = {str(c): dict(active=json.loads(a), active_ranks=json.loads(ar), passive=json.loads(p),
                             passive_ranks=json.loads(pr), skill_level_offset=off, factors=json.loads(fac), profession=prof)
                for c, a, ar, p, pr, off, fac, prof in rows(
                    "select ClassId, ActiveSkills, ActiveSkillRanks, PassiveSkills, PassiveSkillRanks, SkillLevelOffset, "
                    "PropFactors, Profession from TbNpcProfessionDetailInfo") if c in dets}
    pet_skills = [p["skill"] for p in C.PETS.values()]
    return dict(
        curves=curves(),
        float=sorted(b.FLOAT),
        rank_scale=b.RANK_SCALE,
        subranks=b.SUBRANKS,
        prof={k: dict(feature=f, level_prop=lp, pre=pre) for k, (f, lp, pre) in b.PROF.items()},
        role_prop_group=[[i, sr, lp] for i, sr, lp in rows("select ID, SubRank, LevelPropID from TbRolePropGroupInfo")],
        entity_prop_group=[[g, sr, lp] for g, sr, lp in rows(
            "select GroupId, SubRank, LevelPropId from TbEntityPropGroupLevelInfo")],
        stages=stages,
        team_size={str(k): v for k, v in b.TEAM_SIZE.items()},
        monster_groups=groups,
        monster_names=names,
        skill_element={str(s): b.skill_element(s) for s in sorted(mskills)},
        skills=skills,
        entities=entities,
        relics=relics,
        item_quality={str(i): q for i, q in rows("select id, quality from items where id in (%s)" %
                                                 ",".join(str(s) for s in pet_skills))},
        min_rank_by_quality={q: r for q, r in rows("select Quality, min(Rank) from TbSkillRankInfo group by Quality")},
        pet_level_prop={str(c): json.loads(lp) for c, lp in rows("select ClassId, LevelPropId from TbPetInfo")},
        npc_level_prop={str(i): lp for i, lp in rows("select Id, LevelPropId from TbNpcInfo") if i in partner_ids},
        npc_level=npc_level,
        npc_prof=npc_prof,
    )


def player():
    """The user's numbers battle_sim.py uses today (one player profile)."""
    return dict(level=b.LEVEL, subrank=b.SUBRANK, subrank_idx=b.SUBRANK_IDX, sheet=b.SHEET, assumed=b.ASSUMED,
                mage_charms=b.MAGE_CHARMS, class1_level=b.CLASS1_LEVEL, class2_level=b.CLASS2_LEVEL,
                skill_rank=b.SKILL_RANK, skill_level=b.SKILL_LEVEL, relic_level=b.RELIC_LEVEL, relic_star=b.RELIC_STAR,
                companions=C.load())


def model():
    """Model choices in battle_sim.py that are not table data."""
    extra_keys = ("each", "summon", "heal", "shield", "bounce")
    loadout = {c: [dict(id=s["id"], el=s["el"], n_hits=len(s["hits"]), area=s["area"], falloff=s["falloff"],
                        ctrl=s["ctrl"], extra={k: s[k] for k in extra_keys if k in s}) for s in lst]
               for c, lst in b.LOADOUT.items()}
    return dict(loadout=loadout, falloff=b.FALLOFF, ready_at_start=sorted(b.READY_AT_START),
                procs=b.PROCS, fallback=b.FALLBACK,
                classes=b.CLASSES, survive_w=b.SURVIVE_W, slot_bonus=b.SLOT_BONUS, wind_wave=b.WIND_WAVE,
                pve=b.PVE, partner_ids=C.PARTNER_IDS, pets=C.PETS, partner_area=C.AREA, partner_falloff=C.FALLOFF)
