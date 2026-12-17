r"""Export world-map terrain (wall / floor / water per cell) from the minimap Tilemaps, on the unlock-grid cell coordinates.
Usage (from the project root): python scripts\extract_terrain.py [map ids...]   (default: 10 11 12 13 14 16 17 19 21 23)
Source: Assets/Prefabs/Map/Map_<id>/MiniMap/MiniMap_<id>.prefab (YooAsset DefaultPackage). It holds one Tilemap per region,
named RegionGround_<region>. Each tile has a Tile asset (MonoBehaviour named ground_type_<map>_<kind>[_<biome>], e.g.
ground_type_12_block = wall, ground_type_12_none = floor, ground_type_default_shallow = water) and a colour (the colour the
minimap draws). Tiles are scaled by a per-tile matrix (1x1 to 3x3 cells), anchored at the cell centre.
Alignment: tile cell + (dx, dy) = unlock-grid cell (work\cfg\unlock\<map>.g.bin). The shift is found by maximising region
agreement; the script prints the agreement (should be ~100%).
Ground truth: work\cfg\lite\<map>.g.bin (MapRootEntityLite, the grid MapRootEntityLiteInfoPackParser.GetMapGridGroundType reads):
PosDataArray[y][x] = [area, GroundType], same x/y as the unlock grid (checked: ~99.9% agreement with the minimap tiles).
GroundType enum (decompiled src_Console/Common/GroundType.cs): 0 None, 1 Wall, 2 Block, 3 Water, 4 Tree, 5 Hill, 6 Shallow, 7 Around, 8 HyalineBlock.
Player character 3001/3002 GridMoverComponent WalkableGroundTypeKey 3 -> TbEntityGridMoverInfo 3 = None, Shallow
(server override key 1 = Around).
Writes data\entities\terrain\<map>.png (1 px per cell, minimap tile colour, transparent = no tile; image row 0 = highest y = H-1,
so north is up), <map>.json (ground rows, minimap rows, legends) and terrain_index.json.
Read-only on game files. Needs work\cab_index.json (scripts\yoo_cab_index.py) to resolve Tile assets in shared bundles."""
import sys, os, re, json, zipfile, struct, collections, msgpack, UnityPy
GT = ['None', 'Wall', 'Block', 'Water', 'Tree', 'Hill', 'Shallow', 'Around', 'HyalineBlock']
GT_CHAR = {'None': '.', 'Wall': 'W', 'Block': '#', 'Water': '~', 'Tree': 'T', 'Hill': '^', 'Shallow': ',', 'Around': 'a', 'HyalineBlock': 'h'}
PLAYER_WALKABLE = ['None', 'Shallow']

def lite(mid):
    b = open(os.path.join(ROOT, 'work', 'cfg', 'lite', f'{mid}.g.bin'), 'rb').read()
    u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(b[1:])
    hdr = [u.unpack() for _ in range(4)]   # MapClassId, CharacterClassId, MemberClassId, MapGroundSize; then a Vector3 in a non-standard encoding
    W, H = hdr[3]
    a16 = lambda n: (b'\xdc' + struct.pack('>H', n)) if n >= 16 else bytes([0x90 | n])
    i = b.find(a16(H) + a16(W), 5)
    u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(b[i:])
    return hdr, u.unpack()
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APK = os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk')
BASE = os.path.join(ROOT, 'apk_pull', 'base.apk')
MAN = os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes')
OUT = os.path.join(ROOT, 'data', 'entities', 'terrain')
maps = [a for a in sys.argv[1:]] or ['10', '11', '12', '13', '14', '16', '17', '19', '21', '23']

bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(
    rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(MAN, 'rb').read())}
CAB = json.load(open(os.path.join(ROOT, 'work', 'cab_index.json')))
zips = [zipfile.ZipFile(APK), zipfile.ZipFile(BASE)]
def load_hash(h):
    p = f'assets/yoo/DefaultPackage/{h}.bundle'
    for z in zips:
        if p in z.namelist(): return UnityPy.load(z.read(p))
    raise KeyError(p)

def mb_name(o):
    """Name of a MonoBehaviour without a type tree: PPtr GameObject, bool+align, PPtr Script, string m_Name."""
    o.reset(); b = o.reader.read_bytes(o.byte_size)
    n = struct.unpack_from('<i', b, 28)[0]
    return b[32:32 + n].decode('utf-8', 'replace')

env_cache, name_cache = {}, {}
def tile_name(sf, ptr):
    key = (ptr['m_FileID'], ptr['m_PathID'])
    if ptr['m_FileID'] == 0:
        cab = None
    else:
        cab = os.path.basename(sf.externals[ptr['m_FileID'] - 1].path)
    k2 = (cab, ptr['m_PathID'])
    if k2 in name_cache: return name_cache[k2]
    if cab is None:
        name = mb_name(sf.objects[ptr['m_PathID']])
    else:
        if cab not in env_cache: env_cache[cab] = load_hash(CAB[cab])
        o = next((x for x in env_cache[cab].objects if x.path_id == ptr['m_PathID']), None)
        name = mb_name(o) if o else '?'
    name_cache[k2] = name
    return name

def kind_of(name):
    m = re.match(r'ground_type_[^_]+_(.*)$', name)
    k = m.group(1) if m else name
    base = k.split('_')[0]
    walk = {'block': 'wall', 'none': 'floor', 'water': 'water', 'shallow': 'water', 'deepwater': 'water', 'hyaline': 'clear'}.get(base, 'other')
    return k, walk

os.makedirs(OUT, exist_ok=True)
index = {}
for mid in maps:
    asset = f'Assets/Prefabs/Map/Map_{mid}/MiniMap/MiniMap_{mid}.prefab'
    bn = 'defaultpackage_' + os.path.dirname(asset).lower().replace('/', '_') + '.bundle'
    if bn not in bundles: print(mid, 'no minimap bundle'); continue
    env = load_hash(bundles[bn])
    objs = {o.path_id: o for o in env.objects}
    tiles = {}      # tile-space cell -> (region, legend key)
    legend = {}     # (tile name, colour hex) -> info
    extra = collections.Counter()
    for o in env.objects:
        if o.type.name != 'Tilemap': continue
        t = o.read_typetree()
        name = objs[t['m_GameObject']['m_PathID']].read().m_Name
        m = re.match(r'RegionGround_(\d+)$', name)
        if not m:
            extra[name] += len(t['m_Tiles']); continue
        reg = int(m.group(1))
        for pos, td in t['m_Tiles']:
            mx = t['m_TileMatrixArray'][td['m_TileMatrixIndex']]['m_Data']
            c = t['m_TileColorArray'][td['m_TileColorIndex']]['m_Data']
            hexc = '#%02x%02x%02x' % tuple(round(c[k] * 255) for k in 'rgb')
            tn = tile_name(o.assets_file, t['m_TileAssetArray'][td['m_TileIndex']]['m_Data'])
            key = (tn, hexc)
            if key not in legend:
                k, walk = kind_of(tn)
                legend[key] = dict(tile=tn, kind=k, walk=walk, color=hexc)
            sx, sy, ox, oy = mx['e00'], mx['e11'], mx['e03'], mx['e13']
            cx, cy = pos['x'] + 0.5 + ox, pos['y'] + 0.5 + oy
            for i in range(round(sx)):
                for j in range(round(sy)):
                    tiles[(int(round(cx - sx / 2 + i)), int(round(cy - sy / 2 + j)))] = (reg, key)
    # region grid
    f = os.path.join(ROOT, 'work', 'cfg', 'unlock', f'{mid}.g.bin')
    u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f, 'rb').read()); d = next(u)[1]
    cm = {}
    for reg, (inner, border) in d.items():
        for x, y in border: cm.setdefault((x, y), int(reg))
    for reg, (inner, border) in d.items():
        for x, y in inner: cm[(x, y)] = int(reg)
    # shift: candidates from per-region min corners, then local search
    by_reg = collections.defaultdict(list)
    for (x, y), (r, _) in tiles.items(): by_reg[r].append((x, y))
    cells_by_reg = collections.defaultdict(list)
    for p, r in cm.items(): cells_by_reg[r].append(p)
    cand = collections.Counter()
    for r, pts in by_reg.items():
        if r in cells_by_reg:
            cand[(min(p[0] for p in cells_by_reg[r]) - min(p[0] for p in pts), min(p[1] for p in cells_by_reg[r]) - min(p[1] for p in pts))] += 1
    cx0, cy0 = cand.most_common(1)[0][0]
    best = None
    for dx in range(cx0 - 8, cx0 + 9):
        for dy in range(cy0 - 8, cy0 + 9):
            ok = sum(1 for (x, y), (r, _) in tiles.items() if cm.get((x + dx, y + dy)) == r)
            if not best or ok > best[0]: best = (ok, dx, dy)
    ok, dx, dy = best
    grid = {(x + dx, y + dy): v for (x, y), v in tiles.items()}
    hdr, pos = lite(mid)
    W, H = hdr[3]
    assert len(pos) == H and len(pos[0]) == W
    keys = sorted(legend, key=lambda k: (legend[k]['walk'], k))
    chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    code = {k: chars[n] for n, k in enumerate(keys)}
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = im.load()
    ground_rows, tile_rows = [], []
    gcnt, agree = collections.Counter(), collections.Counter()
    for yy in range(H - 1, -1, -1):
        gr, tr = [], []
        for xx in range(W):
            g = GT[pos[yy][xx][1]]
            gr.append(GT_CHAR[g]); gcnt[g] += 1
            v = grid.get((xx, yy))
            if v:
                k = v[1]; tr.append(code[k])
                h = legend[k]['color']; px[xx, H - 1 - yy] = (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255)
                agree[(g in PLAYER_WALKABLE) == (legend[k]['walk'] == 'floor' or legend[k]['kind'].startswith('shallow'))] += 1
            else:
                tr.append(' ' if (xx, yy) not in cm else '?')
        ground_rows.append(''.join(gr)); tile_rows.append(''.join(tr))
    im.save(os.path.join(OUT, f'{mid}.png'))
    region_cells_no_tile = sum(1 for p in cm if p not in grid)
    info = dict(map=int(mid), width=W, height=H,
                coords='rows[i][j] is cell x=j, y=H-1-i in unlock-grid coordinates (work/cfg/unlock/<map>.g.bin cells and map_instances pos use the same x,y). PNG pixel (j,i) is the same cell.',
                ground_source=f'work/cfg/lite/{mid}.g.bin (MapRootEntityLite PosDataArray GroundType)',
                ground_legend={GT_CHAR[g]: g for g in GT}, player_walkable=PLAYER_WALKABLE, player_walkable_server_override=['Around'],
                ground_counts=dict(gcnt), ground_rows=ground_rows,
                minimap_source=asset, minimap_tile_to_unlock_shift=[dx, dy], minimap_region_agreement=round(ok / len(tiles), 4),
                minimap_vs_ground_walkable_agreement=round(agree[True] / max(1, sum(agree.values())), 4),
                region_cells=len(cm), region_cells_without_minimap_tile=region_cells_no_tile,
                minimap_legend={code[k]: legend[k] for k in keys},
                minimap_note="minimap_rows: legend char = tile drawn by the game minimap (colour in minimap_legend); '?' = region cell with no tile, ' ' = outside every region.",
                minimap_rows=tile_rows, other_tilemaps=dict(extra))
    json.dump(info, open(os.path.join(OUT, f'{mid}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    index[mid] = {k: v for k, v in info.items() if not k.endswith('_rows')}
    print(f"map {mid}: {W}x{H}, minimap shift ({dx},{dy}) region agreement {ok / len(tiles):.2%}, walkable agreement {info['minimap_vs_ground_walkable_agreement']:.2%}, "
          f"ground {dict(gcnt)}")
json.dump(index, open(os.path.join(OUT, 'terrain_index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
