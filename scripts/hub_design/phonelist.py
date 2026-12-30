"""What the phone's list pages share (Relics, Pets; 30 Dec): the pill with island, class and fight, the picker it opens, Owned and Edit, and three tabs. Each page adds its own material."""
import os
import p_phonehome as P
from p_relics3 import each, when

HERE = os.path.dirname(os.path.abspath(__file__)); F1, F2 = "'M PLUS Rounded 1c'", "'Asap Condensed'"
MIN, PLUS = (f'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.6" stroke-linecap="round"><path d="{d}"/></svg>' for d in ('M5 12h14', 'M5 12h14M12 5v14'))
TOP = ('<div class="tpp"><button class="wh" onClick="{{pkG}}" aria-label="Island, class and fight"><i class="{{wI}}"></i><i class="{{wC}}"></i>' + when('wT', '<span>{{wF}}</span>') + '</button><span class="gr1"></span>'
       + when('canOwn', '<button class="{{owC}}" onClick="{{owG}}" aria-pressed="{{owP}}"><i class="swt"></i>Owned</button>') + when('canEd', '<button class="{{edC}}" onClick="{{goEd}}">{{edT}}</button>') + '</div>')
TABS = '<div class="tbs">' + each('pages', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}">{{x.n}}</button>') + '</div>'
IC = lambda l: '<div class="op2">' + each(l, 'x', '<button class="{{x.c}}" onClick="{{x.go}}"><i class="{{x.im}}"></i>{{x.n}}</button>') + '</div>'
TX = lambda l: '<div class="op2">' + each(l, 'x', '<button class="t {{x.c}}" onClick="{{x.go}}">{{x.n}}</button>') + '</div>'
PICK = when('pick', '<section class="sht pks"><h4>Island</h4>' + IC('oI') + '<h4>Class</h4>' + IC('oC') + when('wT', '<h4>Fight</h4>' + TX('oF') + '<h4>Rated</h4>' + TX('oR')) + '</section>')
VEIL = when('veil', '<button class="vlp" onClick="{{pkX}}" aria-label="Close"></button>')
HINT = when('hint', '<div class="eqp"><span>{{hint}}</span>' + when('hintX', '<button class="btn" onClick="{{hintX}}">Cancel</button>') + '</div>')


def css(name, th, **k):
    c = ''.join(open(os.path.join(HERE, f), encoding='utf-8').read() for f in ('list_phone.css', name))
    for a, b in {**k, 'F1': F1, 'F2': F2}.items(): c = c.replace(a, b)
    return c + P.shell_css(th)


# the picker's lists out of what the desktop bar gets
JS = """
const PHL = (V, s, T, o) => { const on = x => / on\\b/.test(' ' + (x.cls || '')) ? 'on' : / shut\\b/.test(' ' + (x.cls || '')) ? 'shut' : '', L = (l, k) => l.filter(x => x.n).map(x => ({ n: x.n, im: x.im || '', c: on(x), go: x.go }));
  Object.assign(V, { oI: L(o.isl), oC: L(o.cls), oF: L(o.fights), oR: L(o.views), pick: !!s.pan, pkG: () => T.setState({ pan: !s.pan, ...o.shut }), pkX: () => T.setState({ pan: false, ...o.shut }), veil: !!(s.pan || o.open) });
  const f = V.oF.find(x => x.c === 'on'); V.wI = (V.oI.find(x => x.c === 'on') || V.oI[0]).im; V.wC = (V.oC.find(x => x.c === 'on') || V.oC[0]).im; V.wF = f ? f.n : ''; };
"""
