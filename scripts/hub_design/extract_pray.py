"""The Goddess Statue's prayer scene from the APK (UI/Pray + the prefabs SkillGachaPanel and GachaResultPanel) into sprites\\pray_*. Read-only on game files.
Timings and positions used by pray.js come from the same prefabs: GachaStarsFly (ten stars), GachaResultPanel_OneGacha, _OneGacha_Pieces and GachaResultPanelQuality (one prayer)."""
import collections, json, os, re, sys, zipfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); SP = os.path.join(HERE, 'sprites')
import UnityPy
import p_class as C
raw = open(os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes'), 'rb').read()
h = re.search(rb'defaultpackage_assets_image_ui_pray\.bundle \x00([0-9a-f]{32})', raw)[1].decode()
env = UnityPy.load(zipfile.ZipFile(os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk')).read(f'assets/yoo/DefaultPackage/{h}.bundle'))
T, best = {}, {}
for p, o in env.container.items():
    n = p.split('/')[-1].rsplit('.', 1)[0]
    if o.type.name in ('Texture2D', 'Sprite'):
        im = o.read().image.convert('RGBA')
        if n not in T or im.width * im.height > T[n].width * T[n].height: T[n] = im      # the full picture, not the cut-out one
for a, b in (('BG_Goddess', 'pray_bg1'), ('BG_GoddessSeniorl', 'pray_bg2')): T[a].convert('RGB').save(f'{SP}/{b}.jpg', quality=88)
for a, b in (('ImgGoddess', 'pray_her1'), ('ImgGoddess_Senior', 'pray_her2')): T[a].save(f'{SP}/{b}.webp', quality=88, method=6); print(a, T[a].size)
# lights: two flares, the beam (the game mirrors one half), the four rarity rings
beam = Image.new('RGBA', (544, 640)); beam.paste(T['ImgPray_LightBeam'], (0, 0)); beam.paste(T['ImgPray_LightBeam'].transpose(Image.FLIP_LEFT_RIGHT), (272, 0))
at, fx = {}, Image.new('RGBA', (1312, 1056))
def put(k, im, x, y): fx.paste(im, (x, y)); at[k] = [x, y, im.width, im.height]
put('flare', T['ImgLight'].resize((585, 520), Image.LANCZOS), 0, 0); put('flareo', T['ImgLight_Orange'].resize((585, 520), Image.LANCZOS), 0, 528); put('beam', beam, 592, 0)
for i, (k, n) in enumerate((('w', 'White'), ('b', 'Blue'), ('p', 'Purple'), ('o', 'Orange'))):
    im = T['ImgQuality_' + n]; q = Image.new('RGBA', (300, 300)); q.paste(im, ((300 - im.width) // 2, (300 - im.height) // 2)); put(k, q.resize((176, 176), Image.LANCZOS), 592 + i * 180, 648)
fx.save(f'{SP}/pray_fx.webp', quality=90, method=6); json.dump(at, open(os.path.join(HERE, 'pray.json'), 'w'), separators=(',', ':')); print(at)
