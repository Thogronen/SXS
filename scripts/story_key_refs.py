"""Find every table cell referencing each of the 17 unresolved story keys (substring over all text columns). Usage: python scripts\\story_key_refs.py"""
import sqlite3
KEYS = "GriffonEndStory PhoenixFinish JiangJunLingAfterBattle AbyssalFortressFinish NarakuFinish BellTowerAfterBattle CrystalSpiralTreeAfterBattle EternalGardenAfterBattle HuiAfterBattle OrderHallAfterBattle SuoYaoTowerAfterBattle WaterShrineAfterBattle AfterSubmitSeaTears Armageddon EnterUndergroundFactory SuiMoGuideToTongTianTower SuiMoReturn".split()
c = sqlite3.connect('data/sxs.db')
tabs = [r[0] for r in c.execute("select name from sqlite_master where type='table' and name like 'Tb%'")]
cols = {}
for t in tabs:
    cols[t] = [r[1] for r in c.execute(f'pragma table_info("{t}")') if (r[2] or '').upper() in ('TEXT', '')]
for k in KEYS:
    hits = []
    for t, cs in cols.items():
        if not cs: continue
        w = ' or '.join(f'"{x}" like ?' for x in cs)
        n = c.execute(f'select count(*) from "{t}" where {w}', [f'%{k}%'] * len(cs)).fetchone()[0]
        if n: hits.append(f'{t}:{n}')
    print(k, hits)
