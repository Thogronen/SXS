"""Home on a phone: the same scene as p_one, swiped sideways. Names show while it moves (scroll-driven CSS), targets are cards you swipe, the profile opens from a bar at the bottom."""
from p_one import *

TOP = 104                               # px cut off the top of the desktop scene
VIEW = 486                              # height of the scene on the phone


def css_p():
    return css() + f"""<style>
@property --p{{syntax:'<number>';inherits:true;initial-value:0}}
@property --pd{{syntax:'<number>';inherits:true;initial-value:0}}
.ph{{width:390px;height:844px}}
.sea{{position:absolute;left:0;top:0;width:390px;height:{VIEW}px;overflow-x:auto;overflow-y:hidden;scrollbar-width:none;touch-action:pan-x pan-y}}
.sea::-webkit-scrollbar,.tgs::-webkit-scrollbar{{display:none}}
.wide{{position:relative;width:1440px;height:{VIEW}px;overflow:hidden;animation:adj linear both;animation-timeline:scroll(nearest inline)}}
@keyframes adj{{from{{--p:0}}to{{--p:1}}}}
.lag{{position:absolute;left:0;top:-{TOP}px;width:1440px;height:900px;--pd:var(--p);transition:--pd .9s ease-in .15s,--on .3s}}
.see{{--move:clamp(0,max(var(--p) - var(--pd),var(--pd) - var(--p))*30,1)}}
.ph .tip,.ph .tl em{{display:none}}
.ph .ob>a:active{{filter:brightness(1.25)}}
.ph .tools{{left:12px;top:12px;gap:8px}}
.ph .sw1{{left:205px;top:0;width:86px;height:86px}}
.low{{position:absolute;left:0;right:0;top:{VIEW - 18}px;bottom:0;background:var(--page);border-radius:18px 18px 0 0;box-shadow:0 -6px 18px rgba(0,0,0,.22)}}
.tgs{{position:absolute;left:0;right:0;top:14px;height:262px;display:flex;gap:10px;padding:0 12px 10px;overflow-x:auto;overflow-y:hidden;scroll-snap-type:x mandatory;scroll-padding:0 12px;scrollbar-width:none}}
.tg{{flex:0 0 332px;scroll-snap-align:start;background:var(--panel);border-radius:14px;overflow:hidden;box-shadow:0 3px 10px rgba(0,0,0,.16);display:flex;flex-direction:column}}
.tg header{{display:flex;align-items:center;gap:12px;height:62px;padding:0 16px;flex:0 0 auto}}
.tg header img{{object-fit:contain}}.tg header div{{display:flex;flex-direction:column}}
.tg header b{{font:900 17px/1.2 'M PLUS Rounded 1c'}}.tg header span{{font:600 13.5px/1.2 'Asap Condensed';color:#c4c4bf}}
.tg ol{{flex:1;margin:0;padding:10px 16px;list-style:none;display:flex;flex-direction:column;justify-content:center;gap:11px}}
.tg li{{display:grid;grid-template-columns:14px 1fr;gap:0 10px;align-items:start}}
.tg u{{text-decoration:none;font:900 15px/20px 'M PLUS Rounded 1c';color:var(--muted)}}
.tg li b{{font:800 15px/20px 'M PLUS Rounded 1c'}}
.tg li p{{margin:0;display:flex;align-items:baseline;justify-content:space-between;gap:8px}}
.tg li small{{grid-column:2;font:600 13.5px/18px 'Asap Condensed';color:var(--muted)}}
.its{{grid-column:2;display:flex;flex-wrap:wrap;gap:2px 12px;padding:3px 0}}
.pb{{position:absolute;left:12px;right:12px;bottom:12px;background:var(--panel);border-radius:16px;overflow:hidden;box-shadow:0 4px 18px rgba(0,0,0,.3);z-index:6}}
.pb>label{{display:flex;align-items:center;gap:12px;height:62px;padding-right:16px;cursor:pointer}}
.pb>label img{{width:58px;height:62px;object-fit:cover;object-position:50% 12%}}
.pb>label div{{display:flex;flex-direction:column;flex:1}}
.pb>label b{{font:900 17px/1.25 'M PLUS Rounded 1c'}}.pb>label span{{font:600 13.5px/1.2 'Asap Condensed';color:#c4c4bf}}.pb>label em{{font:900 18px 'M PLUS Rounded 1c';color:#e4e793}}
.pb svg{{transition:rotate .3s}}.R:has(#kt:checked) .pb svg{{rotate:180deg}}
.pb .kitb{{height:0;padding:0 14px;gap:16px;justify-content:center;transition:height .3s;overflow:hidden;flex:none}}
.R:has(#kt:checked) .pb .kitb{{height:188px}}
.pb .gr a{{width:58px;height:58px}}.pb .gr a img{{width:48px;height:48px}}
.pb .sk div{{grid-template-columns:repeat(4,38px)}}.pb .sk a,.pb .sk img{{width:38px;height:38px}}.pb .sk small{{font-size:12.5px;padding-bottom:3px}}
</style>"""


def target(k, z, t, w, st):
    def li(j, a, x, r):
        side = below = ''
        if x == 'ITEMS': below = '<div class="its">' + ''.join(f'<a class="it" href="#"><img src="{trim(ICON[n])}" alt="">{c} {n}</a>' for _, c, n in NEEDS) + '</div>'
        elif x == 'CART': side = when()
        elif x: side = f'<span class="it"><img src="{trim("items/57")}" alt="" style="width:20px;height:20px">{x} Stamina</span>'
        return f'<li><u>{j}</u><p><b>{esc(a)}</b>{side}</p>{below}{f"<small>{esc(r)}</small>" if r else ""}</li>'
    return (f'<article class="tg"><header class="bar2"><img src="{trim(k)}" alt="" style="width:{z}px;height:{z}px"><div><b>{esc(t)}</b>{f"<span>{esc(w)}</span>" if w else ""}</div></header>'
            f'<ol>{"".join(li(j, *s) for j, s in enumerate(st, 1))}</ol></article>')


def bar():
    gear = ''.join(f'<a href="#" aria-label="Gear, +{n}"><img src="{trim(k)}" alt=""><i>+{n}</i></a>' for k, n in GEAR)
    sk = lambda ids: ''.join(f'<a href="#" aria-label="{esc(item_name(int(i)))}"><img src="{spr("skills/" + i)}" alt=""></a>' for i in ids)
    return (f'<section class="pb" aria-label="Your profile"><label class="bar2" for="kt"><img src="{trim("skills/ImgProfessionBg_Blue", 400, (30, 170, 290, 562))}" alt=""><div><b>Mage</b><span>Elite III · Level {E12["level"]}</span></div><em>96.4K</em>'
            f'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 15.5 12 8.5l7 7"/></svg></label>'
            f'<div class="kitb"><div class="gr">{gear}</div><div class="sk"><div><small>Techniques</small>{sk(SKILLS[:4])}</div><div><small>Charms</small>{sk(SKILLS[4:])}</div></div></div></section>')


def phone(theme):
    return css_p() + (f'<div class="R ph {theme or "lt"}{" full" if theme else ""}">{SWITCHES}<input type="checkbox" class="hid" id="kt">'
                      f'<div class="sea" tabindex="0" aria-label="Your home, swipe sideways"><div class="wide"><div class="lag"><div class="see hw">{world()}</div></div></div></div>'
                      f'{sun()}{tools().replace("right:20px", "right:12px")}'
                      f'<div class="low"><div class="tgs" aria-label="Targets, swipe sideways">{"".join(target(*t) for t in PLAN)}</div></div>{bar()}</div>')


ROWS = [('Home on a phone', [
    ('Home_Phone_L.dc.html', 'Home · phone · day', lambda: phone(L), 390, 844),
    ('Home_Phone_D.dc.html', 'Home · phone · night', lambda: phone(D), 390, 844)])]
