"""Running, Upcoming and the full calendar behind them: the panel under the pill at home.
Days are server days (day 1 = the day your server opened) from TbActivityInfo, TbRankKeepTimeInfo and the season tables.
Only what has been released: dated festivals that have not started are left out (events_daily.json, released = 1)."""
import links
import kit

CSS = """
.evp{height:804px;display:flex;flex-direction:column}.evp .hd{display:flex;align-items:center;gap:4px;flex:none;padding:12px 12px 10px;border-bottom:1px solid var(--line)}.evp .hd .tb{height:40px;padding:0 15px;border-radius:10px;font:800 16px/40px F1;color:var(--muted);transition:background-color .2s}.evp .hd .tb:hover{background:var(--seg)}.evp .hd .on,.evp .hd .on:hover{background:var(--sel2);color:var(--seli)}
.evp .hd .clb{display:flex;align-items:center;gap:8px;margin-left:auto;height:40px;padding:0 13px 0 11px;border-radius:10px;background:var(--seg);color:var(--ink);font:700 15px/40px F2;transition:background-color .2s}.evp .hd .clb:hover{background:var(--line)}.clb svg{width:20px;height:20px}
.evp .tdl{flex:1;height:auto;min-height:0;padding:8px 12px 12px;position:relative}.evp .tdl h5{position:sticky;top:-8px;z-index:2;margin:6px 0 0;padding:9px 8px 5px;background:var(--panel)}
.er{display:grid;grid-template:21px 19px/40px 1fr auto;column-gap:12px;align-items:center;width:100%;height:56px;padding:8px;border-radius:12px;text-align:left;color:var(--ink);transition:background-color .2s}button.er:hover{background:var(--seg)}.er>.im{grid-row:1/3;width:40px;height:40px}.er b{font:700 16px/21px F2;white-space:nowrap}.er b u{margin-left:9px;text-decoration:none;font:600 14px/21px F2;color:var(--muted)}.er small{grid-column:2;grid-row:2;font:500 14px/19px F2;color:var(--muted);white-space:nowrap}.er em{grid-column:3;grid-row:1;text-align:right;font:700 15px/21px F2;font-style:normal;white-space:nowrap}.er em+small{grid-column:2}.er .r2{grid-column:3;grid-row:2;text-align:right}.er.on,.er.on:hover{background:var(--seg);border-radius:12px 12px 0 0}
.eo{margin:2px 0 6px;padding:0 0 6px;background:var(--seg);border-radius:12px}.eo .td:hover{background:var(--line)}.eo a{display:block;margin:2px 8px 4px 10px;width:max-content;padding:0 12px;border-radius:8px;background:var(--panel);color:var(--ink);font:700 14px/32px F2;text-decoration:none}.eo p{margin:0 8px 6px 60px;font:500 14px/20px F2;color:var(--muted)}
.pi{display:block;border-radius:50%;background-size:cover;background-position:50% 50%}.whl_{background-image:WHALE}
.R.dk:not(:has(#nt:checked)) .wk .k9,.R.lt:has(#nt:checked) .wk .k9{background:#f1efdf;color:#22262a}
.im.cs{background-image:SHEET;background-size:800% 400%!important}.im.sr3{background-position:0.000% 0.000%!important}.im.sr4{background-position:14.286% 0.000%!important}.im.sr5{background-position:28.571% 0.000%!important}.im.sr6{background-position:42.857% 0.000%!important}.im.sr7{background-position:57.143% 0.000%!important}.im.sr8{background-position:71.429% 0.000%!important}.im.sr9{background-position:85.714% 0.000%!important}.im.s6812{background-position:100.000% 0.000%!important}.im.s6813{background-position:0.000% 33.333%!important}.im.s6814{background-position:14.286% 33.333%!important}.im.s6851{background-position:28.571% 33.333%!important}.im.s6852{background-position:42.857% 33.333%!important}.im.s6853{background-position:57.143% 33.333%!important}.im.s6854{background-position:71.429% 33.333%!important}.im.s6855{background-position:85.714% 33.333%!important}.im.s6856{background-position:100.000% 33.333%!important}.im.s6857{background-position:0.000% 66.667%!important}.im.s6870{background-position:14.286% 66.667%!important}.im.s6871{background-position:28.571% 66.667%!important}.im.s61012{background-position:42.857% 66.667%!important}.im.s61013{background-position:57.143% 66.667%!important}.im.s115{background-position:71.429% 66.667%!important}.im.s3007{background-position:85.714% 66.667%!important}.im.snexus{background-position:100.000% 66.667%!important}.im.sduo{background-position:0.000% 100.000%!important}.im.smirage{background-position:14.286% 100.000%!important}
.ti{display:inline-block;flex:none;width:20px;height:20px;margin:0 5px 0 0;vertical-align:-4px}.nil.ti,.ti:not([class*=im]){display:none}
.rg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;padding:2px 0 4px}.rt{display:grid;grid-template:19px 19px/34px 1fr;column-gap:10px;align-items:center;padding:7px 8px;border-radius:12px;text-align:left;color:var(--ink);background:var(--seg);transition:background-color .2s}.rt:hover{background:var(--line)}.rt.on{background:var(--line);box-shadow:inset 0 0 0 2px var(--nob)}.rt{grid-template-columns:34px 1fr auto}.rt>.im{grid-row:1/3;width:34px;height:34px}.rt>.im.ti{grid-column:3;grid-row:1/3;width:26px;height:26px;margin:0}.rt b{font:700 15px/19px F2;white-space:nowrap}.rt b,.rt small{grid-column:2}.rt b{grid-row:1}.rt small{grid-row:2;font:500 14px/19px F2;color:var(--muted);white-space:nowrap}
.eo .eh{display:flex;align-items:center;padding:9px 10px 5px;font:600 14px/20px F2}.eo .eh em{margin-left:auto;font-style:normal;color:var(--muted)}
.tw{display:flex;align-items:center;gap:7px;padding-right:8px;border-radius:9px;transition:background-color .2s}.tw:hover{background:var(--seg)}.eo .tw:hover{background:var(--line)}.tw .td,.tw .td:hover{flex:1;width:auto;min-width:0;background:none!important}.tw>.im{width:22px;height:22px;flex:none}.tw.yes>.im{opacity:.4}.tw>small{margin-left:auto;font:600 13px/18px F2;color:var(--muted);white-space:nowrap}
.bsr{flex:none;display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:4px;padding:8px 12px 10px;border-top:1px solid var(--line)}.bsr button{display:flex;flex-direction:column;align-items:center;gap:2px;padding:6px 0 5px;border-radius:10px;color:var(--ink);transition:background-color .2s}.bsr button:hover{background:var(--seg)}.bsr .on,.bsr .on:hover{background:var(--sel2);color:var(--seli)}.bsr .im{width:32px;height:32px}.bsr b{font:600 13.5px/17px F2;white-space:nowrap}
.pf2 .bar2 .ffo{display:flex;align-items:center;gap:5px;margin-left:auto;font:700 15px/34px F2!important;color:#e4e793!important}.pf2 .bar2 .ffo+em{margin-left:12px}
.vl{position:absolute;inset:0;z-index:15;background:rgba(10,14,26,.5)}
.cal{--pap:#f7f2e6;--pa2:#e6dfcd;--lin:#ddd4bf;position:absolute;z-index:16;left:70px;top:44px;width:1300px;height:816px;display:grid;grid-template:1fr/1fr 366px;overflow:hidden;background:var(--pap);color:var(--ink);border-radius:18px;box-shadow:0 30px 70px rgba(6,9,20,.6);animation:up .2s both}
.R.dk:not(:has(#nt:checked)) .cal,.R.lt:has(#nt:checked) .cal{--pap:#23272c;--pa2:#1a1d21;--lin:#3a4046}.cal .er:hover,.cal .x{background:var(--pa2)}.cal .x:hover{background:var(--lin)}
.cal .dn{position:sticky;top:122px;z-index:3;margin:0 -14px;display:grid;grid-template-columns:repeat(7,1fr);padding:0 14px;background:var(--pap);border-bottom:1px solid var(--lin);font:600 14px/34px F2;color:var(--muted)}.cal .dn i{padding-left:10px;font-style:normal}
.cal .dh{flex:none;display:flex;align-items:center;justify-content:space-between;padding:14px 14px 8px 20px;font:900 22px/42px F1}.cal .x{width:42px;height:42px;border-radius:11px;color:var(--ink);font:700 22px/42px F2;transition:background-color .2s}
.wks{overflow-y:auto;padding:0 14px 20px;scrollbar-width:none;position:relative}.wks::-webkit-scrollbar{display:none}.wks h4{position:sticky;top:0;z-index:3;margin:0 -14px;height:122px;display:flex;align-items:flex-end;background:var(--c) no-repeat;background-size:auto 236px}.wks h4:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,var(--c) 43%,transparent 70%)}.wks h4 span{font:inherit}.wks h4>span{position:relative;padding:0 24px 14px;font:900 32px/36px F1;color:#fff;text-shadow:0 2px 0 rgba(20,24,34,.35)}.ma0{--c:#2d6470;background-image:MA0!important;background-position:100% 34%!important}.ma1{--c:#1d7f88;background-image:MA1!important;background-position:100% 52%!important}.ma2{--c:#7768c4;background-image:MA2!important;background-position:100% 12%!important}.R.dk:not(:has(#nt:checked)) .wks h4,.R.lt:has(#nt:checked) .wks h4{filter:brightness(.82)}
.wk{position:relative;display:grid;grid-template-columns:repeat(7,1fr);grid-auto-rows:31px;row-gap:4px;min-height:86px;padding-bottom:12px;border-top:1px solid var(--lin)}.wk .d{grid-row:1;padding:4px 0 0 10px;font:700 15px/22px F2}.wk .d.p{color:var(--muted);opacity:.6}.wk .d.t{justify-self:start;margin:3px 0 0 4px;min-width:26px;padding:0 7px;height:24px;border-radius:8px;background:#2a2a2a;color:#e4e793;font:800 14px/24px F1;text-align:center}.dk .wk .d.t{background:#e4e793;color:#2a2a2a}
.wk .elk{position:absolute;inset:0}.wk .br:has(.elk){position:relative;transition:filter .2s}.wk .br:has(.elk):hover{filter:brightness(.94)}.wk .elk:focus-visible{outline:2.5px solid #4a8fd0;outline-offset:-3px;border-radius:8px}.wk .br{display:flex;align-items:center;gap:7px;height:31px;margin:0 3px;padding:0 11px 0 5px;border-radius:8px;overflow:hidden;color:#22262a;white-space:nowrap}.wk .br b{font:700 14.5px/31px F2}.wk .br small{margin-left:4px;font:500 14px/31px F2}.wk .br em{margin-left:auto;font:600 13.5px/31px F2;font-style:normal;opacity:.75}.wk .br .im{flex:none;width:23px;height:23px}.wk .k9{background:#26302f;color:#fff}.wk .br.nl{margin-left:-14px;padding-left:19px;border-radius:0 8px 8px 0}.wk .br.nr{margin-right:-14px;border-radius:8px 0 0 8px}.wk .br.nl.nr{border-radius:0}
.wk .k0{background:#bcd8ef}.wk .k1{background:#cfe3a6}.wk .k2{background:#efc3c1}.wk .k3{background:#e8d49b}.wk .k5{background:#a5d8d3}.wk .fd{-webkit-mask:linear-gradient(90deg,#000 70%,transparent);mask:linear-gradient(90deg,#000 70%,transparent)}.wk .br small{display:flex;align-items:center}.wk .br .ti{width:21px;height:21px;margin-right:5px}.wk .br .t2{margin-left:12px}.wk .k8{padding-right:4px}.wk .k8 b{padding-left:0!important}
.wk .k4{background:#d3c6ea}
.nx{border-left:1px solid var(--lin);overflow:hidden;display:flex;flex-direction:column}.nx .in{overflow-y:auto;flex:1;padding:8px 10px 14px;scrollbar-width:thin;scrollbar-color:var(--line) transparent}.nx .er{height:auto;grid-template:21px auto/40px 1fr auto;padding:9px 10px}.nx .er small{white-space:normal;grid-column:2/4;align-self:start}.nx .er .r2{grid-column:3;grid-row:2;text-align:right}.nx .er{grid-template:21px auto auto/40px 1fr auto}.nx .er small{grid-column:2}.nx .er .r3{display:grid;gap:3px;margin-top:3px;grid-column:2/4;grid-row:3;color:var(--ink)}.nx .er>.im{align-self:start}.er.o1 b{grid-row:1/3;grid-column:2}
.er.o1 b{align-self:center}.er.o1 em{align-self:end}
.wk .k8{background:none!important;color:var(--ink);box-shadow:inset 0 0 0 2px var(--lin)}.wk .k8 b{padding-left:7px}.R.dk:not(:has(#nt:checked)) .wk .k8,.R.lt:has(#nt:checked) .wk .k8{filter:none}
.R.dk:not(:has(#nt:checked)) .br,.R.lt:has(#nt:checked) .wk .br{filter:brightness(.86)}
"""
CALI = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3.500" y="5" width="17" height="15.500" rx="3"/><path d="M3.500 10h17M8 2.800v4M16 2.800v4"/></svg>'
ROW = '<i class="{{r.im}}">{{r.t}}</i><b>{{r.n}}<u>{{r.c}}</u></b><em>{{r.d}}</em><small><i class="{{r.ti}}"></i>{{r.s}}</small><small class="r2">{{r.w}}</small>'
# the row of bosses under the list puts that boss's setup on the home card, next to the open panel
TICK = ('<div class="{{t.tw}}"><button class="{{t.cls}}" onClick="{{t.go}}"><i class="bx"></i><b>{{t.n}}</b></button><small>{{t.w}}</small>'
        '<sc-for list="{{t.pays}}" as="p"><i class="im {{p}}"></i></sc-for></div>')


def panel():
    return ('<sc-if value="{{pev}}"><section class="evp" aria-label="Events and to do"><div class="hd"><sc-for list="{{tabs}}" as="q"><button class="{{q.cls}}" onClick="{{q.go}}">{{q.n}}</button></sc-for>'
            f'<button class="clb" onClick="{{{{calGo}}}}">{CALI}Calendar</button></div>'
            '<sc-if value="{{tabR}}"><div class="tdl"><div class="rg"><sc-for list="{{tiles}}" as="r"><button class="{{r.cls}}" onClick="{{r.go}}" aria-expanded="{{r.on}}" title="{{r.w}}"><i class="{{r.im}}"></i><b>{{r.n}}</b><small>{{r.d}}</small></button></sc-for></div>'
            f'<sc-for list="{{{{evo}}}}" as="r"><div class="eo"><div class="eh"><i class="{{{{r.ti}}}}"></i>{{{{r.s}}}}<em>{{{{r.w}}}}</em></div><sc-for list="{{{{r.rows}}}}" as="t">{TICK}</sc-for>' + links.event_links('r', 'Event page') + '</div></sc-for>'
            '<!--STAM-->' f'<sc-for list="{{{{groups}}}}" as="g"><h5><b>{{{{g.n}}}}</b>{{{{g.w}}}}</h5><sc-for list="{{{{g.rows}}}}" as="t">{TICK}</sc-for></sc-for></div></sc-if>'
            f'<sc-if value="{{{{tabU}}}}"><div class="tdl"><sc-for list="{{{{coming}}}}" as="g"><h5><b>{{{{g.n}}}}</b></h5><sc-for list="{{{{g.rows}}}}" as="r"><div class="{{{{r.cls}}}}">{ROW}</div></sc-for></sc-for></div></sc-if><sc-if value="{{{{tabR}}}}"><div class="bsr" aria-label="Boss setups"><sc-for list="{{{{bosses}}}}" as="q"><button class="{{{{q.cls}}}}" onClick="{{{{q.go}}}}" title="{{{{q.t}}}}"><i class="{{{{q.im}}}}"></i><b>{{{{q.n}}}}</b></button></sc-for></div></sc-if></section></sc-if>'
            '<sc-if value="{{calOn}}"><div class="vl" onClick="{{shut}}"></div><section class="cal" aria-label="Calendar">'
            '<div class="wks"><sc-for list="{{months}}" as="m"><div class="mo"><h4 class="{{m.cls}}"><span>{{m.n}}</span></h4><div class="dn"><i>Mon</i><i>Tue</i><i>Wed</i><i>Thu</i><i>Fri</i><i>Sat</i><i>Sun</i></div><sc-for list="{{m.weeks}}" as="w"><div class="wk" data-w="{{w.k}}"><sc-for list="{{w.days}}" as="d"><span class="{{d.cls}}" style="{{d.st}}">{{d.n}}</span></sc-for>'
            '<sc-for list="{{w.bars}}" as="b"><div class="{{b.cls}}" style="{{b.st}}" title="{{b.tt}}"><i class="{{b.im}}">{{b.t}}</i><b>{{b.n}}</b><small><i class="{{b.ti}}"></i>{{b.s}}<i class="{{b.t2}}"></i>{{b.s2}}</small><em>{{b.d}}</em>' + links.event_links('b', '', 'class="elk"') + '</div></sc-for></div></sc-for></div></sc-for></div>'
            f'<div class="nx"><div class="dh"><span>Coming up</span><button class="x" onClick="{{{{shut}}}}" aria-label="Close">×</button></div><div class="in"><sc-for list="{{{{path}}}}" as="r"><button class="{{{{r.cls}}}}" onClick="{{{{r.go}}}}">{ROW}<sc-if value="{{{{r.hx}}}}"><small class="r3"><sc-for list="{{{{r.xs}}}}" as="x"><span><i class="{{{{x.im}}}}"></i>{{{{x.n}}}}</span></sc-for></small></sc-if></button></sc-for></div></div></section></sc-if>')


# Server days: [first, every, how many, length]. The last ones in the tables: hunt 33, Bingo 11, Scratch 11, Puzzle 13, pass until the last rank opens
JS = links.EVJS + r"""
const REP = @REP;
// one line at most: what to aim for, or what to save up. No line = just join in. The top prize of each hunt is in gran_hunt_weekly.csv; Bingo is the only repeat event that asks for something you can save (PL096)
const HTOP = [@HTOP], TIPS = { i3000: ['Save 80 Destiny Fruit', '115'] }, TI = k => k ? 'im cs ti s' + k : 'nil';
// the level you need by then, on the day the planner gets there (notes/gate_calendar.md): an estimate
const LVS = [@LVS];
const ERAS = [['Loong Haven', 'ki3', 47, 'Champion', 100, [['mirage', 'Split Mirage'], ['nexus', 'Nexus Tournament']]], ['Aethyris', 'ki4', 114, 'Master', 130, [['duo', '2v2 Tournament']]], ['Harpadia', 'ki5', 215, 'Paragon', 160], ['Ignis', 'ki6', 316, 'Saint', 190], ['Aeperis', 'ki7', 417, 'Ethereal I', 220]];
const SHD = d => new Date(d * DAYMS).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
const CALX = (v, c0) => { const a = SDAY(v) - 1, ev = [], big = [];
  for (const [n, im, k, f, ev_, c, len] of REP) for (let i = 0; i < c; i++) ev.push({ n, im: 'im ' + im, k, tip: im === 'i17' ? HTOP[i][0] : (TIPS[im] || [''])[0], ti: TI(im === 'i17' ? HTOP[i][1] : (TIPS[im] || [])[1]), a: a + f + i * ev_, b: a + f + i * ev_ + len - 1 });
  ev.push({ n: 'Starfrost Fete', im: 'im i3006', k: 0, tip: '', ti: TI(''), a: D0 / DAYMS, b: D0 / DAYMS + 20 }, { n: 'Witching Hours', im: 'im i261', k: 2, tip: '', a: a + 12, b: a + 46, season: 1 }, { n: 'Crossed Paths', im: 'im i262', k: 2, tip: 'New season', a: a + 47, b: a + 113, season: 1 },
    // the tables give Whaleback no closing day; its season goal counts until Witching Hours ends
    { n: 'Whaleback', im: 'im pi whl_', k: 5, tip: 'Needs Expert III, level 100', ti: TI('r4'), a: a + 26, b: a + 46 });
  ERAS.forEach(([n, im, d, r, l, x], i) => { const c = D.isl[i + 3].cls[c0]; big.push({ n, im: 'im pi ' + im, a: a + d, s: 'Needs ' + r + ', level ' + l, ti: TI('r' + (i + 5)), c, t2: 'im ti t2 kem ke' + (i + 3) + c0, xs: [{ im: 'im ti kem ke' + (i + 3) + c0, n: c }, ...(x || []).map(([k, t]) => ({ im: TI(k), n: t }))] }); });
  return { ev, big, lv: LVS.map(([d, l, t]) => ({ n: 'Level ' + l, a: a + d, tip: t, im: 'im cs sr' + (l < 50 ? 3 : l <= 60 ? 3 : l <= 100 ? 4 : l <= 130 ? 5 : l <= 160 ? 6 : l <= 190 ? 7 : 8) })) }; };
const RNG = e => e.a === e.b ? SHD(e.a) : SHD(e.a) + ' – ' + SHD(e.b), MON = (d, y) => new Date(d * DAYMS).toLocaleDateString('en-GB', { month: 'long', ...(y ? { year: 'numeric' } : {}), timeZone: 'UTC' }), INN = n => n <= 0 ? 'today' : n === 1 ? 'tomorrow' : 'in ' + n + ' days', LEFTD = n => n === 1 ? 'Last day' : n + ' days left';
const WEEKS = C => { const w0 = TODAY_ - (TODAY_ + 3) % 7, end = Math.max(...C.big.map(b => b.a)), out = [], seen = {};
  for (let w = w0; w <= end; w += 7) {
    // every kind keeps its own line, so an event that starts again stays on the same row; empty lines close up
    const inW = [...C.big.map(b => ({ ...b, k: 9, b: b.a - w0 - 7 * Math.floor((b.a - w0) / 7) > 3 ? w0 + 7 * Math.floor((b.a - w0) / 7) + 13 : w0 + 7 * Math.floor((b.a - w0) / 7) + 6, tip: b.s, op: true })).filter(e => e.b >= w && e.a < w + 7), ...C.lv.filter(e => e.a >= w && e.a < w + 7).map(e => ({ ...e, k: 8, b: e.a, lv: true })), ...C.ev.filter(e => e.b >= w && e.a < w + 7)], ord = [9, 5, 8, 2, 0, 3, 1, 4].filter(k => inW.some(e => e.k === k));
    const bars = inW.map(e => { const p = Math.max(0, e.a - w), q = Math.min(6, e.b - w), wide = q - p >= 3 && !e.lv, id = e.n + e.a, tip = wide && !seen[id] && (e.op || e.b >= TODAY_); if (tip) seen[id] = 1; return { ...EVPG(e.im, !e.op && !e.lv && e.a <= TODAY_ && e.b >= TODAY_), im: e.im, t: '', n: e.n, ti: tip ? e.ti || 'nil' : 'nil', t2: tip && e.t2 ? e.t2 : 'nil', s2: tip && e.c ? e.c : '', s: tip ? e.a <= TODAY_ ? e.tip.replace(/^Save/, 'Use') : e.tip : '', d: tip && !e.op ? RNG(e) : '', tt: e.lv ? 'Around ' + SHD(e.a) + ', ' + e.tip : e.op ? e.n + ' opens on ' + SHD(e.a) : e.n + ', ' + RNG(e), cls: 'br k' + e.k + (e.a < w ? ' nl' : '') + (e.b > w + 6 ? ' nr' : '') + (e.op && e.b <= w + 6 ? ' fd' : ''), st: `grid-column:${p + 1}/${q + 2};grid-row:${ord.indexOf(e.k) + 2}` }; });
    const days = [...Array(7).keys()].map(i => { const d = w + i, x = new Date(d * DAYMS).getUTCDate(); return { n: x === 1 && i ? SHD(d) : x, cls: 'd' + (d < TODAY_ ? ' p' : d === TODAY_ ? ' t' : ''), st: `grid-column:${i + 1}` }; });
    const m = MON(Math.max(w, w === w0 ? TODAY_ : w), true), l = out[out.length - 1]; (l && l.n === m ? l : (out.push({ n: m, cls: 'mh ' + (C.big.some(b => b.n === 'Loong Haven' && MON(b.a, true) === m) ? 'ma1' : MON(D0 / DAYMS, true) === m ? 'ma0' : 'ma2'), weeks: [] }), out[out.length - 1])).weeks.push({ k: String(w), days, bars }); }
  return out; };
"""
def repeats():
    """[name, icon, lane, first server day, every, how often, days] out of the tables; the pass runs until the last rank opens"""
    import sqlite3, released
    c = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True); o = []
    for kind, name, icon, lane in (('ActivePay', 'Grand Treasure Hunt', 'i17', 1), ('BingoActivity', 'Lucky Bingo', 'i3000', 4), ('ScratchCard', 'Lucky Scratch', 'i3002', 4), ('Puzzle', 'Puzzle Game', 'i74003', 4)):
        R = c.execute('select DaysSinceServerStart, Duration from TbActivityInfo where ActivityType=? order by DaysSinceServerStart', (kind,)).fetchall()
        every = R[1][0] - R[0][0]; assert all(b[0] - a[0] == every and a[1] == b[1] for a, b in zip(R, R[1:])), (kind, 'no longer comes at a fixed interval')
        o.append([name, icon, lane, R[0][0] + 1, every, len(R), round((R[0][1] + 1) / 24)])
    return o + [['Pilgrimage Pass', 'i58', 3, 1, 14, 30, 14]]
def tops():
    import csv, json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'gran_hunt_weekly.csv'); o = []
    ISL = {'Cinder': 'Cinder Ridge', 'Aqua': 'Aqualis', 'Loong': 'Loong Haven'}
    ids = {'Cinder': 6851, 'Aqua': 6852, 'Loong I': 6853, 'Loong II': 6854, 'Aethyris I': 6855, 'Aethyris II': 6856, 'Aethyris III': 6857, 'III': 6812, 'IV': 6813, 'V': 6814, 'Lucky Statue': 61012, 'Primal Gem': 61013}
    for r in list(csv.DictReader(open(f, encoding='utf-8-sig')))[:33]:
        c = r['L5_chest']
        if c.startswith('Mythic'): z = c.split(' - ')[1]; o.append([r['L5_kind'].replace('pick', 'Pick') + ' ' + ISL.get(z.split()[0], z.split()[0]) + ' relics', str(ids[z])])
        elif c.startswith('Class'): o.append([' '.join(c.split()[:2]) + ' skill shards', str(ids[c.split()[1]])])
        elif c.startswith('Special'): z = c.split()[-1]; o.append([' or '.join(x.strip() for x in r['L5_pick_list'].split(';')), {'I': '6870', 'II': '6871'}[z]])
        else: o.append([c, str(ids[c])])
    return json.dumps(o)[1:-1]
def levels():
    # rows of the rank table: day, rank. A promotion needs the level its last rank stops at: ten more each time. The first rank of an island is on the island's own row
    import json, os, re
    o, k = [], 0
    for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'notes', 'gate_calendar.md'), encoding='utf-8'):
        m = re.match(r'\| (\d+) \| ([A-Z][a-z]+ I+) \| \d+ \|', l)
        if m:
            k += 1
            if not m[2].endswith(' I') and k > 4: o.append([int(m[1]), k * 10, 'for ' + m[2]])
        m = re.match(r'\| (\d+) \| Free class choice', l)
        if m: o.append([int(m[1]), 100, 'gems and class change'])
    return json.dumps(sorted(o))[1:-1]
JS = JS.replace('@REP', __import__('json').dumps(repeats())).replace('@HTOP', tops()).replace('@LVS', levels())
CSS = CSS.replace('F1', kit.F1).replace('F2', kit.F2)
