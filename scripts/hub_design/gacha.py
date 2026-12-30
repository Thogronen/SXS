"""Website only: the Relic Gacha page (the game's Aeonic Gacha), written into gacha_site\\ which build_site.py copies beside the other pages.
Everything seen is the game's own draw screen: the capsule machine, its ten capsules (rig and movements), island scenery, goddess cards, element stones and the timings of a draw.
Practice draws only: nothing in your counts changes. Odds and pools: the released aeonic_gacha.json. Page: gacha.tpl.html, scene: gacha.js.
python gacha.py [data]   data: only the page and its script, keeping the pictures"""
import json, os, re, shutil, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
import released, spine

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = released.SXS; OUT = os.path.join(HERE, 'gacha_site'); ART = os.path.join(OUT, 'gacha')
CELL, COLS = 128, 10
# island: background, ground, and what stands at the sides: picture, side, middle's distance from that edge, foot below the window's edge, size, sway in degrees
ISL = {
    'Verdantglade': ('BgForest', 'ImgGroundForest', [('ImgForst_Ornament1', -1, .5, 60, .72, 3.26), ('ImgFors_tOrnament2', 1, .5, 60, .72, -1.72)]),
    'Cinder Ridge': ('BgMountain', 'ImgGroundMountain', [('ImgMountain_tOrnament1', -1, .5, 110, .7, 2.27), ('ImgMountain_tOrnament2', 1, .5, 60, .74, -1.55)]),
    'Aqualis': ('BgMarsh', 'ImgGroundMarsh', [('ImgMarsh_Ornament1', -1, .5, 60, .78, 3.81), ('ImgMarsh_Ornament2', 1, .5, 60, .78, -1.57)]),
    'Loong Haven': ('BgDragon', 'ImgGroundDragon', [('ImgDragon_Ornament3', -1, .5, 40, .74, 0), ('ImgDragon_Ornament2', -1, 1.25, 90, .6, -1.6), ('ImgDragon_Ornament4', 1, .5, 40, .84, 0), ('ImgDragon_Ornament1', 1, 1.2, 60, .72, 1.58)]),
    'Aethyris': ('BgFeathers', 'ImgGroundFeathers', [('ImgFeathers_Ornament03', -1, .3, -60, .72, 0), ('ImgFeathers_Ornament02', -1, .3, 50, .72, 1.6), ('ImgFeathers_Ornament04', 1, .5, -100, .72, 0), ('ImgFeathers_Ornament01', 1, .36, 40, .74, -1.58)]),
    'Harpadia': ('BgToy', 'ImgGroundToy', [('ImgToy_Ornament2', -1, .5, -40, 1, 0), ('ImgToy_Ornament1', -1, .72, -60, .8, 3.26), ('ImgToy_Ornament3', -1, 1.9, 20, .8, 0), ('ImgToy_Ornament4', 1, .46, 20, .8, -1.72)]),
    'Ignis': ('BgLgnis', 'ImgGroundLgnis', [('ImgLgnis_Ornament1', -1, .5, 20, .82, 0), ('ImgLgnis_Ornament2', -1, 1.7, 10, .8, 2.6), ('ImgLgnis_Ornament3', 1, .5, 20, .82, 0), ('ImgLgnis_Ornament4', 1, 2.2, 10, .8, -1.72)]),
    'Aeperis': ('BgGameS6', 'BgGroundGameS6', [('ImgGameS6_Ornament4', -1, 2, -60, .9, 2.6), ('ImgGameS6_Ornament1', -1, .3, 60, .68, 0), ('ImgGameS6_Ornament3', 1, 2, -60, .9, -2), ('ImgGameS6_Ornament2', 1, .46, 50, .74, 0)])}
RUNE = {'Wind': 1, 'Fire': 2, 'Dark': 3, 'Water': 4, 'Light': 5}      # the mark on a capsule; 6 = the plain one
raw = apk = None


def bundle(name):
    import UnityPy
    global raw, apk
    if raw is None:
        raw = open(os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes'), 'rb').read(); apk = zipfile.ZipFile(os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk'))
    h = re.search(re.escape(name.encode()) + rb' \x00([0-9a-f]{32})', raw)[1].decode(); return UnityPy.load(apk.read(f'assets/yoo/DefaultPackage/{h}.bundle'))


def images(name, want=None):
    T = {}
    for p, o in bundle(name).container.items():
        n = p.split('/')[-1].rsplit('.', 1)[0]
        if o.type.name in ('Texture2D', 'Sprite') and (want is None or n.lower() in want):
            im = o.read().image.convert('RGBA')
            if n not in T or im.width * im.height > T[n].width * T[n].height: T[n] = im
    return T


BADGE = (301, 302, 303, 304, 311)


def trim_item(i):
    from p_one import trim
    trim(f'items/{i}'); return Image.open(os.path.join(HERE, 'sprites', f'trim_items_{i}.png')).convert('RGBA')


JOBS = []
def save(im, name, width=None, q=60): JOBS.append((im, name, width, q))
def write(j):
    im, name, width, q = j
    if width and im.width > width: im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(os.path.join(ART, name + '.avif'), 'AVIF', quality=q, speed=6)


def machine():
    """The machine's two layers as pictures, the capsules as a live rig -> rig.json"""
    import rig_export as X
    F = {}
    for o in bundle('defaultpackage_assets_prefabs_ui_chestgacha.bundle').objects:
        if o.type.name == 'TextAsset': d = o.read(); F[d.m_Name] = d.m_Script.encode('utf-8', 'surrogateescape')
        elif o.type.name == 'Texture2D': d = o.read(); F[d.m_Name + '.png'] = d.image.convert('RGBA')
    def load(n):
        t = F[n + '.atlas'].decode('utf-8-sig'); R = spine.atlas(t); page = next(iter(R.values()))['page']
        return spine.read(F[n + '.skel']), R, {page: spine.premultiply(F[n + '.png'], 'pma: true' in t or 'pma:true' in t)}
    box = (-345, -55, 345, 1260)
    for n, f in (('ui_niuDanJi_02', 'back'), ('ui_niuDanJi_01', 'front')):
        D, R, T = load(n); a = D['anims']['loop']; save(spine.draw(spine.geometry(D, D['skins'], a, 0, spine.pose(D, a, 0)), R, T, box, 1, 1), f, q=72)
    D, R, T = load('ui_niuDanJi_qiu'); looks = {f'{q}{e}': [f'qiu_{q}', f'quan_{q}', f'fuwen_{e}'] for q in range(1, 6) for e in range(1, 7)}
    keep = [f'{k}_{i:02d}' for k in ('qiu', 'shock') for i in range(1, 11)] + ['obtain_02', 'obtain_03']
    J = X.rig(D, R, T, looks, {k: D['anims'][k] for k in keep}, {'gc': list(looks)})
    s = os.path.join(HERE, 'sprites'); save(Image.open(os.path.join(s, 'rg_gc.webp')).convert('RGBA'), 'caps', q=74)
    for f in ('rg_gc.webp', 'rgs_gc.webp'): os.remove(os.path.join(s, f))
    json.dump(J, open(os.path.join(ART, 'rig.json'), 'w'), separators=(',', ':'))
    S = {k['name']: k for k in D['skins']}; a = D['anims']['obtain_02']       # one still capsule per rarity for the odds
    for q in range(2, 6): save(spine.draw(spine.geometry(D, [S[f'qiu_{q}'], S[f'quan_{q}'], S['fuwen_6']], a, 0, spine.pose(D, a, 0)), R, T, (-140, -59, 140, 221), .4, 2), f'cap{q}', q=70)


def pictures(pools, icon):
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(ART); machine()
    A = {}
    for f in ('forest', 'mountain', 'marsh', 'dungeon', 'feathers', 'toy', 'lgnis', 'gem', 'element'): A.update(images(f'defaultpackage_assets_image_ui_chestgacha_chestgachabg_{f}bg.bundle'))
    A.update(images('defaultpackage_assets_image_ui_chestgacha_chestelementgacha_atlas.bundle'))
    half = A['ImgGroundToy']; toy = Image.new('RGBA', (half.width * 2, half.height)); toy.paste(half, (0, 0)); toy.paste(half.transpose(Image.FLIP_LEFT_RIGHT), (half.width, 0)); A['ImgGroundToy'] = toy      # the game mirrors it
    for bg, ground, orn in ISL.values():
        b = A[bg]; m = round(b.width * .006); save(b.crop((m, m, b.width - m, b.height)).convert('RGB'), bg, 1016, 58); save(A[ground], ground, 1016, 60)
        for o in orn: save(A[o[0]], o[0], q=64)
    for e in RUNE: save(A['Bg' + e].crop((6, 6, A['Bg' + e].width - 6, A['Bg' + e].height)).convert('RGB'), 'Bg' + e, 720, 60); save(A[f'Img{e}Forest'], f'Img{e}Forest', q=60); save(A[f'Item{e}Nor'], f'el{e}', 72, 70); save(A[f'Item{e}Choose'], f'on{e}', 72, 70)
    save(A['BgLightChest'], 'beam', 440, 55); save(A['ImgStar'], 'star', q=70); save(A['BtnChestNor'], 'stone', 132, 70)
    P = images('defaultpackage_assets_image_ui_pray.bundle'); save(P['ImgLight'], 'flare', 640, 60)
    M = images('defaultpackage_assets_image_ui_common.bundle', {'imgmask_piece', 'imgmask_piecetop', 'imgbias'})      # how the game cuts a relic's picture into its shard, and the stripes behind results
    save(M['ImgMask_Piece'], 'piece', q=80); save(M['ImgMask_PieceTop'], 'piecerim', q=80); save(M['ImgBias'], 'stripe', q=90); save(Image.open(os.path.join(HERE, 'sprites', 'q_rstar.webp')).convert('RGBA'), 'rstar', q=80)
    for i in BADGE: save(trim_item(i), f'badge{i}', 56, 70)
    for q in ('Blue', 'Purple', 'Orange', 'Gold'): save(A['IconCard_' + q], 'card_' + q.lower(), q=70)
    I = {}
    for f in sorted(set(re.findall(rb'defaultpackage_assets_image_itemicon_treasure_\w+_noatlas\.bundle', raw))): I.update({k.lower(): v for k, v in images(f.decode(), {x.lower() for x in icon.values()}).items()})
    miss = [x for x, n in icon.items() if n.lower() not in I]
    if miss: raise SystemExit(f'{len(miss)} relics without a picture: {miss[:8]}')
    for k, (_, _, own) in enumerate(pools):      # one sheet per pool: only the pool you look at is fetched
        sheet = Image.new('RGBA', (COLS * CELL, -(-len(own) // COLS) * CELL))
        for i, x in enumerate(own):
            im = I[icon[x].lower()].copy(); im.thumbnail((CELL - 6, CELL - 6), Image.LANCZOS); sheet.alpha_composite(im, ((i % COLS) * CELL + (CELL - im.width) // 2, (i // COLS) * CELL + (CELL - im.height) // 2))
        save(sheet, f'pool{k}', q=58)
    for k, n in enumerate((1, 2, 3, 4, 7, 9, 11, 12)): save(Image.open(os.path.join(HERE, 'sprites', f'kit_isl_{n}.png')).convert('RGBA'), f'isl{k}', 76, 70)
    with ThreadPoolExecutor(6) as p: list(p.map(write, JOBS))


def facts():
    """-> the released pools, odds and prices for the script, and each relic's picture name"""
    import sqlite3
    from relics_data import load
    G = json.load(open(released.path('sim_port/data/aeonic_gacha.json'), encoding='utf-8')); R = load('relics')['page']['relics']
    pools = [[p['island'], p['name'], [x for x in p['relic_ids'] if str(x) in R]] for p in sorted(G['pools'], key=lambda p: p['order'])]; ids = sorted({x for p in pools for x in p[2]})
    con = sqlite3.connect('file:' + os.path.join(ROOT, 'data', 'sxs_public.db').replace('\\', '/') + '?mode=ro', uri=True)
    icon = {c: r.split('/')[-1] for c, r in con.execute(f'select ClassId, RawIcon from TbItemInfo where ClassId in ({",".join(map(str, ids))})')}
    # what a draw costs, how many shards one drop holds and what a relic you already have turns into: the game's tables
    cost, drop = {}, {}
    for kind, chest, item in con.execute("select GachaType, ChestId, CostItemId from TbGachaInfo where GachaClassType = 'TreasureGacha'"):
        rules, price = con.execute('select RewardRules, CostItems from TbChestInfo where ClassId = ?', (chest,)).fetchone(); cost[kind] = [item, json.loads(price)[str(item)]]
        for rule in json.loads(rules):
            for x in json.loads(con.execute('select IdList from TbRewardRuleInfo where Id = ?', (rule,)).fetchone()[0]):
                sel, lo, hi = con.execute('select RandomItemRangeSelector, MinCount, MaxCount from TbRandomRewardInfo where Id = ?', (x,)).fetchone(); sel = json.loads(sel)
                if sel['IsPiece']: assert lo == hi and drop.setdefault(kind, lo) == lo
    again = dict(con.execute("select Quality, max(AgioAmount) from TbItemInfo where ItemType = 'Treasure' group by 1"))
    data = {'cell': CELL, 'cols': COLS, 'relics': {x: [R[str(x)]['n'], R[str(x)]['q'], R[str(x)]['el']] for x in ids}, 'pools': pools,
            'badges': {k: {kind: v for kind, v in b.items() if kind != 'Other'} for k, b in G['badge_probs'].items()}, 'isl': ISL, 'rune': RUNE, 'cost': cost, 'drop': drop, 'again': again}
    return data, pools, icon, ids


def script(data, art="n => `gacha/${n}.avif`", rigjson="fetch('gacha/rig.json').then(r => r.json())", phone='false'):
    js = open(os.path.join(HERE, 'rig.js'), encoding='utf-8').read(); rig = js[js.index('const RAD'):js.index("// the weapons' sheet")]
    return open(os.path.join(HERE, 'gacha.js'), encoding='utf-8').read().replace('@RIGJSON', rigjson).replace('@RIG', rig).replace('@DATA', json.dumps(data, ensure_ascii=False, separators=(',', ':'))).replace('@ART', art).replace('@PHONE', phone)


def main():
    import p_pray, p_relics3
    data, pools, icon, ids = facts()
    if sys.argv[1:] != ['data']: pictures(pools, icon)
    css = lambda t, *starts: '\n'.join(l for l in t.split('\n') if l.startswith(starts))       # the bar and the results panel are the prayer page's
    look = (css(p_pray.C.CSS, '.sbar', '*{') + '\n' + css(p_pray.CSS, '.pry{', '.sbar', '.pry .phs', '.pry .phl', '.pry .phf')).replace('url(@SK)', 'none').replace('F1', "'M PLUS Rounded 1c'").replace('F2', "'Asap Condensed'")
    open(os.path.join(OUT, 'gacha.js'), 'w', encoding='utf-8', newline='').write(script(data))
    tpl = open(os.path.join(HERE, 'gacha.tpl.html'), encoding='utf-8').read()
    for f, n in (('gacha.html', ''), ('gacha-night.html', '-night')):
        open(os.path.join(OUT, f), 'w', encoding='utf-8', newline='').write(tpl.replace('@CSS', look).replace('@HOMEICON', p_relics3.HOME).replace('@N', n).replace('@CLS', ' n' if n else ''))
    Z = {f: os.path.getsize(os.path.join(ART, f)) // 1000 for f in os.listdir(ART)}
    print(len(ids), 'relics,', len(pools), 'pools,', sum(Z.values()), 'KB of pictures, largest', sorted(((v, k) for k, v in Z.items()), reverse=True)[:6])


if __name__ == '__main__':
    main()
