import pickle, spine, charlib, collections
for n, pre in (('pweapon', 'primaryWeapon'), ('sweapon', 'secondaryWeapon'), ('backdecoration', 'backDecoration')):
    T = charlib.texts(n + '.bundle'); D = spine.read(T[pre + '.skel']); pickle.dump(D, open(f'out/{n}.pkl', 'wb'))
    c = collections.Counter(s['name'].split('_')[0] for s in D['skins'])
    print(n, len(D['bones']), len(D['slots']), dict(c), D['anim_names'][:6])
    print('  bones', [b['name'] for b in D['bones']][:14])
    print('  skins', [s['name'] for s in D['skins']][:6])
