"""The game's painted scenes for the wiki headers, out of the APK into data\\icons\\scenes (read-only on game files)."""
import os, sys; sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import game_files
import os, re, sys, zipfile, collections
ROOT = r'C:\Github\SXS'; sys.path.insert(0, ROOT + r'\scripts'); import yoo_manifest, UnityPy
MAN = game_files.MAN; OUT = ROOT + r'\data\icons\scenes'
WANT = r'UI/(ChestGacha/ChestGachaBg/|Notes/DailyDungeon/Map_\d+/(DetailBg|ListImg)|Notes/MopUp/Bg/|Notes/Stage/ImgInletBg|Notes/Therion/|Treasure/Img|Pet/Img(Bg_Pet|Ability_Bg)|PetsDrawCards/ImgBg|Gem/ImgBg|Cooking/Bg|CollectBook/NewCollectBook/ImgBg|Pray/|ArrestMonster/ImgBg|ColorfulSkillTabs/ImgBg|NPC/NpcBgFavor/BG_NPCFavor_(BaoShi|BingHuo|Dragon|Forest|M|S|D|T|Y)|World/ImgBg|Legion/ImgBg|Loading/ImgBg_loading|Skill[^/]*/Img[^/]*Bg|Equip[^/]*/Img[^/]*Bg|TeamChallenge/ImgBg_Comp)'
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); want = [p for p in (x['path'] for x in yoo_manifest.parse(MAN)[0]) if re.search(WANT, p) and p.lower().endswith(('.png', '.jpg'))]
    B = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(MAN, 'rb').read())}; z = game_files.Pack(); by = collections.defaultdict(set)
    for p in want:
        d = os.path.dirname(p); names = []
        while d and d != 'Assets': names.append('defaultpackage_' + d.lower().replace('/', '_') + '.bundle'); d = os.path.dirname(d)
        own = 'defaultpackage_' + re.sub(r'\.\w+$', '', p).lower().replace('/', '_') + '.bundle'
        bn = next((n for n in [own] + names if n in B), None) or next((k for k in B if re.sub(r'\.\w+$', '', p).lower().replace('/', '_') in k), None)
        if bn: by[bn].add(os.path.splitext(os.path.basename(p))[0])
        else: print('no bundle', p)
    for bn, names in by.items():
        try: env = UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{B[bn]}.bundle'))
        except KeyError: print('not in apk', bn, len(names)); continue
        for o in env.objects:
            if o.type.name == 'Texture2D':
                t = o.read()
                if t.m_Name in names and min(t.m_Width, t.m_Height) >= 150: t.image.save(os.path.join(OUT, t.m_Name + '.png'))
