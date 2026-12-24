"""The bar on top of every list page (first Relics, now Pets too): tabs on the left, Owned only and Edit on the right, and a slim second row with every island and class as an icon.
A page gives it: pages, isl, bcls (or classes), mAny, mShut, owned switch and edit button. Imported late, because the helpers live in p_relics3."""
from p_relics3 import HOME, each, when
from p_cabinet import DOWN, F1, F2

SHUT = when('mAny', '<div class="vsh9" onClick="{{mShut}}"></div>')
TABS = '<a class="vhm" href="#" aria-label="Back to the home">' + HOME + '</a>' + each('pages', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}">{{x.n}}</button>')
PIC = lambda l, small='': '<div class="vic">' + each(l, 'x', '<button class="{{x.cls}}" onClick="{{x.go}}" title="{{x.n}}" aria-label="{{x.n}}"><i class="{{x.im}}"></i>' + when('x.sel', ('<span><b>{{x.n}}</b><small>{{x.lv}}</small></span>' if small else '<b>{{x.n}}</b>')) + '</button>') + '</div>'
CHIP = lambda k, face, menu, cls='': f'<div class="vwr"><button class="{{{{k{k}}}}}" onClick="{{{{go{k}}}}}">{face}{DOWN}</button>' + when(f'm{k}', f'<div class="vmn {cls}">{menu}</div>') + '</div>'
LINE = '<u class="vln"></u>'
RATED = CHIP('R', '<em>Rated</em><b>{{cR}}</b>', '<div class="vml">' + each('views', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}">{{x.n}}</button>') + '</div>', 'vmr')


def bar(right, row, more='', cls='classes'):
    """right: owned switch and edit button. row: what comes after the classes (fights, tickets), each part with LINE in front. more: extra buttons after the tabs."""
    return ('<div class="dk vdk">' + SHUT + '<header class="vhd vB"><nav class="bar2 tb3 vtabs">' + TABS + more + '<span class="vend">' + right + '</span></nav><div class="vrw">'
            + PIC('isl', 1) + '<u class="vln"></u>' + PIC(cls) + row + '</div></header></div>')


# what the bar needs on a page that does not carry the relics' own styles
BASE = """
.vhd{position:relative;z-index:6}.vdk .vhd{box-shadow:0 4px 16px rgba(12,16,22,.34)}.vtabs{display:flex;align-items:center;padding:0 16px!important;gap:0!important}.kr .vtabs>button{color:#c4c4bf}.kr .vtabs>button:hover{color:#fff}.kr .vtabs>.on{color:#e4e793!important;box-shadow:none!important;background:linear-gradient(#dfe55a,#dfe55a) 0 100%/100% 4px no-repeat}.kr .vB .vtabs>button{padding:0 20px}
.vhm{width:38px;height:38px;border-radius:50%;margin-right:12px;display:flex;align-items:center;justify-content:center;background:rgba(255,255,255,.13);color:#f3f3ee;transition:background-color .2s}.vhm:hover{background:rgba(255,255,255,.25)}.vln{display:block;width:1px;height:28px;background:var(--line)}
.vtk{display:flex;gap:2px;box-sizing:border-box;border-radius:10px;background:var(--seg)}.kr .vtk .fbt{border-radius:8px;white-space:nowrap;color:var(--lk);transition:background-color .2s}.kr .vtk .fbt:hover{background:var(--kcard)}.kr .vtk .fbt.on,.kr .vtk .fbt.on:hover{background:var(--sel2);color:var(--seli)}.kr .vtk .fbt.shut,.kr .vtk .fbt.shut:hover{opacity:.45;background:none;cursor:default}
"""
