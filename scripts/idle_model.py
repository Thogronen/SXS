import sys, os, json, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
nm=lambda i: (R.get(f"item_{i}_name") or {}).get("5eaa2fd3") or f"#{i}"
hu=J("TbHangUpInfo"); rw={r["Id"]:r for r in J("TbHangUpRewardInfo")}; rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
lv=collections.defaultdict(dict)
for r in J("TbFurnitureLevelRuleInfo"): lv[r["Id"]][r["Level"]]=(r["LevelNum"],r["MaxStoreTimeThread"])
up=collections.defaultdict(dict)
for u in J("TbHangUpUpgradeMaterialInfo"): up[u["HangUpId"]][u["Level"]]={nm(k):v for k,v in u["LevelUpCost"].items()}
st=[]
for s in hu:
    r=rw.get(s["RewardId"]); rule=rr.get(r["RewardRuleId"]) if r else None
    items=[nm(i) for i in (rule or {}).get("IdList",[])]
    L=lv.get(s["LevelRuleId"],{})
    st.append({"id":s["Id"],"furniture":s["BindFurniture"],"unlock_level":(s["UnlockCondition"] or {}).get("Level"),"rewardType":s["RewardType"],
      "produces":items,"base_hourly":(r or {}).get("HourlyOutput"),"percent_prop":s["EffectPercentPropType"],"fixed_prop":s["EffectFixedPropType"],"store_prop":s["MaxStorePropType"],"final_prop":s["FinallyEffectPercentPropType"],
      "uses_blessing_level":s["UseBlessingLevel"],"can_level_up":s["CanLevelUp"],"level_rule":s["LevelRuleId"],"fast_id":s["FastHangUpId"],
      "levelnum_samples":{k:L[k][0] for k in (1,2,10,50,100,200,300,433) if k in L},"max_store_hours":(L.get(1) or (None,None))[1],
      "has_upgrade_costs":s["Id"] in up})
hl={r["Level"]:r["FurnitureLevelUpLimit"] for r in J("TbHomeLevelInfo")}
reg=J("TbMapRegionInfo"); tot=collections.Counter(); n=0; per=[]
for r in reg:
    d=r.get("GoddessActivePropAwardDict") or {}
    if d:
        n+=1; per.append({"map":r["ClassId"],"region":r["Region"],"recommended_rating":r["FastStageCombatRating"],"bonus":{k:v/10000 for k,v in d.items()}})
        for k,v in d.items(): tot[k]+=v/10000
fast=J("TbFastHangUpInfo")[0]
model={"formula":"rate/h = BaseHourly*LevelNum(level)*A + F*LevelNum ; A=(1+percent_prop+(Cart? HangUpCartAllPercent))*(1+final_prop); store cap = same formula with hours=max_store_hours; stats stored x10000",
 "level_cap":"station level cap = HomeLevel[blessingLevel].FurnitureLevelUpLimit ; blessingLevel = statues_activated*1 + 1",
 "stations":st,"home_level_cap":hl,"statue_regions":n,"statue_bonus_totals":dict(tot),"regions_with_statue":per,"fast":fast,
 "settings":{k:J("TbGameSettings")[0][k] for k in ("FastHangUpItemId","DayFreeFastHangUpTimes","HangUpCalcMaxLevelUp","ResetHangUpIdList","MaxStatueInteractionCountOneDay")}}
json.dump(model,open(os.path.join(W,"idle_model.json"),"w",encoding="utf-8"),indent=1,ensure_ascii=False)
print("stations");  [print(f' {s["id"]:>3} {s["furniture"]:<9} unlock={s["unlock_level"]} produces={s["produces"]} base/h={s["base_hourly"]} pct={s["percent_prop"]} fixed={s["fixed_prop"]} store={s["store_prop"]} final={s["final_prop"]} lvlRule={s["level_rule"]} blessing={s["uses_blessing_level"]} LN={s["levelnum_samples"]}') for s in st]
print("home level cap: blessing 1->",hl[1],"10->",hl[10],"50->",hl[50],"100->",hl[100],"162->",hl[162])
print("statue regions:",n,"of",len(reg),"; total statue bonus if all activated:",{k:round(v,2) for k,v in tot.items()})
print("fast hang-up:",{k:fast[k] for k in ("HangUpIdList","FastHangUpFreeTimes","FastHangUpItemDic","FreeFastHangUpHour","MaxUseItemCount")})
