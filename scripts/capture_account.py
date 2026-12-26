r"""Saved capture -> everything the fight builder needs about the character (ue_account.md B1-B24). Reads a file only.

  python scripts\capture_account.py captures\file.pcap     -> captures\file_account.json

The capture must have been running when the game started. No account ids, names or login data are written.
Companion to capture_profile.py (the site's thinner profile), which is left alone."""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capture_profile as C

PRIVATE = {"PlayerId", "PlayerID", "NpcId", "Account", "Name", "ChangeNameTime", "ChangeNameCount", "LastUseTime"}


def clean(v):
    """Drop identifying fields; [key, value] lists stay lists (keys may be instance numbers, resolved below)."""
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items() if k not in PRIVATE}
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    return v


def enum_values(name):
    """number -> member name of a C# enum in the decompiled code (explicit values honoured)."""
    path = os.path.join(C.ROOT, "decompiled", "src_Console", "Common", name + ".cs")
    with open(path, encoding="utf-8", errors="ignore") as f:
        body = re.search(r"enum %s\b[^{]*\{(.*?)\}" % name, f.read(), re.S).group(1)
    out, at = {}, 0
    for member in (m.strip() for m in body.split(",")):
        if member:
            label, _, value = (x.strip() for x in member.partition("="))
            at = int(value) if value else at
            out[at], at = label, at + 1
    return out


def table_ids(name, column):
    with open(os.path.join(C.ROOT, "data", "json", name + ".json"), encoding="utf-8") as f:
        return {row[column] for row in json.load(f)}


def build(msgs):
    connect = msgs["PLAYER_CONNECT"][-1]
    me, lists = connect["PlayerData"], connect["PlayerDatas"]
    items = {x["ItemIndex"]: x for body in msgs["PLAYER_CONNECT_ITEMS"] for x in body["Items"]}
    params = lambda it: {val[0]: val[1] for _, val in it.get("ParamDict") or [] if val}
    of = lambda kind: {str(it["Id"]): clean(params(it)[kind]) for it in items.values() if kind in params(it)}

    gear = []
    for _, g in sorted(lists.get("PlayerEquipDict") or []):
        it = items.get(g["ItemIndex"])
        if it:
            worn = {k: v for k, v in g.items() if k != "ItemIndex"}
            gear.append(dict(clean(worn), item=it["Id"], params=clean(params(it).get("ItemParamEquip"))))

    pets, pet_of = [], {}
    for index, p in lists.get("PlayerPetDataDict") or []:
        pet_of[index] = p["ClassId"]
        pets.append(clean({k: v for k, v in p.items() if k not in ("Index", "PetStatus")}))
    formation = []
    for _, f in me["PetFormationData"]["Formation"]:
        formation.append(dict(clean({k: v for k, v in f.items() if k != "PetIndex"}), pet=pet_of.get(f["PetIndex"])))

    plans = []
    for _, p in lists.get("PlayerSkillPlanDict") or []:
        skills = [[group, [[slot, items[i]["Id"]] for slot, i in sorted(entries) if i in items]]
                  for group, entries in p["EquipedSkills"]]
        plans.append({"index": p["Index"], "skills": skills, "pet": pet_of.get(p["PetId"])})

    profession = me["ProfessionData"]
    PROP, PROF, SUB = enum_values("PropType"), enum_values("Profession"), enum_values("SubRank")
    for g in gear:
        p = g["params"] or {}
        if p.get("SecPropType"):
            p["SecPropType"] = PROP[p["SecPropType"]]
        for entry in p.get("OtherProps") or []:
            line = entry[1][1] if isinstance(entry[1], list) else None
            if line and "PropType" in line:
                line["PropType"] = PROP[line["PropType"]]
    extra = [clean(v) for _, v in lists.get("k8") or []]
    for e in extra:
        e["PropType"] = PROP[e["PropType"]]
    return {
        "format": "sxs-account", "version": 1,
        "level": me["Level"], "sub_rank": SUB[me["SubRank"]], "home_level": me["HomeLevel"],
        "power": me["CombatRating"], "power_without_bless": me["NoBlessCombatRating"],
        "class": PROF[profession["CurProfession"]], "classes": [[PROF[c], lv] for c, lv in profession["UnlockedData"]],
        "gear": gear, "resonance": me["ActivedEquipResonanceLevel"],
        "skills": of("ItemParamSkill"), "skill_slots": clean(me["SkillSlotData"]),
        "plans": plans, "plan_used_for": clean(me["UsedSkillPlans"]),
        "relics": of("ItemParamTreasure"), "relic_slots": clean(me["TreasureSlotData"]),
        "relic_suits": sorted({it["Id"] for it in items.values()} & table_ids("TbTreasureSuitInfo", "ClassId")),
        "pets": pets, "pet_formation": formation,
        "pet_shared": {k: me["PetFormationData"][k] for k in ("SharedLevel", "BlessSharedLevel")},
        "companions": [clean(n) for _, n in lists.get("PlayerNpcDict") or []],
        "companion_talents": clean(me["PlayerNpcTalentTreeData"]),
        "dishes": [clean(d) for _, d in lists.get("PlayerCookingDict") or []],
        "visage_level": me["AppearanceData"]["AppearanceLevel"], "astral_cost": me["AstrologicalCost"],
        "armory": clean(me["EquipCabinetData"]),
        "extra_stats": extra,
    }


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    account = build(C.login(path))
    out = os.path.splitext(path)[0] + "_account.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(account, f, ensure_ascii=False, indent=1, default=str)
    print("level %d, %d worn gear, %d skills, %d relics, %d pets, %d plans" % (
        account["level"], len(account["gear"]), len(account["skills"]), len(account["relics"]), len(account["pets"]), len(account["plans"])))
    print("account: " + out)


if __name__ == "__main__":
    main()
