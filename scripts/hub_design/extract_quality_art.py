"""Rarity rings and stars of the game's item icons (UI/ItemQuality, UI/Common), into sprites\\q_*.webp. Read-only on the game files."""
import os, re, zipfile, UnityPy
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); SP = os.path.join(HERE, 'sprites')
WANT = {'ImgQuality_Blue': 'ring0', 'ImgQuality_Purple': 'ring1', 'ImgQuality_Orange': 'ring2', 'ImgQuality_Gold': 'ring3', 'ImgQuality_Red': 'ring4', 'ImgQuality_Multicolour': 'ring5',
        'ImgQuality_Star2': 'star0', 'ImgQuality_Star3': 'star1', 'ImgQuality_Star4': 'star2', 'ImgQuality_Star5': 'star3', 'ImgQuality_Star6': 'star4', 'ImgQuality_StarMul': 'star5', 'ImgStar_Bg': 'starx',
        'ImgTreasureQuality_Purple': 'glow1', 'ImgTreasureQuality_Orange': 'glow2', 'ImgTreasureQuality_Gold': 'glow3'}
b = open(os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes'), 'rb').read()
B = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e]{3,400}\.bundle) \x00([0-9a-f]{32})', b)}
z = zipfile.ZipFile(os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk'))
for n in ('itemquality', 'common'):
    for o in UnityPy.load(z.read('assets/yoo/DefaultPackage/%s.bundle' % B[f'defaultpackage_assets_image_ui_{n}.bundle'])).objects:
        if o.type.name == 'Sprite':
            d = o.read(); k = WANT.get(d.m_Name)
            if k: d.image.convert('RGBA').save(os.path.join(SP, f'q_{k}.webp'), quality=92, method=6); print(k, end=' ')
