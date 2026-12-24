"""Full-body class art (UI/Role ImgNan = male, ImgNv = female) and a portrait cut from it for the profile card. Read-only on the game files.
Which picture is which class: the off-hand in the art (book Sorcerer, orb Sage, shield Knight; TbEquipTypeInfo)."""
import os, re, zipfile
import UnityPy
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); SP = os.path.join(HERE, 'sprites')
CLS = {2: 'Fashi', 3: 'Zhanshi', 4: 'Doushi', 5: 'Huwei', 6: 'Shushi', 7: 'Xianzhe'}
# middle of the face, as a share of the trimmed picture
FACE = {'Fashi_m': (.6, .1), 'Zhanshi_m': (.565, .13), 'Doushi_m': (.515, .13), 'Huwei_m': (.55, .1), 'Shushi_m': (.445, .125), 'Xianzhe_m': (.53, .2),
        'Fashi_f': (.46, .29), 'Zhanshi_f': (.625, .2), 'Doushi_f': (.7, .17), 'Huwei_f': (.53, .31), 'Shushi_f': (.45, .31), 'Xianzhe_f': (.5, .16)}

if __name__ == '__main__':
    b = open(os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes'), 'rb').read()
    B = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e]{3,400}\.bundle) \x00([0-9a-f]{32})', b)}
    z = zipfile.ZipFile(os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk'))
    for g, s in (('nan', 'm'), ('nv', 'f')):
        for n, c in CLS.items():
            env = UnityPy.load(z.read('assets/yoo/DefaultPackage/%s.bundle' % B[f'defaultpackage_assets_image_ui_role_img{g}_{n}.bundle']))
            im = next(o for o in env.objects if o.type.name == 'Texture2D').read().image.convert('RGBA')
            im = im.crop(im.getchannel('A').point(lambda a: 255 if a > 20 else 0).getbbox())
            k = f'{c}_{s}'; x, y = FACE[k]; H = 1.0 * max(im.size); w = H * .29; h = w * 184 / 122; x0 = x * im.width - w / 2; y0 = y * im.height - h * .4
            p = im.crop((round(x0), round(y0), round(x0 + w), round(y0 + h))).resize((244, 368), Image.LANCZOS); p.save(os.path.join(SP, f'face_{k}.webp'), quality=88, method=6)
            im.thumbnail((900, 900), Image.LANCZOS); im.save(os.path.join(SP, f'role_{k}.webp'), quality=88, method=6)
