"""Pictures for the companions page: a large painting of everyone, four frames (tier S gold, A silver, B bronze, C plain dark wood), the wall at night. python people_art.py"""
import os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
import p_people as p
from core import SPRITES
SILVER = [(40, 44, 54), (84, 90, 104), (134, 142, 156), (182, 190, 202), (222, 228, 236), (252, 253, 255)]
BRONZE = [(44, 20, 10), (92, 46, 24), (138, 76, 42), (176, 106, 64), (212, 148, 102), (244, 200, 160)]
WOOD = [(20, 12, 9), (44, 27, 20), (66, 42, 31), (88, 58, 43), (112, 78, 58), (146, 108, 82)]
def big(a):
    i, m, W, H = a; src = os.path.join(p.SRC, f'npc_img_{i}.png'); f = os.path.join(SPRITES, f'people_big_{i}.webp')
    if not os.path.exists(src): src = os.path.join(p.SRC, f'npc_portrait_{i}.png')
    t = np.asarray(Image.open(src).convert('RGBA')).astype(float); 
    if t[..., :3][t[..., 3] > 200].mean() < 12: src = os.path.join(p.SRC, f'npc_portrait_{i}.png')      # the game only has a black silhouette
    al = Image.open(src).convert('RGBA').getchannel('A').point(lambda v: 255 if v > 60 else 0); b = al.getbbox(); w, h = b[2] - b[0], b[3] - b[1]
    k = min(1.5, max(1.02, 1.5 if h / w > 1.0 else 1.25)); s = k * H / h
    if w * s < W * .8: s = min(W * .8 / w, 1.9 * H / h)
    n = np.asarray(al)[b[1]:b[1] + int(h * .3), b[0]:b[2]].astype(float).sum(0); c = (n * np.arange(len(n))).sum() / n.sum() / w; c = .6 * c + .2
    p.painting(i, m, W, H, src, s * h / H, .05, c).save(f, quality=84, method=6); return i
def plain(name, w, h, t, ramp, lip):
    """A flat moulding with a thin lip: no carving. lip = colour of the thin inner line."""
    k = 4; W, H, T = w * k, h * k, t * k; y, x = np.mgrid[0:H, 0:W].astype(float); ds = np.stack([x, y, W - 1 - x, H - 1 - y]); d = ds.min(0); s = ds.argmin(0); u = d / T
    z = np.clip(u / .16, 0, 1) * .5 + .28 * np.exp(-((u - .74) / .1) ** 2) - .12 * np.exp(-((u - .5) / .06) ** 2); gy, gx = np.gradient(z * T * .8); l = np.clip(.5 + (gx * .55 + gy * .8) * .34, 0, 1)
    rng = np.random.default_rng(5); g = np.asarray(Image.fromarray((rng.random((90, 1400)) * 255).astype('uint8')).resize((max(W, H) * 1, 90 * 5), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255 - .5
    al = np.where((s == 0) | (s == 2), y, x).astype(int) // 6; ac = d.astype(int); gr = g[(ac * 2) % g.shape[0], al % g.shape[1]]; l = np.clip(l + gr * .5, 0, 1)
    c = np.array(ramp, float); v = l * (len(c) - 1); i = np.minimum(v.astype(int), len(c) - 2); m = c[i] + (c[i + 1] - c[i]) * (v - i)[..., None]; e = (u > .88) & (u < .97); m[e] = lip; m[(u >= .97) & (u < 1)] *= .4
    mit = np.abs(np.minimum(x, W - 1 - x) - np.minimum(y, H - 1 - y)) < k * .35; m[mit & (u < .88)] *= .62
    sh = np.clip(1 - (u - 1) / .3, 0, 1) * 120 * (u >= 1); m[u >= 1] = (20, 10, 14); Image.fromarray(np.dstack([m, np.where(u < 1, 255, sh)]).clip(0, 255).astype('uint8'), 'RGBA').resize((w * 2, h * 2), Image.LANCZOS).save(os.path.join(SPRITES, name), quality=90, method=6)
def frames():
    for t, r, n1, n2 in (('S', p.GOLD, 'people_gilt.webp', 'people_gilt_big.webp'), ('A', SILVER, 'people_fr_a.webp', 'people_fr_a_big.webp'), ('B', BRONZE, 'people_fr_b.webp', 'people_fr_b_big.webp')):
        a, b = {'S': (.34, .3), 'A': (1.1, .9), 'B': (9, 9)}[t]; T, U = {'S': (13, 26), 'A': (12, 24), 'B': (11, 22)}[t]; p.frame(n1, 136, 152, T, r, a); p.frame(n2, 412, 348, U, r, b)
    plain('people_fr_c.webp', 136, 152, 10, WOOD, (150, 120, 84)); plain('people_fr_c_big.webp', 412, 348, 20, WOOD, (150, 120, 84))
def night():
    a = np.asarray(Image.open(p.wall() and os.path.join(SPRITES, 'people_wall.webp')).convert('RGB')).astype(float) / 255; g = a.mean(2, keepdims=True); a = ((a * .8 + g * .2) * np.array([.40, .37, .50])) + np.array([.0, .004, .022]); Image.fromarray((a.clip(0, 1) * 255).astype('uint8')).save(os.path.join(SPRITES, 'people_wall_n.webp'), quality=90)
if __name__ == '__main__':
    frames(); night(); P, _ = p.people()
    with ProcessPoolExecutor(8) as x: list(x.map(big, [(q['id'], q['bg'], 744, 616) for q in P if q['id'] != 8423]))
    o = Image.new('RGB', (9 * 200, 6 * 166)); 
    for k, q in enumerate(P): o.paste(Image.open(os.path.join(SPRITES, f"people_big_{q['id']}.webp")).resize((200, 166)), (k % 9 * 200, k // 9 * 166))
    o.save(sys.argv[1] + '/bigs.jpg', quality=85); f = Image.new('RGB', (4 * 290, 320 + 360), (110, 62, 60))
    for k, n in enumerate(('gilt', 'fr_a', 'fr_b', 'fr_c')):
        a = Image.open(os.path.join(SPRITES, f'people_{n}.webp')).convert('RGBA'); f.paste(a, (k * 290, 0), a); a = Image.open(os.path.join(SPRITES, f'people_{n}_big.webp')).convert('RGBA').resize((280, 237)); f.paste(a, (k * 290, 330), a)
    f.save(sys.argv[1] + '/frames.png'); print(sum(os.path.getsize(os.path.join(SPRITES, f"people_big_{q['id']}.webp")) for q in P) // 1024, 'KB')
