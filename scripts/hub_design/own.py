"""The one way to say what you have, the same on every card (user, 27 Dec): 'I have it' while not owned, then - value +. One below the lowest = not owned again.
Only what belongs to the thing itself: relic stars, the rarity and stars of a skill or Fantomon. Levels belong to slots and are set on the home (growth_card.js)."""
from p_relics3 import when
SVG = lambda d: f'<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.8" stroke-linecap="round"><path d="{d}"/></svg>'
CTL = lambda v: (when(f'{v}.none', f'<button class="own1" onClick="{{{{{v}.add}}}}">I have it</button>') + when(f'{v}.mine', f'<div class="own2"><button onClick="{{{{{v}.dn}}}}" title="{{{{{v}.dnT}}}}" aria-label="{{{{{v}.dnT}}}}">' + SVG('M5 12h14')
       + f'</button><span><em>{{{{{v}.lab}}}}</em><b>{{{{{v}.stN}}}}</b><i class="{{{{{v}.stI}}}}"></i></span><button class="{{{{{v}.upC}}}}" onClick="{{{{{v}.up}}}}" title="One star more" aria-label="One star more">' + SVG('M5 12h14M12 5v14') + '</button></div>'))
# rarity and stars as one number, 1 to 34 (TbSkillRankInfo). put(null) = not owned
JS = """
const RKS = [1, 3, 6, 10, 16, 24], RKN = ['Rare', 'Epic', 'Legendary', 'Mythic', 'Divine', 'Chroma'], RKOF = m => { let q = 5; while (RKS[q] > m) q--; return [q, m - RKS[q]]; };
const OWNER = (m, low, put) => { const [q, n] = m == null ? [0, 0] : RKOF(m); return { none: m == null, mine: m != null, add: () => put(low), dn: () => put(m > low ? m - 1 : null), dnT: m > low ? 'One star less' : 'I do not have it', up: () => { if (m < 34) put(m + 1); }, upC: m < 34 ? '' : 'off', lab: RKN[q], stN: n || '', stI: n ? 'ost qs' + q : 'nil' }; };
"""
CSS = """
.own1{flex:none!important;width:auto!important;height:36px;padding:0 16px!important;border-radius:11px;background:var(--o1,#e4e793)!important;color:var(--o1i,#2a2a2a)!important;font:800 15px/36px F1!important;transition:filter .2s}.own1:hover{filter:brightness(1.1)}
.own2{flex:none;display:inline-flex;align-items:center;height:36px;border-radius:11px;background:var(--o2,rgba(0,0,0,.34));color:var(--o2i,#f3f3ee)}.own2 button{display:grid!important;place-items:center;width:36px!important;height:36px!important;flex:none!important;padding:0!important;border-radius:11px;color:inherit!important;background:none!important;transition:background-color .2s}.own2 button:hover{background:rgba(128,128,128,.25)!important}.own2 button.off{opacity:.3;cursor:default!important}
.own2>span{display:flex!important;align-items:center;justify-content:center;gap:4px;min-width:46px;color:inherit!important}.own2{width:max-content!important}.own2>span:has(em:not(:empty)){min-width:112px}.own1 span,.own2 span span{font:inherit!important;color:inherit!important;display:inline!important}.own2 em{font:700 15px/36px F2;font-style:normal}.own2 em:empty,.own2 b:empty{display:none}.own2 b{font:800 16px/36px F1}.own2 i{flex:none}.ost{display:block;width:19px;height:19px;background:center/contain no-repeat}.own2 .rsx{width:20px;height:20px;margin:0}.own2 .p6{width:24px;height:24px}.own2 .voff{opacity:.35;filter:grayscale(1)}
"""
STARS = lambda url: ''.join(f'.ost.qs{i}{{background-image:url({url(f"q_star{i}.webp")})}}' for i in range(6))
