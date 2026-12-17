import sys, os, json
W=sys.argv[1]
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
nm=lambda i: en(f"item_{i}_name") or f"#{i}"
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
hu=J("TbHangUpInfo"); rw={r["Id"]:r for r in J("TbHangUpRewardInfo")}
print("IDLE STATIONS")
for s in hu:
    r=rw.get(s["RewardId"],{})
    print(f'  id={s["Id"]:>3} {s["BindFurniture"]:<12} unlock={(s["UnlockCondition"] or {}).get("Level")} reward={s["RewardType"]} hourly={r.get("HourlyOutput")} ruleId={r.get("RewardRuleId")} canLevel={s["CanLevelUp"]} fast={s["FastHangUpId"]}')
up=J("TbHangUpUpgradeMaterialInfo"); ids=sorted({u["HangUpId"] for u in up}); print("upgradeable stations",ids)
for hid in ids:
    rows=[u for u in up if u["HangUpId"]==hid]; lv=[u["Level"] for u in rows]
    tot={}
    for u in rows:
        for k,v in u["LevelUpCost"].items(): tot[k]=tot.get(k,0)+v
    print(f'  station {hid}: levels {min(lv)}-{max(lv)}, total cost', {nm(k):v for k,v in tot.items()})
items=J("TbItemInfo")
import csv
with open(os.path.join(W,"items.csv"),"w",newline="",encoding="utf-8-sig") as f:
    w=csv.writer(f); w.writerow(["id","name_en","name_zh","type","quality"])
    for i in items: w.writerow([i["ClassId"],en(f'item_{i["ClassId"]}_name'),(R.get(f'item_{i["ClassId"]}_name') or {}).get("7ede7d76"),i["ItemType"],i["Quality"]])
print("items.csv rows",len(items), "named", sum(1 for i in items if en(f'item_{i["ClassId"]}_name')))

