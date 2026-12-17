import cls_sim as C, grp
b=C.b
s=C.stats_for("Shushi",[],[])
base=s["BaseCritRatePercentValue"]
add=b.COMP.passive_stats(10554,6,38)["CritRatePercentValue"]
cur=.05+s.get("CritRatePercent",0)+s.get("CritRatePercentValue",0)/base
print("divisor",base,"surge adds",add/base,"current",cur,{k:v for k,v in s.items() if "Crit" in k})
