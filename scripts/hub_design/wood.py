"""The cabinet's wood, drawn sharp in the style of the desk in the upstairs room: rose wood, gold corners, thin grain, dark outline. SVG, as data URIs."""
import urllib.parse, random
DAY = dict(o='#2c2326', hi='#e2a990', f1='#c4826d', f2='#ab6b5b', lo='#7f4c47', gr='#8d5549', g1='#e8cf8a', g2='#c39b4e', g3='#8a6733'); NIGHT = dict(o='#15131f', hi='#94707c', f1='#775260', f2='#674553', lo='#472f40', gr='#4f3445', g1='#b39f78', g2='#8d7149', g3='#5b4736')
uri = lambda s: 'url("data:image/svg+xml,' + urllib.parse.quote(s, safe="/:=' ,()") + '")'


def plank(w, h, c, cap=True, seed=1, edge=None):
    """A board seen from the front: lit top edge, face with grain, darker lower edge, gold corners."""
    r = random.Random(seed); e = edge or max(5, h * .16); t = max(3, h * .1); s = f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'><defs><linearGradient id='a' x2='0' y2='1'><stop stop-color='{c['f1']}'/><stop offset='1' stop-color='{c['f2']}'/></linearGradient><linearGradient id='g' x2='0' y2='1'><stop stop-color='{c['g1']}'/><stop offset='1' stop-color='{c['g2']}'/></linearGradient></defs>"
    s += f"<rect x='1' y='1' width='{w - 2}' height='{h - 2}' rx='5' fill='url(#a)'/><path d='M3 {h - e:.0f}H{w - 3}V{h - 3}H3Z' fill='{c['lo']}'/><path d='M4 {1 + t / 2:.1f}H{w - 4}' stroke='{c['hi']}' stroke-width='{t:.1f}'/>"
    x = 60
    while x < w - 160:
        L = r.randint(90, 210); y = r.uniform(t + 5, h - e - 5); b = r.uniform(-.24, .24) * h; k = r.random()
        s += (f"<path d='M{x} {y:.0f}q{L / 2:.0f} {b:.0f} {L} 0' " if k < .62 else f"<path d='M{x} {h * .42:.0f}q{L * .45:.0f} {-h * .2:.0f} {L * .8:.0f} 0q{-L * .35:.0f} {h * .24:.0f} {-L * .8:.0f} 0' ") + f"fill='none' stroke='{c['gr']}' stroke-width='1.3' stroke-linecap='round' opacity='.65'/>"; x += L + r.randint(20, 90)
    if cap:
        d = min(h * .95, 40)
        for sx in (f"", f"transform='translate({w} 0) scale(-1 1)'"):
            s += f"<g {sx}><path d='M2 6Q2 2 6 2H{d:.0f}L{d * .62:.0f} {h * .42:.0f}L{d * .7:.0f} {h - 2}H6Q2 {h - 2} 2 {h - 6}Z' fill='url(#g)' stroke='{c['g3']}' stroke-width='1.6' stroke-linejoin='round'/><path d='M7 {h * .22:.0f}H{d * .6:.0f}L7 {h * .5:.0f}ZM7 {h * .62:.0f}L{d * .46:.0f} {h * .8:.0f}H7Z' fill='{c['g3']}' opacity='.5'/></g>"
    return s + f"<rect x='1.2' y='1.2' width='{w - 2.4}' height='{h - 2.4}' rx='5' fill='none' stroke='{c['o']}' stroke-width='2.4'/></svg>"


def post(w, h, c, seed=3):
    r = random.Random(seed); s = f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'><defs><linearGradient id='a'><stop stop-color='{c['hi']}'/><stop offset='.16' stop-color='{c['f1']}'/><stop offset='.8' stop-color='{c['f2']}'/><stop offset='.86' stop-color='{c['lo']}'/></linearGradient></defs><rect width='{w}' height='{h}' fill='url(#a)'/>"; y = 40
    while y < h - 100: L = r.randint(70, 170); x = r.uniform(w * .3, w * .7); s += f"<path d='M{x:.0f} {y}q{r.uniform(-4, 4):.0f} {L / 2:.0f} 0 {L}' fill='none' stroke='{c['gr']}' stroke-width='1.3' stroke-linecap='round' opacity='.65'/>"; y += L + r.randint(10, 60)
    return s + f"<path d='M1.2 0V{h}M{w - 1.2} 0V{h}' stroke='{c['o']}' stroke-width='2.4'/></svg>"


def plaque(w, h, c, face, m=5, b=5):
    """A plaque hung on the back of the case: a wooden rim with brass pins, a smooth face so text stays clean. m = air around it, b = rim."""
    x, y, W, H = m, m, w - 2 * m, h - 2 * m; r = lambda i, rx, a: f"<rect x='{x + i}' y='{y + i}' width='{W - 2 * i}' height='{H - 2 * i}' rx='{rx}' {a}/>"
    s = f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'><defs><linearGradient id='a' x2='0' y2='1'><stop stop-color='{c['f1']}'/><stop offset='1' stop-color='{c['lo']}'/></linearGradient><linearGradient id='b' x2='0' y2='1'><stop stop-color='{face[0]}'/><stop offset='1' stop-color='{face[1]}'/></linearGradient></defs>"
    s += f"<rect x='{x}' y='{y + 3}' width='{W}' height='{H}' rx='9' fill='rgba(0,0,0,.4)'/>" + r(1, 8, "fill='url(#a)'") + r(1.9, 7, f"fill='none' stroke='{c['hi']}' stroke-width='1.2' opacity='.7'") + r(b + 1, 5, f"fill='url(#b)' stroke='{c['o']}' stroke-width='1.4'") + r(1, 8, f"fill='none' stroke='{c['o']}' stroke-width='2'")
    for px in (x + b, x + W - b):
        for py in (y + b, y + H - b): s += f"<circle cx='{px}' cy='{py}' r='3' fill='{c['g2']}' stroke='{c['o']}' stroke-width='1.2'/><circle cx='{px - .8}' cy='{py - .9}' r='1' fill='{c['g1']}'/>"
    return s + '</svg>'
