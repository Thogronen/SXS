r"""Write data\ui_colors.json: combat-rating (Rcmd Power) colours and world-map / minimap colours, read from the game's asset bundles.
Usage (from the project root): python scripts\extract_ui_colors.py   (run scripts\extract_terrain.py first for the terrain palette)
Sources (YooAsset DefaultPackage in apk_pull\split_UnityDataAssetPack.apk, bundle names from the manifest, shared bundles via work\cab_index.json):
- Assets/ScriptableConfig/Modules/CombatRating/CombatRatingConfig.asset (MonoBehaviour without type tree, parsed by hand:
  mTypeToThemes = int count + (enum, int) pairs; mColorTemplates = count + {Memo string, count + (int level, RGBA floats)}).
- UIColorByLevel components (field mCombatRateColorType = first int of the body) in the prefab bundles named below.
- Minimap: ground_type_mask tile, minimap camera background, FogMap material in the main-land panel. Read-only."""
import os, re, json, struct, zipfile, collections, UnityPy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APK = os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk')
MAN = os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes')
bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(
    rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(MAN, 'rb').read())}
CAB = json.load(open(os.path.join(ROOT, 'work', 'cab_index.json')))
z = zipfile.ZipFile(APK)
load_hash = lambda h: UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{h}.bundle'))
load_bn = lambda bn: load_hash(bundles[bn])
def raw(o): o.reset(); return o.reader.read_bytes(o.byte_size)
def body(b): n = struct.unpack_from('<i', b, 28)[0]; return b[(32 + n + 3) // 4 * 4:]
def mbname(b): n = struct.unpack_from('<i', b, 28)[0]; return b[32:32 + n].decode()
def hexc(r, g, b, a=1.0):
    s = '#%02x%02x%02x' % tuple(round(max(0, min(1, v)) * 255) for v in (r, g, b))
    return s if a > 0.999 else s + '%02x' % round(a * 255)

ENUM = ['StageDemonBattlefield', 'Map', 'MiniMap', 'BattleStele', 'HyperLink', 'TaskWindow', 'LegionFight', 'NpcAdventure']  # CombatRateingColorType
out = collections.OrderedDict()

# 1. CombatRatingConfig
env = load_bn('defaultpackage_assets_scriptableconfig_modules_combatrating.bundle')
mb = next(o for o in env.objects if o.type.name == 'MonoBehaviour')
b = body(raw(mb)); i = 0
def I():
    global i; v = struct.unpack_from('<i', b, i)[0]; i += 4; return v
def S():
    global i; n = I(); s = b[i:i + n].decode(); i += n; i = (i + 3) // 4 * 4; return s
type_to_theme = {}
for _ in range(I()):
    k = I(); type_to_theme[ENUM[k]] = I()
themes = []
for _ in range(I()):
    memo = S(); cols = {}
    for _ in range(I()):
        lv = I(); rgba = struct.unpack_from('<4f', b, i); i += 16
        cols[str(lv)] = hexc(*rgba)
    themes.append(dict(memo=memo, level_colors=cols))
assert i == len(b), 'CombatRatingConfig not fully parsed'
out['combat_rating'] = dict(
    source='Assets/ScriptableConfig/Modules/CombatRating/CombatRatingConfig.asset (CombatRatingConfig.cs: mTypeToThemes, mColorTemplates)',
    status='table-verified (read from the asset)',
    level_rule='Formula.GetCombatRatingLevel(rating, region.CombatRatingLevelValues) (src_Console/Common/FormulaHandler.cs:1354): '
               'level = count - (number of thresholds the player rating reaches). With 4 thresholds: 0 = rating >= all (easy, grey), '
               '4 = below the first (hardest, red). Thresholds are TbMapRegionInfo CombatRatingLevelValues per region. '
               'Level -1 is used by TaskListRecommendCombatRatingItem when the region rank suppresses you (CalcRankSuppression > 0).',
    color_format='#rrggbb or #rrggbbaa (aa = alpha when not opaque)',
    type_to_theme_index=type_to_theme,
    themes={t['memo']: t['level_colors'] for t in themes},
    theme_by_type={k: themes[v]['memo'] for k, v in type_to_theme.items()})

# 2. which UI uses which theme (UIColorByLevel.mCombatRateColorType in prefabs)
uses = []
for bn, what in [('defaultpackage_assets_prefabs_map_common_privateregion.bundle', 'world-map region label (MapRegionExtendUI, holds MapRegionStrengthDisplayUI)'),
                 ('defaultpackage_assets_prefabs_ui_map_minimap.bundle', 'minimap region description item (MiniMapMainRegionDescItem/BranchRegionDescItem)'),
                 ('defaultpackage_assets_prefabs_ui_iceandfireroad.bundle', 'map-group road progress entry (MapGroupRoadProgressEntryItem)'),
                 ('defaultpackage_assets_prefabs_ui_task.bundle', 'task list recommended combat rating (TaskListRecommendCombatRatingItem)')]:
    env = load_bn(bn); objs = {o.path_id: o for o in env.objects}
    scripts = {o.path_id: o.read().m_ClassName for o in env.objects if o.type.name == 'MonoScript'}
    found = collections.Counter()
    for o in env.objects:
        if o.type.name != 'MonoBehaviour': continue
        rb = raw(o); fid, pid = struct.unpack_from('<iq', rb, 16)
        if fid == 0 and scripts.get(pid) == 'UIColorByLevel':
            go = objs[struct.unpack_from('<iq', rb, 0)[1]].read().m_Name
            found[(go, ENUM[struct.unpack_from('<i', body(rb), 0)[0]])] += 1
    for (go, t), n in found.items():
        uses.append(dict(ui=what, gameobject=go, count=n, color_type=t, theme=themes[type_to_theme[t]]['memo'], bundle=bn))
out['combat_rating']['ui_usage'] = uses
out['combat_rating']['rcmd_power_on_map'] = ('World-map region labels use theme "Map" (semi-transparent fills, alpha 0x96); the minimap region list uses "MiniMap"; '
                                            'RecommendCombatPower text elsewhere passes its own type (StageDemonBattlefield, LegionFight, NpcAdventure). '
                                            'For a planner, "Normal"/"StageDemonBattlefield" give opaque text colours.')

# 3. minimap / world-map region state colours
mask_env = load_hash(CAB['CAB-cc59160494988bf448b2d6d2980dbc0a'])
mask = next(o for o in mask_env.objects if o.type.name == 'MonoBehaviour'); mb_ = raw(mask)
mask_col = hexc(*struct.unpack_from('<4f', body(mb_), 12))
mm = load_bn('defaultpackage_assets_prefabs_map_map_12_minimap.bundle')
cam = next(o for o in mm.objects if o.type.name == 'Camera').read_typetree()['m_BackGroundColor']
ml = load_bn('defaultpackage_assets_prefabs_ui_mainlandpanel.bundle')
fogmat = next(o for o in ml.objects if o.type.name == 'Material' and o.read().m_Name == 'FogMap').read_typetree()
fogcols = {k: hexc(v['r'], v['g'], v['b'], v['a']) for k, v in fogmat['m_SavedProperties']['m_Colors'] if k in ('_Color', '_MainColor', '_lineColor')}
out['map_regions'] = dict(
    explored_region_ground=dict(value='per-cell terrain tile colours, see terrain_palette', status='table-verified (minimap Tilemap colours)'),
    unexplored_region_mask=dict(value=mask_col, source=f'Assets/Image/MapWorld/MiniMap_Special/ground_type_mask.asset ({mbname(mb_)}), drawn by MiniMapMaskManager on GroundMaskTilemap with material Assets/Materials/Minimap/MinimapMask.mat',
                                status='colour table-verified; how it renders (opaque cover vs. stencil that hides the region tiles) not verified. '
                                       'MiniMapPrivateRegionMaskManager.UnlockRegion moves a locked region tilemap to z=-1 and an active (cleared) one to z=0.'),
    minimap_camera_background=dict(value=hexc(cam['r'], cam['g'], cam['b'], cam['a']), source='MiniMap_12.prefab Camera m_BackGroundColor (alpha 0: transparent, so the UI behind shows)', status='table-verified'),
    world_select_fog=dict(value=fogcols, source='Assets/Prefabs/UI/MainlandPanel (FogMap material, Image tint #ffffff); the fog is a cloud texture with a RenderTexture mask (_MaskTex), not a flat colour',
                          status='table-verified values; this is the island-select world map, not the per-region map'),
    region_strength=dict(value='CombatRatingConfig theme "Map" (world labels) / "MiniMap" (minimap list), by combat-rating level', status='table-verified'),
    cleared_vs_uncleared='No separate flat colour found for cleared vs. uncleared regions: uncleared private regions are masked (unexplored_region_mask) and '
                         'cleared ones show the terrain tiles; on the 3D world map locked regions dissolve in (PartitionRegionTilemapDissolver, MapRegionDissolveHandler). Unverified beyond the code reading.')

# 4. terrain palette from extract_terrain output
ti = os.path.join(ROOT, 'data', 'entities', 'terrain', 'terrain_index.json')
if os.path.exists(ti):
    pal = {}
    for mid, info in json.load(open(ti, encoding='utf-8')).items():
        pal[mid] = {v['kind']: dict(color=v['color'], walk=v['walk'], tile=v['tile']) for v in info['minimap_legend'].values()}
    out['terrain_palette'] = dict(source='minimap Tile assets Assets/Image/MapWorld/MiniMapTile/ground_type_<map>_<kind>.asset, colour as drawn (Tilemap m_TileColorArray)',
                                  status='table-verified', walk_meaning='wall = block tile (GroundType Hill/Tree/Wall/Block), floor = none tile (GroundType None), water = water/shallow/deepwater, clear = hyaline (HyalineBlock, invisible wall)',
                                  maps=pal)
json.dump(out, open(os.path.join(ROOT, 'data', 'ui_colors.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out['combat_rating']['themes'], indent=0)); print(uses); print(out['map_regions']['unexplored_region_mask']['value'], out['map_regions']['minimap_camera_background']['value'], fogcols)
