"""The Relic gacha on a phone (30 Dec): the website page's machine, pools, odds and timings (gacha.py, gacha.js), laid out upright.
Practice draws only. The pictures come from gacha_site\\gacha and are turned into sprites\\ga_*.webp, because the canvas takes no avif."""
import json, os
from PIL import Image
import gacha, p_one as ONE, p_phonehome as H

HERE = os.path.dirname(os.path.abspath(__file__)); F1, F2 = "'M PLUS Rounded 1c'", "'Asap Condensed'"
CSS = open(os.path.join(HERE, 'gacha_phone.css'), encoding='utf-8').read().replace('F1', F1).replace('F2', F2)
MARK = """<canvas id="scene" aria-label="The capsule machine"></canvas>
<div class="gtp gof"><button id="where" aria-label="Pick an island"></button><span></span><button id="inside"></button></div><div id="sets" class="gof"></div>
<div id="left"><div id="els"></div><div id="cards"></div></div>
<div id="go"><button class="gb s1" data-n="1"></button><button class="gb" data-n="10"></button><button class="gb" data-n="100"></button><button class="gb cl" id="close" hidden>Back</button></div>
<div id="pick" hidden><button id="pickx" aria-label="Close"></button><section><h2>Island</h2><div id="isl"></div></section></div>
<div id="panel" hidden><section role="dialog" aria-labelledby="ph"><header><h2 id="ph"></h2><button id="shut" aria-label="Close">×</button></header><div class="in"><div id="odds"></div><div id="rows"></div><p>Practice draws. Shards go straight into stars. Your own badges and relics stay as they are.</p><button id="again">Start over</button></div></section></div>"""
KEEP = {}


def pictures():
    if not KEEP:
        for f in sorted(os.listdir(gacha.ART)):
            if not f.endswith('.avif'): continue
            if f == 'rstar.avif': KEEP['rstar'] = 'q_rstar.webp'; continue      # already a sprite of its own
            src, o = os.path.join(gacha.ART, f), os.path.join(ONE.SPRITES, 'ga_' + f[:-5] + '.webp')
            if not os.path.exists(o) or os.path.getmtime(o) < os.path.getmtime(src): Image.open(src).save(o, quality=84, method=5)
            KEEP[f[:-5]] = 'ga_' + f[:-5] + '.webp'
    return {k: ONE.url(v) for k, v in KEEP.items()}


def board(th=''):
    art = pictures(); rig = open(os.path.join(gacha.ART, 'rig.json'), encoding='utf-8').read()
    js = gacha.script(gacha.facts()[0], 'n => ART[n]', 'RIGJ', 'true')
    logic = f"""{H.FACEJS}const ART = {json.dumps(art, separators=(',', ':'))}, RIGJ = {rig};
const MARK = {json.dumps(MARK, ensure_ascii=False)};
class Component extends DCLogic {{
  renderVals() {{ return {{ root: e => {{ if (e && e !== this.el) {{ this.el = e; e.innerHTML = MARK; start(); }} }} }}; }}
}}
function start() {{
{js}
}}"""
    css = CSS.replace('@STONE', art['stone']).replace('@PIECE', art['piece']).replace('@RSTAR', art['rstar'])
    return f'<style>{css}{H.shell_css(th)}</style><div class="R {th} fh gph{" n" if th else ""}"><div class="gin" ref="{{{{root}}}}"></div>{H.rest("", "Gacha_Phone", th)}</div><!--SCRIPT-->' + logic


BOARDS = [(f'Gacha_Phone_{s}.dc.html', f'Relic gacha · phone · {n}', (lambda th=th: board(th)), 390, 844) for th, s, n in (('', 'L', 'day'), ('dk', 'D', 'night'))]
