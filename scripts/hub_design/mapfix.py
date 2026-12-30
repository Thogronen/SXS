"""30 Dec: the same replacements in the source files and in the live desktop Map boards (see PLAN.md)."""
import re
JS = [("w.length > 2 ? 's' : ''} first` : 'You can open it next', b: 'Blessing ' + (this.bless() + 1), go:", None),
      ("o ? 'Open' : 'Not open yet'", "o ? 'Open' : 'Unopened'"), ("'Not open after all'", "'Unopened'")]
GOAL = ("t: goal.w.length > 1 ? `${goal.w.length - 1} other area${goal.w.length > 2 ? 's' : ''} first` : 'You can open it next', b: 'Blessing ' + (this.bless() + 1), go:",
        "t: `Opens Blessing ${this.bless() + 1}` + (goal.w.length > 1 ? `, ${goal.w.length - 1} area${goal.w.length > 2 ? 's' : ''} before it` : ''), go:")
JS = [GOAL] + JS[1:]
HT = [('<b>Goddess Statue</b><small>Raises your Blessing: more XP from your Bed</small>', '<b>Goddess Statue</b>'),
      ('<b>Lost Goddess Statue</b><small>1% more XP from your Bed, and a small stat boost</small>', '<b>Lost Goddess Statue</b>'),
      ('<strong>{{gl.b}}</strong>', ''), ('<div class="ypkv" onClick="{{ddx}}"></div><div class="ypkl">', '<div class="ypkl">')]
CSS_A, CSS_B = '.ypkv{position:fixed', '.yhu .yig0:disabled{cursor'
TRAY = ('.wR .ypkb.on,.wR .ypkb.on:hover{background:#1c2624;border-radius:12px 12px 0 0;box-shadow:none}.ypkb.on:after{content:"";position:absolute;left:0;right:0;top:100%;height:13px;background:#1c2624}'
        '.yg>.ypkl{position:relative;z-index:5;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;padding:12px 14px;background:#1c2624}'
        '.wR .ypko{position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;height:104px;padding:0 3px;border-radius:12px;background:rgba(255,255,255,.07);color:#fff;text-align:center}.wR .ypko:hover{background:rgba(255,255,255,.12)}.wR .ypko.on{background:rgba(228,231,147,.13);box-shadow:inset 0 0 0 2px #e4e793}'
        '.ypko>.wi{width:42px;height:42px}.ypko:not(.on)>.wi{opacity:.55}.ypko .yn0>b{font-size:14px;line-height:16px;white-space:normal}.ypko i:nth-last-of-type(n+4)~i{margin-left:-10px}.ypko i:nth-last-of-type(n+6)~i{margin-left:-14px}.wR .ypko .yfs span{margin-left:1px}.ypko small{justify-content:center;font-size:13.5px;word-spacing:0}.ypko>em{position:absolute;left:7px;top:5px;font:700 13px/16px F2;color:#e4e793!important}'
        '.ypko.on>u{position:absolute;right:6px;top:6px;width:20px;height:20px;border-radius:50%;background:#e4e793 @TK 50%/14px no-repeat}.yg .ypdn{grid-column:1/-1;height:42px;border-radius:11px;background:#e4e793;color:#2a2a2a;font:800 15px/42px F1;text-align:center}')
def css(s):
    a = s.index(CSS_A); b = s.index(CSS_B, a); old = s[a:b]; tk = re.search(r'url\("data:image/svg\+xml.*?"\)', old)[0]
    f = re.search(r"font:600 13px/18px ([^;]+?);color:#e4e793", old)[1]; g = re.search(r"\.ypkb b\{font:700 15px/20px ([^}]+)\}", s)[1]
    return s[:a] + TRAY.replace('@TK', tk).replace(' F2', ' ' + f).replace(' F1', ' ' + g) + s[b:]
def rep(s, L):
    for a, b in L: assert s.count(a) == 1, (s.count(a), a[:70]); s = s.replace(a, b)
    return s
# the row of tiles, then one button that closes it
SRC_T = ("""<em>{{x.tag}}</em><u></u></button>') + '</div>')""", """<em>{{x.tag}}</em><u></u></button>') + '<button class="ypdn" onClick="{{ddx}}">Done</button></div>')""")
if __name__ == '__main__':
    W = lambda p, s: open(p, 'w', encoding='utf-8', newline='\n').write(s); R = lambda p: open(p, encoding='utf-8', newline='').read()
    W('map.js', rep(R('map.js'), JS)); W('p_map.py', css(rep(R('p_map.py'), HT + [SRC_T])))
