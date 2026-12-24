"""The airship without its rope, plank and post, and those three apart, so the ship can sway while the post and the plank stay put. python ship_moor.py
Two pictures per light: sprites/ship_free_{day,night}.png and sprites/ship_moor_{day,night}.png (same 1205 x 861 frame; the moor one is cut to MOOR)."""
from PIL import Image, ImageDraw
MOOR = (840, 620, 1000, 765)
def mask(size):
    m = Image.new('L', size, 0); d = ImageDraw.Draw(m); R = lambda x0, y0, x1, y1, f=255: d.rectangle((700 + x0 / 2, 450 + y0 / 2, 700 + x1 / 2, 450 + y1 / 2), fill=f)
    R(306, 358, 530, 535); R(380, 280, 500, 410, 0); R(310, 562, 516, 612); R(516, 440, 590, 600); return m
if __name__ == '__main__':
    for t in ('day', 'night'):
        im = Image.open(f'sprites/airship_front_{t}.png').convert('RGBA'); m = mask(im.size); none = Image.new('RGBA', im.size)
        Image.composite(none, im, m).save(f'sprites/ship_free_{t}.png', optimize=True); Image.composite(im, none, m).crop(MOOR).save(f'sprites/ship_moor_{t}.png', optimize=True)
    a = Image.new('RGBA', im.size, (120, 184, 232, 255)); a.alpha_composite(Image.open('sprites/ship_free_day.png')); b = Image.new('RGBA', im.size, (232, 184, 120, 255)); b.alpha_composite(Image.open('sprites/ship_moor_day.png'), MOOR[:2]); o = Image.new('RGB', (800, 1000))
    o.paste(a.crop((800, 600, 1010, 770)).resize((618, 500)), (0, 0)); o.paste(b.crop((800, 600, 1010, 770)).resize((618, 500)), (0, 500)); o.save('out/moor.png')
