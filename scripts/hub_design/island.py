"""One character and its monsters per island -> stat_data\\island.json and stat_data\\island\\<i>\\rules_surv.json.

Character: level, sub rank and skill level of the island (data\\region_characters.json); Attack, HP, DEF and SPD = the island's recommended Power times the
stat-to-Power ratio of a measured character sheet (data\\megane_lv69_profile.json). One account, extrapolated: not checked on islands it has not reached.
Monsters: the median of the island's region bosses (stat_data\\profiles.json, from stat_data.py), used by island.mjs to scale the test fights.
  python scripts\\hub_design\\stat_data.py ; python scripts\\hub_design\\island.py"""
import released
import json, os, sqlite3, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); OUT = os.path.join(HERE, 'stat_data')
ISL = json.load(open(released.path('data/region_characters.json')))['islands']
PRO = json.load(open(os.path.join(OUT, 'profiles.json')))['islands']
S = json.load(open(os.path.join(ROOT, 'data', 'megane_lv69_profile.json'), encoding='utf-8'))['stats']
MAIN = ('Attack', 'MaxHp', 'Defence', 'Speed')
# the scripts put class bonuses on a Mage's sheet, and the measured one is a Sorcerer's: swap the bonus
con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
BONUS = {r[0]: dict(zip(('MaxHp', 'Attack', 'Defence', 'Speed'), r[1:])) for r in con.execute('select internal_name, base_hp_pct, base_atk_pct, base_def_pct, base_spd_pct from decoded_class_stats')}
S.update({k: S[k] * (1 + float(BONUS['Fashi'][k] or 0) / 100) / (1 + float(BONUS['Shushi'][k] or 0) / 100) for k in MAIN})
out = []
for i, p in enumerate(PRO):
    x = ISL[str(i)]; d = os.path.join(OUT, 'island', str(i)); os.makedirs(d, exist_ok=True)
    env = dict(os.environ, SXS_RANK='6', SXS_SUBRANK=x['subrank'], SXS_SLOT=str(x['skill_level']), SXS_SIM_DATA=released.path('sim_port/data/sxs_sim_scen.json'), RULES_OUT=d, PYTHONDONTWRITEBYTECODE='1')
    subprocess.run([sys.executable, os.path.join(ROOT, 'sim_port', 'rules', 'extract_rules.py')], env=env, check=True, stdout=subprocess.DEVNULL)
    r = json.load(open(os.path.join(d, 'rules_surv.json'), encoding='utf-8'))
    out.append(dict(name=p['name'], level=x['level'], subrank=x['subrank'], slot_level=x['skill_level'], rank_scale=x['stats']['RankScale'], cr=x['cr'],
                    main={k: round(x['cr'] * S[k] / S['Power']) for k in MAIN}, boss=p['raw'], pct=p['pct'], ratio=p['ratio']))
    print(i, p['name'], x['subrank'], 'class rank', r.get('char_rank'), 'Attack', out[-1]['main']['Attack'])
json.dump(out, open(os.path.join(OUT, 'island.json'), 'w'), indent=0)
