"""The pets' own rigs, cut down to what they do at home, for rig.js to draw live. python pet_export.py -> pets_live.json (rig + picture of every pet on the You boards)
At home the game always shows the young form (TbPetInfo.FightEntityClassId, HomePetBehaviour), drawn at 1.33 x 0.14 of a rig unit where you are drawn at 0.4. Its clips there: run, idle, idle2, jump, sleep."""
import base64, json, os, sqlite3
from multiprocessing import Pool
import charlib, spine, rig_export as RE
CLIPS = {'idle_01': 'idle', 'idle_02': 'idle2', 'run_01': 'run', 'jump_01': 'jump', 'sleep_01': 'sleep'}
def one(j):
    pid, cid, move = j; T = {}; X = {}
    for o in charlib.load(f'defaultpackage_assets_appearanceassets_pet_pet_{cid}.bundle').objects:
        if o.type.name == 'TextAsset': d = o.read(); s = d.m_Script; T[d.m_Name] = s.encode('utf-8', 'surrogateescape') if isinstance(s, str) else bytes(s)
        elif o.type.name == 'Texture2D' and o.peek_name() == f'pet_{cid}': X[f'pet_{cid}.png'] = X[f'pet_{cid}'] = spine.premultiply(o.read().image, False)
    D = spine.read(T[f'pet_{cid}.skel']); R = spine.atlas(T[f'pet_{cid}.atlas'].decode('utf-8-sig')); RE.OUT.update(CLIPS); n = f'pet{pid}'
    J = RE.rig(D, R, X, {'w': ['default']}, {k: D['anims'][k] for k in CLIPS if k in D['anims']}, {n: ['w']})
    J['fly'] = int(move == 'Fly'); J['im'] = 'data:image/webp;base64,' + base64.b64encode(open(f'sprites/rgs_{n}.webp', 'rb').read()).decode()
    for a in ('rg_', 'rgs_'): os.remove(f'sprites/{a}{n}.webp')
    return pid, J
if __name__ == '__main__':
    import p_setup as PS
    c = sqlite3.connect('file:../../data/sxs_public.db?mode=ro', uri=True); ids = {PS.P3.PETS[n]['id'] for n in PS.OWN}
    L = [r for r in c.execute('select ClassId, FightEntityClassId, MovementType from TbPetInfo') if r[0] in ids]
    with Pool(5) as p: J = dict(p.map(one, L, 1))
    json.dump(J, open('pets_live.json', 'w'), separators=(',', ':')); print(len(J), 'pets,', os.path.getsize('pets_live.json') // 1024, 'KB', {k: (len(json.dumps(v)) // 1024, len(v['im']) // 1024, list(v['a'])) for k, v in J.items()})
