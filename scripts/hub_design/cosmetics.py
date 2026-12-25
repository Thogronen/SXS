"""Everything a character can wear -> data/cosmetics.csv, notes counts, icons in sprites/cosm/.
Names are the game's English ones. 'hidden' rows are ones a player could not be shown to have seen."""
import released
import re, sqlite3, json, csv, collections, os, spine, charlib, chardraw as C
ROOT = charlib.ROOT
c = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
J = lambda s: json.loads(s) if s else {}
SLOT = dict(ClothesAppearance='Outfit', HairAppearance='Hair', HeadAppearance='Headwear', FaceAppearance='Face', FacePaintAppearance='Face paint',
            BackAppearance='Back', MainWeaponAppearance='Main weapon look', SecondWeaponAppearance='Off-hand look', HonorTitle='Title')
# who gives it, in player words ('?' marks a paid route)
SRC = dict(TbActivityAppearanceGiftInfo='Paid outfit pack', TbShopGoodsInfo='Shop', TbSpecialGachaAwardGroupInfo='Event draw', TbActivitySpecialGachaInfo='Event draw',
  TbNpcProfileInfo='Companion bond', TbChestInfo='Chest', TbAccumulatedPayAwardInfo='Total spending reward (paid)', TbActivitySignDaysInfo='Event sign-in',
  TbAstrologicalSeasonTopAwardInfo='Season rank reward', TbDomainTeamChallengeAwardInfo='Team challenge', TbActivtyLinkagePuzzleTaskInfo='Collaboration event',
  TbMailSendTimerInfo='Mailed gift', TbTaskInfo='Quest', TbBattlePassLevelInfo='Battle pass', TbActivityPayGiftInfo='Paid event pack', TbStepAwardInfo='Event milestone',
  TbEquipInfo='Comes with the gear', TbGameSettings='Given by the game', TbFreeRewardInfo='Free reward')
src = collections.defaultdict(list)
for i, t, r in c.execute('select item_id, source_table, role from item_flows where item_id in (select ClassId from TbAppendAppearanceInfo)'):
    if t == 'TbEquipInfo' or (t != 'TbRewardRuleInfo' and r in ('reward', 'shop_good', 'drop')):
        s = SRC.get(t, 'Event' if t.startswith('TbActiv') else 'Reward')
        if s not in src[i]: src[i].append(s)
pool = {i for i, in c.execute("select distinct item_id from item_flows where source_table='TbRewardRuleInfo'")}
# collection points a piece gives, by rarity (they raise the appearance level, which gives stats)
exp = {}
for _, types, qual, pts in c.execute('select * from TbFashionExpGroupInfo'):
    for t in J(types):
        for q, p in zip(J(qual), J(pts)): exp[t, q] = p
spineskin = {r[0]: r[1:] for r in c.execute('select Id, SkinName, SkinType, HasDye, BundleName, SkinUseType from TbSpineSkinInfo')}

# which pictures we really have
rigs = {}
for g in ('male', 'female'):
    D, R, X = C.load(g); rigs[g] = ({s['name']: s for s in D['skins']}, R, X)
def weaprig(b, pre):
    T = charlib.texts(b + '.bundle'); D = spine.read(T[pre + '.skel'], want=()); X = charlib.Textures(); X.index('male')
    return {s['name']: s for s in D['skins']}, spine.atlas(T[pre + '.atlas'].decode('utf-8-sig')), X
extra = dict(pWeapon=weaprig('pweapon', 'primaryWeapon'), sWeapon=weaprig('sweapon', 'secondaryWeapon'), backDecoration=weaprig('backdecoration', 'backDecoration'))
pages = {}
def has_art(rig, name):
    S, R, X = rig
    if name not in S: return False
    paths = [a['path'] for a in S[name]['a'].values() if a['t'] in ('region', 'mesh', 'linked')]
    return bool(paths) and all(p in R and R[p]['page'] in X.where for p in paths)

# icons
icons = {}
for n in charlib.B:
    if '_image_itemicon_appearance_' in n or '_image_itemicon_equip' in n: icons[n] = None
import UnityPy
pics = {}
for n in icons:
    for o in charlib.load(n).objects:
        if o.type.name == 'Sprite': pics.setdefault(o.peek_name(), o)
os.makedirs('sprites/cosm', exist_ok=True)

rows = []
for cid, sd, name, q, kind, icon in c.execute('select a.ClassId, a.SkinDict, i.Name_en, i.Quality, i.ItemType, i.RawIcon from TbAppendAppearanceInfo a join TbItemInfo i using(ClassId)'):
    sd = J(sd); how = src.get(cid, []); r = dict(item_id=cid, name=name or '', slot=SLOT[kind], rarity=q, who='/'.join(sd) or 'Anyone',
        obtained='; '.join(how) or ('Reward pool, giver unknown' if cid in pool else ''), collection_points=exp.get((kind, q), ''), dye=0)
    art = []; walk = []; skins = []
    for gender, sid in sd.items():
        sn, st, dye, bundle, use = spineskin.get(sid, (None,) * 5)
        skins.append(sn or ''); r['dye'] |= int(dye or 0)
        rig = extra.get(st) if st in extra else rigs[gender.lower()]
        art.append(bool(sn) and has_art(rig, sn))
        walk.append(bool(sn) and st not in ('pWeapon', 'sWeapon') and has_art(rig, sn))  # back pieces: hung on the walker from their own rig
    key = (icon or '').split('/')[-1]; have = key in pics
    if have and not os.path.exists(f'sprites/cosm/{key}.webp'): pics[key].read().image.save(f'sprites/cosm/{key}.webp', quality=88)
    r.update(skin='/'.join(skins), icon=key if have else '', art=int(bool(art) and all(art)) if sd else '', on_walker=int(bool(walk) and all(walk)))
    why = [w for w, bad in (('no English name', not name), ('placeholder name', bool(re.search(r'_\d|[\u3000-\u9fff]', name or ''))), ('no known way to get it', not how), ('picture missing', (sd and not r['art']) or (not sd and not have and kind != 'HonorTitle'))) if bad]
    r['hidden'] = '; '.join(why); rows.append(r)
# the free looks picked when a character is made (no names in game)
n = collections.Counter()
FREE = dict(faceShape='Face shape', body='Outfit', brow='Brows', ethnicity='Ears and horns', eye='Eyes', mouth='Mouth', hair='Hair', facePaint='Face paint', faceDecoration='Face', headDecoration='Headwear')
for sid, (sn, st, dye, bundle, use) in spineskin.items():
    if use != 'Free' or st not in FREE: continue
    have = {g: has_art(rigs[g], sn) for g in rigs}; who = [g.title() for g in have if have[g]]
    n[st, '/'.join(who)] += 1
    rows.append(dict(item_id='', name=f'{FREE[st]} choice {n[st, "/".join(who)]}', slot=FREE[st], rarity='', who='/'.join(who), obtained='Character creator', collection_points='',
        dye=int(dye or 0), skin=sn, icon='', art=int(bool(who)), on_walker=int(bool(who)), hidden='' if who else 'picture missing'))
with open(f'{ROOT}/data/cosmetics.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows;', sum(not r['hidden'] for r in rows), 'shown')
for s in dict.fromkeys(r['slot'] for r in rows):
    x = [r for r in rows if r['slot'] == s]; v = [r for r in x if not r['hidden']]
    print(f'{s:18} all {len(x):4}  shown {len(v):4}  walker {sum(r["on_walker"] for r in v):4}')
print(collections.Counter(r['hidden'] for r in rows if r['hidden']).most_common(8))
print(collections.Counter(o for r in rows if not r['hidden'] for o in r['obtained'].split('; ')).most_common())
