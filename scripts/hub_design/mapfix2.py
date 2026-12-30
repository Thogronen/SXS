"""30 Dec, second round: smaller map markers without the white circle, room between name and monster, a clock instead of 'Back in'. Same replacements for the sources and the live desktop boards."""
import glob
G = 'filter:drop-shadow(0 0 2px #ffe04d) drop-shadow(0 0 4px #ffe04d)'
CLK = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23d5dcd8' stroke-width='2.6' stroke-linecap='round'%3E%3Ccircle cx='12' cy='12' r='9.5'/%3E%3Cpath d='M12 6.5V12l3.6 2.4'/%3E%3C/svg%3E\")"
CSS = [('.wsr,.wmk{width:26px;height:26px;padding:0;border-radius:50%;background:#f7f5ec;box-shadow:0 0 0 1.5px rgba(20,30,38,.5);', '.wsr,.wmk{width:18px;height:18px;padding:0;border-radius:50%;'),
 ('.wsr .wi{width:20px;height:20px}', '.wsr .wi{width:18px;height:18px}.wsr .wi,.wsp0 .wi{filter:drop-shadow(0 0 1px #fff) drop-shadow(0 0 1px #fff) drop-shadow(0 1px 1px rgba(8,18,26,.6))}'),
 ('.wsr:hover,.wsr.on,.wsp0:hover,.wsp0.po{box-shadow:0 0 0 3px #e4e793,0 2px 7px rgba(8,18,26,.5)}', '.wsr:hover,.wsr.on,.wsp0:hover,.wsp0.po,.wsp0.on{' + G + '}'),
 ('.wlk9{width:35px;height:35px;', '.wlk9{width:29px;height:29px;'), ('.wlk9 .wi{width:26px;height:26px}', '.wlk9 .wi{width:21px;height:21px}'),
 ('.wsp0{width:34px;height:34px;padding:0;border-radius:50%;background:#f7f5ec;box-shadow:0 2px 7px rgba(8,18,26,.5);', '.wsp0{width:24px;height:24px;padding:0;border-radius:50%;'), ('.wsp0 .wi{width:26px;height:26px}', '.wsp0 .wi{width:24px;height:24px}'),
 ('.wsp0 em{position:absolute;right:-7px;bottom:-5px;min-width:18px;height:18px;padding:0 3px;', '.wsp0 em{position:absolute;right:-7px;bottom:-5px;min-width:15px;height:15px;padding:0 3px;'),
 ('.wsp0.on{box-shadow:0 0 0 3px #e4e793,0 2px 7px rgba(8,18,26,.5)}', '.wsp0.on em{background:#e4e793;color:#2a2a2a}'), ('.wsp0.mo,.wsr.mo{background:none;box-shadow:none}', ''),
 ('.wsp0.mo,.wsp0.mo .wi{width:52px;height:52px}', '.wsp0.mo,.wsp0.mo .wi{width:30px;height:30px}'), ('.wsr.mo,.wsr.mo .wi{width:44px;height:44px}', '.wsr.mo,.wsr.mo .wi{width:24px;height:24px}'), ('.wsp0.mo em{right:-3px;bottom:-3px}', ''),
 ('.wsp0.mo:hover .wi,.wsr.mo:hover .wi,.wsp0.mo.po .wi,.wsr.mo.on .wi{' + G + '}', ''), ('.wyf{position:absolute;width:42px;height:42px}', '.wyf{position:absolute;width:30px;height:30px}'),
 ('cursor:pointer;translate:-50% -94%;scale:var(--iz);', 'cursor:pointer;translate:-50% -94%;scale:calc(var(--iz)*.82);'),
 ('gap:2px;height:104px;', 'gap:2px;height:112px;'), ('.ypko small{justify-content:center;', '.ytm>span:before{content:"";display:inline-block;width:14px;height:14px;margin-right:5px;vertical-align:-2px;background:' + CLK + '}.ypko small{margin-top:5px;justify-content:center;')]
JS = [("w: 'Back in ' + D.back[t], fs: [], fc: ''", "w: D.back[t], fs: [], fc: 'ytm'"), ("r: n[2] === 4 ? 25 : 20, w: .3", "r: n[2] === 4 ? 19 : 17.5, w: .3"), ("r: n[2] === 4 ? 21 : 13.5, w: 1", "r: n[2] === 4 ? 13 : 10, w: 1"),
 ("P.push({ t: 'y', n, x: n[0], y: n[1], r: 20, w: 1 })", "P.push({ t: 'y', n, x: n[0], y: n[1], r: 15, w: 1 })"), ("x: g[0], y: g[1], r: 19, w: .5", "x: g[0], y: g[1], r: 16, w: .5"), ("y: ax[1] - 35 / K / Z, r: 31", "y: ax[1] - 29 / K / Z, r: 26")]
def go(p, L):
    s = open(p, encoding='utf-8', newline='').read()
    for a, b in L: assert s.count(a) == 1, (p, s.count(a), a[:80])
    for a, b in L: s = s.replace(a, b)
    assert len(s.encode()) < 2097152 or not p.endswith('html'); open(p, 'w', encoding='utf-8', newline='').write(s); print(p, len(s.encode()))
if __name__ == '__main__':
    go('p_map.py', CSS); go('map.js', JS)
    for p in glob.glob('out_canvas/live/Map_*.html'): go(p, CSS + JS)
