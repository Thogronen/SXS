"""One rule for every phone page, on every phone and tablet (user, 30 Dec: "all designs are responsive").
core.board() adds this to each phone board (390 x 844 with the class fh). On the canvas nothing changes: the frame is 390 x 844.
Phones: the page is 390 wide and scaled to the screen, its height is whatever the phone leaves. Wider than 500: the page gets wider instead of bigger, up to 640; beyond that it stands in the middle.
Pages use var(--W) and var(--H), never 390 or 844; script code asks PHH() for the height and hears 'phonefit' when it changes. site.js does the same job for the desktop pages."""
import os
JS = """<meta name="viewport" content="width=device-width,initial-scale=1">
<script>
(() => { const E = document.documentElement, fit = () => { const w = innerWidth, h = innerHeight; if (!w || !h) return;
  const want = Math.min(w / 390, Math.max(1.28, Math.min(1.6, w / 640))), k = Math.max(Math.min(want, h / 560), Math.min(want, .85)), W = Math.min(640, w / k), H = Math.max(560, h / k), r = v => Math.round(v * 1000) / 1000;
  const n = { '--k': r(k), '--W': r(W) + 'px', '--H': r(H) + 'px', '--hz': r(Math.max(1, (H - 62) / 782)), '--ys': r(.8 * Math.max(.5, Math.min(1.1, (H - 336) / 508))) }; for (const q in n) E.style.setProperty(q, n[q]); for (const [c, on] of [['wide', W > 480], ['short', H < 760], ['tiny', H < 640]]) E.classList.toggle(c, on); window.PHONE = { k, W, H }; dispatchEvent(new Event('phonefit')); };
  window.PHH = () => (window.PHONE || { H: 844 }).H; fit(); addEventListener('resize', fit); })();
</script>
"""


JS_ONLY = JS.split('<script>\n', 1)[1].rsplit('</script>', 1)[0]      # the same, for a page that has the viewport line already (responsive.py)


def css():
    return open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'phonefit.css'), encoding='utf-8').read()


def on(body, w):
    """Is this board a phone page of the present kind?"""
    import re
    return w == 390 and bool(re.search(r'<(?:div|main|section) class="[^"]*\bfh\b', body))
