"""Save every painted piece of the home's land (grass, banks, bushes, rocks, fences, trees) as its own image in land/. Reads the unpacked game files only."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import extract_home_scene as e
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'land')
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for th in ('Background', 'Ground'):
        env = e.load(f'defaultpackage_assets_prefabs_home_dynamic_theme_{th.lower()}.bundle'); tr = e.Tree(env)
        for l in e.layers(env, e.prefab_root(env, th), tr, (0, 0), th):
            f = os.path.join(OUT, l['sprite'] + '.png')
            if l['sprite'] != 'mesh' and not os.path.exists(f): l['im'].save(f)
