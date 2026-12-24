r"""Fingerprint of every skill row of one data export (database + decoded entities), for update diffs.
    python snapshot.py out\snapshot_v1.json                 (SXS_DB=... to snapshot another database file)
A row = what the rule extractor reads: names, cooldown, damage factors, rank curve, hit count, cast shape hash, hit statuses, passive stat factors,
trigger chances of status entities, component signature, coverage category. Hand fields are NOT part of it (they live in hand.json)."""
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import graph as g
import report_support as R

def fp(sid):
    r = g.q("select s.EcEntityId, s.PassivePropFactors, s.PassiveStatusIdList, s.PassiveRankPropId, i.Name_en, i.ItemType, i.Quality from TbSkillInfo s left join TbItemInfo i on i.ClassId=s.ClassId where s.ClassId=?", sid)[0]
    ec, ppf, psl, prp, name, it, ql = r
    row = dict(name=name, type=it, quality=ql, passive_factors=json.loads(ppf or "{}"), passive_rank_curve=prp)
    pr = g.q("select RankPropId, PropFactors from TbEntityProp where EntityId=?", ec) if ec else []
    if pr:
        f = json.loads(pr[0][1] or "{}")
        row.update(rank_curve=pr[0][0], factor=f.get("SkillAttack1"), fixed_factor=f.get("SkillFixedAttack1"), cd=f.get("CD", 0), other_factors={k: v for k, v in f.items() if k not in ("SkillAttack1", "SkillFixedAttack1", "CD")})
    if ec in g.ENT:
        hits = g.skill_hits(ec)
        row["hits"] = len(hits)
        if hits and g.hit_comp(hits[0]) in ("FightHitFixedComponent", "FightHitRandomTargetComponent"):
            try:
                sh = g.G.skill_shape(ec)
                row["shape"] = hashlib.md5(json.dumps(sh, default=list, sort_keys=True).encode()).hexdigest()[:10]
            except Exception: pass
        sts = []
        for h in hits[:1]:
            d = g.damage_id(h)
            if d: sts = g.damage_statuses(d)
        row["hit_statuses"] = sts
    trig = []
    for st in json.loads(psl or "[]"):
        t = R.g.raw(st, "FightStatusHitSkillComponent")
        if t:
            import struct; trig.append([st, round(struct.unpack(">f", t[5:9])[0], 4)])
    if trig: row["trigger_chances"] = trig
    w = g.walk(sid)
    if w:
        gf = {}
        for e in w[1]:
            p = g.q("select RankPropId, PropFactors from TbEntityProp where EntityId=?", e)
            if p and e != ec: gf[str(e)] = [p[0][0], json.loads(p[0][1] or "{}")]
        if gf: row["linked_entity_factors"] = gf
    cat, why = R.classify(sid, it)
    row["category"] = cat; row["why"] = why
    return row

def main(out):
    ids = [x[0] for x in g.q("select ClassId from TbSkillInfo order by 1")]
    snap = {str(i): fp(i) for i in ids}
    json.dump(snap, open(out, "w", encoding="utf-8"), indent=0, ensure_ascii=False)
    print(len(snap), "rows ->", out)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "snapshot.json"))
