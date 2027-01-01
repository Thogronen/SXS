"""Big picture sheets cut into strips for the website, so a page fetches only the strips it shows (31 Dec: the relics page showed 25 pictures and fetched 1,344).
cut(sheet, columns, rows, rows per strip) -> (addresses, rows per strip). On the design canvas it stays one sheet: every strip would need its own upload.
JS places a picture with cellAt(sheet, k): sheet = [addresses, columns, rows per strip]."""
import os
from PIL import Image
import core
from p_one import url
HERE = os.path.dirname(os.path.abspath(__file__)); SP = os.path.join(HERE, 'sprites'); Image.MAX_IMAGE_PIXELS = None
JS = "const cellAt = ([u, c, p], k) => `background-image:url(${u[Math.floor(k / c / p)]});background-size:${c * 100}% ${p * 100}%;background-position:${k % c / (c - 1) * 100}% ${p > 1 ? Math.floor(k / c) % p / (p - 1) * 100 : 0}%`;\n"


def cut(name, rows, per):
    if not core.MODE.get('site') or rows <= per: return [url(name)], rows
    src = os.path.join(SP, name); stem = os.path.splitext(name)[0]; n = -(-rows // per); out = [f'{stem}_s{k}.webp' for k in range(n)]; im = None
    for k, f in enumerate(out):
        o = os.path.join(SP, f)
        if os.path.exists(o) and os.path.getmtime(o) >= os.path.getmtime(src): continue
        if im is None: im = Image.open(src).convert('RGBA'); h = im.height // rows * per; assert im.height % rows == 0, (name, im.size, rows)
        s = Image.new('RGBA', (im.width, h)); s.paste(im.crop((0, k * h, im.width, min(im.height, (k + 1) * h))), (0, 0)); t = f'{o}.{os.getpid()}'; s.save(t, 'WEBP', lossless=True, method=2)
        try: os.replace(t, o)
        except PermissionError: os.remove(t)          # another page's build made the same strip first and is reading it
    return [url(f) for f in out], per
