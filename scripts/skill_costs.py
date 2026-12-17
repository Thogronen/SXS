r"""Skill slot upgrade costs (Battle Essence) vs the level cap.
Usage: python scripts\skill_costs.py C:\Github\SXS\data [from_level] [to_level]
Facts (verified from tables): slot level cost per level = TbSkillSlotUpgradeMaterialInfo (Battle Essence 42200, levels 1-250);
beyond the base cap a slot uses 'bless' levels = TbSkillSlotUpgradeBlessInfo (per Rank Silver+, per BlessLevel);
cap = TbSystemLevelLimitInfo.SkillLevel for (SubRank, PlayerLevel) = player level at low ranks.
8 slots: TbGameSettings.SkillTypes ActiveSkill 4 + PassiveSkill 4."""
import sys, itertools
from sxs_common import Data, data_dir
D = Data(data_dir())
cost = {r['Level']: r['LevelCostItems']['42200'] for r in D.j('TbSkillSlotUpgradeMaterialInfo')}
a = int(sys.argv[2]) if len(sys.argv) > 2 else 1
b = int(sys.argv[3]) if len(sys.argv) > 3 else 41
# going from level L to L+1 costs cost[L]
need = sum(cost[l] for l in range(a, b))
print(f"one slot, level {a} -> {b}: {need:,} Battle Essence; all 8 slots: {8*need:,}")
print("next level step costs:", [(l, cost[l]) for l in range(b, b + 5)])
print("\nlevel caps (SkillLevel / EquipLevel / TreasureLevel(relic) / PetLevel) by subrank at its top player level:")
seen = {}
for r in D.j('TbSystemLevelLimitInfo'):
    seen[r['SubRank']] = r
for k, r in list(seen.items())[:20]:
    print(f"  {k:12s} player lv {r['PlayerLevel']:4d} skill {r['SkillLevel']:4d} equip {r['EquipLevel']:4d} relic {r['TreasureLevel']:3d} pet {r['PetLevel']:4d}")
