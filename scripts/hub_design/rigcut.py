"""What a page needs to draw you live: you.js (which outfit), dress.js (pieces into one figure), rig.js (moving it). Pieces are files in sprites/live, loaded when worn.
On the canvas, where a board may not load files, the example outfits are put inside the board."""
import base64, json, os
import core, newstart
HERE = os.path.dirname(os.path.abspath(__file__))
txt = lambda f: open(os.path.join(HERE, f), encoding='utf-8').read()

def live(bed=False, arms=False):
    st = newstart.YOU if core.MODE.get('site') else json.loads(txt('you_start.json')); R = json.loads(txt('rig.json')); C = json.loads(txt('sprites/live/m/core.json')); need = []
    if core.MODE.get('canvas'):
        for o in st:
            g = o['g']; need += [g + '/core', g + '/map_01', *[g + '/' + k for k in o['k']], *(['wing/' + o['w']] if o['w'] else []), *([f'{g}/{k}' for k in C['bed']] if bed and g == 'm' else [f'f/body_0_F_010', 'f/headOrnament_2_G_006'] if bed else [])]
    pack = '{' + ','.join(f'"{n}":' + txt(f'sprites/live/{n}.json') for n in dict.fromkeys(need)) + '}'
    J = dict(back=R['back'], bare=R['bare'], d={k: a['d'] for k, a in C['a'].items()}, wp=R['wp'] if arms else {})
    wp = "'data:image/webp;base64," + base64.b64encode(open(os.path.join(HERE, 'sprites', 'rg_wp.webp'), 'rb').read()).decode() + "'" if arms else "''"
    return f"const YOUSTART = {json.dumps(st)};\nconst LIVEAT = '{'live/' if core.MODE.get('site') else '../../sprites/live/'}', LIVEPACK = {pack};\nconst RIG = {json.dumps(J, separators=(',', ':'))};\nconst ARMPIC = {wp};\n{txt('you.js')}\n{txt('dress.js')}\n{txt('rig.js')}\n"
