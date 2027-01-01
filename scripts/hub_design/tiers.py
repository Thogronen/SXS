"""The one tier scale, for every page: a small dark badge, the letter in the tier's colour. Lime, green, teal, slate blue, grey (user, 2026-12-23; solid colours looked ugly).
Badge: class 'tv' + tier. Letter on something dark: class 'lt' + tier, colour var(--i)."""
T = {'SS': '#f0f38f', 'S': '#a9d886', 'A': '#6cc8be', 'B': '#93b0ca', 'C': '#8b929c', 'X': '#8b929c'}      # X: not measured yet
T['SSS'] = T['SS']
CSS = ('/* tiers */' + ''.join(f'.tv{t}{{--tf9:{l}}}.lt{t}{{--i:{l}}}' for t, l in T.items())
       + ','.join(f'.tv{t}.tv{t}.tv{t}' for t in T) + "{flex:none;box-sizing:border-box;min-width:20px!important;width:20px!important;height:20px!important;padding:0!important;border-radius:6px!important;background:rgba(15,15,17,.84)!important;color:var(--tf9)!important;font:900 12.5px/20px 'M PLUS Rounded 1c'!important;text-align:center}"
       + ','.join(f'.kisl .lt{t}:not(.kon),.mrt .lt{t}:not(.on),.pn.dk .kr .lt{t}:not(.on),.pcr .lt{t}' for t in T) + '{color:var(--i)!important}')
