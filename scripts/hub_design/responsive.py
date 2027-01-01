"""One page for every screen (user, 31 Dec): a screen's phone board and computer board, joined for the website.
The data, the script and what you ticked exist once; only the arrangement and its styles change with the screen, live.
For pairs whose two boards run the same script. The canvas keeps two boards: they are the drawings of the two arrangements.
Computer from 1024 wide held sideways; anything narrower or upright gets the phone arrangement (an upright iPad was too small for the other)."""
import re
import phonefit

PHONE = '(max-width:1023px), (orientation:portrait)'
WIDE = '(min-width:1024px) and (orientation:landscape)'
MARK = '/*resp*/'      # build_site.py and site_check.mjs look for it

HEAD = "const RSP = matchMedia('%s'); %s\n" % (PHONE, MARK)      # first in the script: lines in it ask which arrangement shows
# A phone script that adds its own class on top of the computer's: a computer runs the class under it, and turning the screen loads the page again
# (what you ticked is kept by me.js). Without such a class the one script simply redraws.
OWN = "if (!RSP.matches) Component = Object.getPrototypeOf(Component);\n"
PARENT = re.compile(r'class Component extends (\w+)')
JS = """
Component = (Base => class extends Base {
  componentDidMount() { super.componentDidMount?.(); RSP.addEventListener('change', () => { if (TWO) return location.reload(); this.forceUpdate(); dispatchEvent(new Event('resize')); }); }
  renderVals() { const ph = RSP.matches; return { ...super.renderVals(), ph, wide: !ph }; }
})(Component);
"""

# where the two boards' shared script differs in a line, the line asks which arrangement shows: (the phone board's text, what it becomes)
MAP = [('return Math.max(.2, Math.min((s.vw - 14) / ((I.w - 12) * K), (s.vh - 480) / ((I.h - 12) * K)));',
        'return RSP.matches ? Math.max(.2, Math.min((s.vw - 14) / ((I.w - 12) * K), (s.vh - 480) / ((I.h - 12) * K))) : Math.max(.4, Math.min((s.vw - 500) / ((I.w - 12) * K), (s.vh - 214) / ((I.h - 12) * K)));'),
       ('Math.min(8, s.z * f)', 'Math.min(RSP.matches ? 8 : 4, s.z * f)'),
       ('a = Math.max(0, I.w * K * Z / 2 - 40), b = Math.max(0, I.h * K * Z / 2 - 40);', 'a = Math.max(0, RSP.matches ? I.w * K * Z / 2 - 40 : (I.w * K * Z - (s.vw - 500)) / 2), b = Math.max(0, RSP.matches ? I.h * K * Z / 2 - 40 : (I.h * K * Z - (s.vh - 214)) / 2);')]
SWAPS = {
    'Map_Explore': MAP, 'Map_Gather': MAP, 'Map_Dishes': MAP,
    'Pets_Case': [('ux(Math.max(-440, Math.min(440, a[0])))', 'ux(RSP.matches ? Math.max(-440, Math.min(440, a[0])) : a[0])'),
                  ('Math.max(0, Math.min(0, 1)) * q', 'Math.max(0, Math.min(RSP.matches ? 0 : .22, (H - 24) / (s * 536) - 1)) * q'),
                  ('const gx = (W - 58 - V.x) / V.s, gy = (34 - V.y) / V.s;', 'const gx = (W - (RSP.matches ? 58 : 78) - V.x) / V.s, gy = ((RSP.matches ? 34 : 46) - V.y) / V.s;')],
    'Prayer_Page': [('const s = Math.max(W * 1.02 / 565, H / 1310), ox = W / 2 - 508 * s, oy = Math.min(0, 122 - 212 * s),',
                     'const s = RSP.matches ? Math.max(W * 1.02 / 565, H / 1310) : Math.max(H * .92 / 900, W * .72 / 1440), ox = W / 2 - 508 * s, oy = RSP.matches ? Math.min(0, 122 - 212 * s) : 150 - 212 * s,'),
                    ("this.spr('beam', 508, 500, 960,", "this.spr('beam', 508, RSP.matches ? 500 : 560.5, RSP.matches ? 960 : 761,"),
                    ('x.fillText(SK[g.id][1], X, Y + z * .5 + 26, 116);', 'if (RSP.matches) x.fillText(SK[g.id][1], X, Y + z * .5 + 26, 116); else if (W > 860) x.fillText(SK[g.id][1], X, Y + z * .5 + 32);'),
                    ('Math.min((W - 22) / C,', 'Math.min((W - (RSP.matches ? 22 : 90)) / C,')],
}
STYLE = re.compile(r'<style>(.*?)</style>', re.S)
DATA = re.compile(r'<!--DATA:.*?-->')


def split(board):
    markup, _, logic = board.partition('<!--SCRIPT-->')
    data = DATA.findall(markup)
    return ''.join(STYLE.findall(markup)), STYLE.sub('', DATA.sub('', markup)), logic, data


def join(phone, desk, name, names, fix=''):
    """-> one board. name: the computer board's; names: phone board -> computer board, so that every link leads to the joined page.
    fix: script run on the joined component, for what the computer arrangement starts with."""
    pc, pm, pl, pd = split(phone); dc, dm, dl, dd = split(desk)
    if pd != dd: raise SystemExit(name + ': the two boards use different data files')
    if 'class Component extends' not in pl: raise SystemExit(name + ': the phone board has no script of its own')
    for a, b in SWAPS.get(name, []):
        if a not in pl: raise SystemExit(f'{name}: this line of the script has changed: {a[:60]}')
        pl = pl.replace(a, b)
    to = lambda t: re.sub(r'\b(%s)_([LD])\.dc\.html' % '|'.join(sorted(names, key=len, reverse=True)), lambda m: f'{names[m[1]]}_{m[2]}.dc.html', t)
    css = f'<style>@media {PHONE}{{{pc}{phonefit.css()}}}\n@media {WIDE}{{{dc}}}</style>'
    body = f'<sc-if value="{{{{ph}}}}">{pm}</sc-if><sc-if value="{{{{wide}}}}">{dm}</sc-if>'
    two = PARENT.findall(pl)[-1:] != PARENT.findall(dl)[-1:]
    return ''.join(pd) + css + to(body) + '<!--SCRIPT-->' + HEAD + f'const TWO = {str(two).lower()};\n' + phonefit.JS_ONLY + to(pl) + (OWN if two else '') + fix + JS
