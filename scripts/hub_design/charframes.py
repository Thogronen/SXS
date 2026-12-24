"""Walking and standing frames of the game character for the map page: sprites/char_<sex>.webp, 12 walking frames (home/walk_01) then 6 standing (map/idle_01), one row.
python charframes.py [male female] [--look body_0_M_012,hair_M_02,...]"""
import sys, chardraw as C
from PIL import Image
BOX, SCALE, WALK, IDLE = (-150, -24, 150, 366), .3, 12, 6

def example(g):
    """the example outfit the map character wears: Gilded Ephemera, Scarlet Dreamtail, Chomusuke Plushie (all from paid outfit packs)"""
    G, n = ('M', 82) if g == 'male' else ('F', 83)
    return [x for x in C.look(g) if not x.startswith(('body_', 'hair_'))] + [f'body_0_{G}_{n:03}', f'hair_{G}_95', 'headOrnament_2_G_030']

def sheet(g, names=None):
    D, R, X = C.load(g); names = names or example(g)
    F = [C.frame(D, R, X, names, a, D['anims'][a]['dur'] * i / n, BOX, SCALE) for a, n in (('home/walk_01', WALK), ('map/idle_01', IDLE)) for i in range(n)]
    w, h = F[0].size; S = Image.new('RGBA', (w * len(F), h))
    for x, f in enumerate(F): S.paste(f, (x * w, 0))
    return S, (w, h)

if __name__ == '__main__':
    for g in [a for a in sys.argv[1:] if a in ('male', 'female')] or ['male', 'female']:
        S, c = sheet(g); S.save(f'sprites/char_{g}.webp', quality=90, method=5); print(g, c, S.size)
