"""Rebuild the player's home scene from the game's own prefabs (read-only).

Reads the home theme prefabs (background, ground, house outside, house) and the
furniture prefabs from apk_pull/split_UnityDataAssetPack.apk, walks every active
SpriteRenderer, and composites them at their world positions. Furniture is placed
at the slot transforms of HomeRoot in the Main scene.

Usage (project root): python scripts\\extract_home_scene.py [--ppu 100] [--skin ""]
Output: data\\icons\\home_scene\\  panorama.png, pieces\\<Name>.png, layout.json, layers.csv
"""
import sys, os, re, json, math, zipfile, collections, csv
import UnityPy
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APK = os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk')
MAN = os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes')
CAB = json.load(open(os.path.join(ROOT, 'work', 'cab_index.json')))
OUT = os.path.join(ROOT, 'data', 'icons', 'home_scene')
args = sys.argv[1:]
PPU = float(args[args.index('--ppu') + 1]) if '--ppu' in args else 100.0
SKIN = args[args.index('--skin') + 1] if '--skin' in args else ''   # '' = default look, or 1stAnniversary, Halloween...
NIGHT = '--night' in args
HEAP = args[args.index('--heap') + 1] if '--heap' in args else ''   # cart ore pile: S, SM, M or L (the game shows a bigger pile as rewards build up)

BARE = '--bare' in args    # scene without the furniture (so a page can move the objects itself); also saves the owl and the piled cart alone

z = zipfile.ZipFile(APK)
man = open(MAN, 'rb').read()
BUNDLES = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(
    rb'([\x20-\x7e]{3,400}\.bundle) \x00([0-9a-f]{32})', man)}


def load(name):
    return UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{BUNDLES[name]}.bundle'))


def cab_dep(env, err):
    m = re.search(r'(cab-[0-9a-f]{32})', str(err), re.I)
    if not m: return False
    key = 'CAB-' + m.group(1)[4:].lower()
    dep = CAB.get(key) or CAB.get(key.upper()) or CAB.get(m.group(1))
    if not dep: return False
    env.load_file(z.read(f'assets/yoo/DefaultPackage/{dep}.bundle'))
    return True


def read(env, ptr):
    for _ in range(6):
        try: return ptr.read()
        except FileNotFoundError as e:
            if not cab_dep(env, e): return None
        except Exception: return None
    return None


def quat_z(q):
    return math.degrees(math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)))


class Tree:
    """Transforms of one bundle, for world-space maths."""
    def __init__(self, env):
        self.env = env
        self.T, self.GO = {}, {}
        for o in env.objects:
            if o.type.name == 'Transform':
                self.T[o.path_id] = o.read()
            elif o.type.name == 'GameObject':
                self.GO[o.path_id] = o.read()
        self.kids = collections.defaultdict(list)
        for pid, t in self.T.items():
            f = t.m_Father
            if f and f.path_id: self.kids[f.path_id].append(pid)
        self.go_of = {pid: t.m_GameObject.path_id for pid, t in self.T.items()}

    def name(self, pid):
        g = self.GO.get(self.go_of.get(pid)); return g.m_Name if g else '?'

    def active(self, pid):
        while pid:
            g = self.GO.get(self.go_of.get(pid))
            if g is not None and not g.m_IsActive: return False
            f = self.T[pid].m_Father; pid = f.path_id if f else 0
            if pid not in self.T: break
        return True

    def world(self, pid, origin=(0, 0), stop=None):
        chain, p = [], pid
        while p and p in self.T and p != stop:
            chain.append(self.T[p]); f = self.T[p].m_Father; p = f.path_id if f else 0
        x, y, z_, sx, sy, rot = origin[0], origin[1], 0.0, 1.0, 1.0, 0.0
        for t in reversed(chain):
            lp, ls = t.m_LocalPosition, t.m_LocalScale
            c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            px, py = lp.x * sx, lp.y * sy
            x += px * c - py * s; y += px * s + py * c; z_ += lp.z
            sx *= ls.x; sy *= ls.y; rot += quat_z(t.m_LocalRotation)
        return x, y, z_, sx, sy, rot

    def path(self, pid):
        n = []
        while pid and pid in self.T:
            n.append(self.name(pid)); f = self.T[pid].m_Father; pid = f.path_id if f else 0
        return '/'.join(reversed(n))


SKIP = re.compile(r'(?i)snow|night|rain|shadow_?mask|lightmask|^fx|_fx|particle|glow_?mask|click|select|guide|bubble|redpoint|hud|tip', re.I)


DROP = re.compile(r'(?i)/Front/Roll/|Morning|Evening|RepairNotice|/Txt$|DataText|Bloom|Snow|Ligth|_Light|Light_|Shadow_?Mask|Mask$|Redpoint|TipDot|Bluedot|Click|Guide|Bubble')


def rd(env, ptr):
    for _ in range(8):
        try: return ptr.read()
        except FileNotFoundError as e:
            if not cab_dep(env, e): return None
        except Exception: return None
    return None


def subtree(tree, root_pid):
    sub, stack = set(), [root_pid]
    while stack:
        p = stack.pop(); sub.add(p); stack += tree.kids[p]
    return {tree.go_of[p]: p for p in sub}


def keep(tree, tp, r):
    if HEAP and tp is not None and '/heap/heap_' in tree.path(tp):
        return tree.path(tp) if tree.path(tp).endswith('/heap_' + HEAP) and r.m_Enabled else None
    if tp is None or not r.m_Enabled or not tree.active(tp): return None
    pth = tree.path(tp)
    if DROP.search(pth) or 'Back_Bg' in pth or (NIGHT and 'Glow' in pth): return None
    if not NIGHT and re.search(r'(?i)night|moon', pth): return None
    if NIGHT and re.search(r'(?i)Effect_Day|_Day/|Day_Light', pth): return None
    return pth


def mesh_layer(env, tree, tp, r, origin):
    """Rasterise a MeshRenderer (Spine prefab mesh) into a world-placed image."""
    from UnityPy.helpers.MeshHelper import MeshHandler
    go = tree.GO[tree.go_of[tp]]
    mf = None
    for c in go.m_Component:
        cp = c.component if hasattr(c, 'component') else c
        if cp.type.name == 'MeshFilter': mf = rd(env, cp)
    if mf is None or not mf.m_Mesh.path_id: return None
    mesh = rd(env, mf.m_Mesh)
    if mesh is None: return None
    texs = []
    for mp in r.m_Materials:
        m = rd(env, mp) if mp.path_id else None
        if m is None or re.match(r'(?i)fx_|eff_', m.m_Name): texs.append(None); continue
        t = None
        for k, v in m.m_SavedProperties.m_TexEnvs:
            if k == '_MainTex' and v.m_Texture.path_id: t = rd(env, v.m_Texture)
        texs.append(t.image.convert('RGBA') if t is not None else None)
    if not any(texs): return None
    h = MeshHandler(mesh); h.process()
    V, UV, C = h.m_Vertices, h.m_UV0, h.m_Colors
    if not V or not UV: return None
    x, y, z_, sx, sy, rot = tree.world(tp, origin)
    c_, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    W = [(x + (v[0] * sx) * c_ - (v[1] * sy) * s_, y + (v[0] * sx) * s_ + (v[1] * sy) * c_) for v in V]
    x0 = min(w[0] for w in W); x1 = max(w[0] for w in W); y0 = min(w[1] for w in W); y1 = max(w[1] for w in W)
    cw, ch = int((x1 - x0) * PPU) + 2, int((y1 - y0) * PPU) + 2
    if cw * ch > 6000 * 6000 or cw < 2 or ch < 2: return None
    canvas = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    P = [((w[0] - x0) * PPU, (y1 - w[1]) * PPU) for w in W]
    from PIL import ImageDraw
    for si, tris in enumerate(h.get_triangles()):
        tex = texs[min(si, len(texs) - 1)]
        if tex is None: continue
        TW, TH = tex.size
        for a, b, c in tris:
            (ax, ay), (bx, by), (cx, cy) = P[a], P[b], P[c]
            (au, av), (bu, bv), (cu, cv) = [(UV[i][0] * TW, (1 - UV[i][1]) * TH) for i in (a, b, c)]
            det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(det) < 1e-6: continue
            bx0, by0 = int(min(ax, bx, cx)), int(min(ay, by, cy))
            bx1, by1 = int(max(ax, bx, cx)) + 2, int(max(ay, by, cy)) + 2
            # dest (x,y) -> source (u,v), solved for the triangle
            ia = ((cy - ay) / det, -(cx - ax) / det, -(by - ay) / det, (bx - ax) / det)
            def m(su, sv, ou, ov):
                A = (su * ia[0] + sv * ia[2]); B_ = (su * ia[1] + sv * ia[3])
                return A, B_
            du1, du2 = bu - au, cu - au; dv1, dv2 = bv - av, cv - av
            A, B_ = du1 * ia[0] + du2 * ia[2], du1 * ia[1] + du2 * ia[3]
            D, E = dv1 * ia[0] + dv2 * ia[2], dv1 * ia[1] + dv2 * ia[3]
            Cc = au - A * (ax - bx0) - B_ * (ay - by0); F = av - D * (ax - bx0) - E * (ay - by0)
            patch = tex.transform((bx1 - bx0, by1 - by0), Image.AFFINE, (A, B_, Cc, D, E, F), resample=Image.BILINEAR)
            if C and C[a][3] < 255:
                al = patch.getchannel('A').point(lambda q, k=C[a][3] / 255: q * k); patch.putalpha(al)
            mask = Image.new('L', patch.size, 0)
            ImageDraw.Draw(mask).polygon([(ax - bx0, ay - by0), (bx - bx0, by - by0), (cx - bx0, cy - by0)], fill=255)
            clip = Image.new('RGBA', patch.size, (0, 0, 0, 0)); clip.paste(patch, (0, 0), mask)
            canvas.alpha_composite(clip, (bx0, by0))
    return canvas, (x0, y1, cw / PPU, ch / PPU), z_


def layers(env, root_pid, tree, origin, piece):
    """Collect sprite layers and Spine prefab meshes under a prefab root."""
    out = []
    gos = subtree(tree, root_pid)
    for o in env.objects:
        tn = o.type.name
        if tn not in ('SpriteRenderer', 'MeshRenderer'): continue
        r = o.read()
        tp = gos.get(r.m_GameObject.path_id)
        pth = keep(tree, tp, r)
        if pth is None: continue
        base = dict(piece=piece, path=pth, layer=r.m_SortingLayer, order=r.m_SortingOrder, color=(1, 1, 1, 1),
                    flipx=False, flipy=False, rot=0.0, sx=1, sy=1)
        if tn == 'MeshRenderer':
            res = mesh_layer(env, tree, tp, r, origin)
            if res is None: continue
            im, bx, z_ = res
            out.append(dict(base, sprite='mesh', im=im, z=z_, fixed=bx)); continue
        sp = rd(env, r.m_Sprite) if r.m_Sprite and r.m_Sprite.path_id else None
        if sp is None: continue
        im = None
        for _ in range(6):
            try: im = sp.image.convert('RGBA'); break
            except FileNotFoundError as e:
                if not cab_dep(env, e): break
            except Exception: break
        if im is None or im.width < 2: continue
        x, y, z_, sx, sy, rot = tree.world(tp, origin)
        col = r.m_Color
        try: pivot = (sp.m_Pivot.x, sp.m_Pivot.y)
        except Exception: pivot = (0.5, 0.5)
        out.append(dict(base, sprite=sp.m_Name, im=im, x=x, y=y, z=z_, sx=sx, sy=sy, rot=rot,
                        flipx=bool(r.m_FlipX), flipy=bool(r.m_FlipY), color=(col.r, col.g, col.b, col.a),
                        ppu=sp.m_PixelsToUnits, pivot=pivot))
    return out


def prefab_root(env, name):
    for k, obj in env.container.items():
        if k.lower().endswith('/' + name.lower() + '.prefab'):
            go = obj.read(); return go.m_Component[0].component.path_id if hasattr(go.m_Component[0], 'component') else go.m_Component[0].path_id
    return None


def slots(env, tree, under):
    """name -> world (x, y) for transforms named *Slot."""
    res = {}
    for pid in tree.T:
        n = tree.name(pid)
        if n.endswith('Slot') and under in tree.path(pid):
            x, y, *_ = tree.world(pid); res[n[:-4]] = (x, y)
    return res


def main():
    os.makedirs(os.path.join(OUT, 'pieces'), exist_ok=True)
    main_env = load('defaultpackage_assets_scenes_main.bundle')
    mt = Tree(main_env)
    world_slots = slots(main_env, mt, 'HomeRoot')
    print('scene slots:', world_slots)

    # theme first, then furniture; inside-house slots come from the House prefab
    THEME = ['Background', 'Ground', 'HouseOutside', 'House']
    FURN = {'Airship': 'airship', 'Cart': 'cart', 'FruitTree': 'fruittree', 'StatueOfGod': 'statueofgod',
            'GachaChest': 'gachachest', 'VendingMachine': 'vendingmachine', 'PostBox': 'postbox',
            'AstrologicalDestiny': 'astrologicaldestiny', 'Bed': 'bed', 'Desk': 'desk', 'Danlu': 'danlu',
            'DiningTable': 'diningtable', 'StorageBox': 'storagebox'}
    all_layers, placed = [], {}
    inner_slots = {}
    for th in THEME:
        env = load(f'defaultpackage_assets_prefabs_home_dynamic_theme_{th.lower()}.bundle')
        tr = Tree(env)
        pname = th + SKIN + ('Night' if NIGHT and th == 'Background' else '')
        root = prefab_root(env, pname)
        if root is None: print('no prefab', pname); continue
        L = layers(env, root, tr, world_slots.get(th, (0, 0)), th)
        all_layers += L; placed[th] = world_slots.get(th, (0, 0))
        s = slots(env, tr, th + SKIN)
        inner_slots.update(s)
        print(th, len(L), 'layers; slots', s)
    for fn, b in FURN.items():
        env = load(f'defaultpackage_assets_prefabs_home_dynamic_furniture_{b}.bundle')
        tr = Tree(env)
        names = [k.split('/')[-1][:-7] for k in env.container if k.endswith('.prefab')]
        want = next((n for n in names if n.lower() == (fn + SKIN).lower()), None) \
            or next((n for n in names if n.lower() == fn.lower()), None) or (names and sorted(names, key=len)[0])
        pos = world_slots.get(fn) or inner_slots.get(fn)
        if pos is None: print('no slot for', fn, '- skipped'); continue
        root = prefab_root(env, want)
        L = layers(env, root, tr, pos, fn)
        all_layers += L; placed[fn] = pos
        print(fn, want, pos, len(L), 'layers')

    # composite: Unity draws by sorting layer, order, then far-to-near (z larger = further)
    def box(l):
        if 'fixed' in l: return l['fixed']
        w, h = l['im'].width / l['ppu'] * abs(l['sx']), l['im'].height / l['ppu'] * abs(l['sy'])
        x0 = l['x'] - l['pivot'][0] * w; y1 = l['y'] + (1 - l['pivot'][1]) * h
        return x0, y1, w, h
    bxs = [box(l) for l in all_layers]
    nb = [b for b, l in zip(bxs, all_layers) if 'Back_Bg' not in l['path']]
    minx = min(b[0] for b in nb); maxx = max(b[0] + b[2] for b in nb)
    maxy = max(b[1] for b in nb); miny = min(b[1] - b[3] for b in nb)
    W, H = int((maxx - minx) * PPU) + 2, int((maxy - miny) * PPU) + 2
    print('panorama', W, 'x', H, 'px; world', round(minx, 2), round(maxx, 2), round(miny, 2), round(maxy, 2))
    pano = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    order = sorted(range(len(all_layers)), key=lambda i: (all_layers[i]['layer'], all_layers[i]['order'], -all_layers[i]['z']))
    rows = []
    for i in order:
        l, (x0, y1, w, h) = all_layers[i], bxs[i]
        im = l['im']
        if l['flipx'] ^ (l['sx'] < 0): im = im.transpose(Image.FLIP_LEFT_RIGHT)
        if l['flipy'] ^ (l['sy'] < 0): im = im.transpose(Image.FLIP_TOP_BOTTOM)
        tw, th_ = max(1, round(w * PPU)), max(1, round(h * PPU))
        if 'fixed' not in l and (tw, th_) != im.size: im = im.resize((tw, th_), Image.LANCZOS)
        c = l['color']
        if NIGHT and l['piece'] != 'Background': c = (c[0] * .52, c[1] * .58, c[2] * .82, c[3])
        if c != (1, 1, 1, 1):
            r_, g_, b_, a_ = im.split()
            r_ = r_.point(lambda v: v * c[0]); g_ = g_.point(lambda v: v * c[1]); b_ = b_.point(lambda v: v * c[2])
            a_ = a_.point(lambda v: v * c[3]); im = Image.merge('RGBA', (r_, g_, b_, a_))
        px, py = round((x0 - minx) * PPU), round((maxy - y1) * PPU)
        if abs(l['rot']) > 0.5:
            cx, cy = px + tw / 2, py + th_ / 2
            im = im.rotate(l['rot'], expand=True, resample=Image.BICUBIC)
            px, py = round(cx - im.width / 2), round(cy - im.height / 2)
        l['placed'] = (im, px, py)
        if BARE:
            if l['piece'] in THEME or l['path'].endswith('/Trunk'):
                sx0, sy0 = max(0, -px), max(0, -py)
                if im.width > sx0 and im.height > sy0: pano.alpha_composite(im, (px + sx0, py + sy0), (sx0, sy0))
            continue
        layer = Image.new('RGBA', pano.size, (0, 0, 0, 0)); layer.paste(im, (px, py))
        pano = Image.alpha_composite(pano, layer)
        rows.append([l['piece'], l['path'], l['sprite'], l['layer'], l['order'], round(l['z'], 3), px, py, im.width, im.height])
    if BARE:
        pano.save(os.path.join(OUT, 'panorama' + ('_night' if NIGHT else '') + '_bare.png'))
        if not NIGHT:
            boxes = {}
            for name, test in {'Owl': lambda l: l['path'].endswith('/home_mail'), 'CartFull': lambda l: l['piece'] == 'Cart'}.items():
                got = [all_layers[i]['placed'] for i in order if test(all_layers[i])]
                bx = [min(g[1] for g in got), min(g[2] for g in got), max(g[1] + g[0].width for g in got), max(g[2] + g[0].height for g in got)]
                im = Image.new('RGBA', (bx[2] - bx[0], bx[3] - bx[1]), (0, 0, 0, 0))
                for g in got: im.alpha_composite(g[0], (g[1] - bx[0], g[2] - bx[1]))
                im.save(os.path.join(OUT, 'pieces', name + '.png')); boxes[name] = bx
            json.dump(boxes, open(os.path.join(OUT, 'extra_boxes.json'), 'w'))
        print('wrote bare scene'); return
    pano.save(os.path.join(OUT, 'panorama' + (SKIN and '_' + SKIN) + ('_night' if NIGHT else '') + ('_heap' + HEAP if HEAP else '') + '.png'))
    with open(os.path.join(OUT, 'layers' + ('_night' if NIGHT else '') + ('_heap' + HEAP if HEAP else '') + '.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['piece', 'path', 'sprite', 'sort_layer', 'order', 'z', 'px', 'py', 'w', 'h']); w.writerows(rows)

    # per-piece crops and a layout with pixel boxes (for hotspots)
    layout = {'ppu': PPU, 'size': [W, H], 'pieces': {}}
    for p in placed:
        idx = [i for i, l in enumerate(all_layers) if l['piece'] == p]
        if not idx: continue
        x0 = min(bxs[i][0] for i in idx); x1 = max(bxs[i][0] + bxs[i][2] for i in idx)
        y1 = max(bxs[i][1] for i in idx); y0 = min(bxs[i][1] - bxs[i][3] for i in idx)
        bb = [round((x0 - minx) * PPU), round((maxy - y1) * PPU), round((x1 - minx) * PPU), round((maxy - y0) * PPU)]
        layout['pieces'][p] = {'slot': placed[p], 'box': bb, 'layers': len(idx)}
        if p not in THEME:
            piece = Image.new('RGBA', (bb[2] - bb[0], bb[3] - bb[1]), (0, 0, 0, 0))
            for i in order:                                     # this piece's own layers only, so hover can outline it
                if all_layers[i]['piece'] != p: continue
                im, px, py = all_layers[i]['placed']
                layer = Image.new('RGBA', piece.size, (0, 0, 0, 0)); layer.paste(im, (px - bb[0], py - bb[1]))
                piece = Image.alpha_composite(piece, layer)
            if not NIGHT and not HEAP: piece.save(os.path.join(OUT, 'pieces', p + '.png'))
    old = os.path.join(OUT, 'layout.json')
    if os.path.exists(old): layout = {**json.load(open(old)), **layout}
    if not NIGHT and not HEAP: json.dump(layout, open(os.path.join(OUT, 'layout.json'), 'w'), indent=1)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
