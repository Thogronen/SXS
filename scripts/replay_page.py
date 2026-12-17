"""Watchable replay of grid_sim's Battle Test fights -> notes\\battle_replay.html. Read-only.

  python scripts\\replay_page.py [--order 10036,10031,10072,10028] [--rounds 6] [--seed 1000]

grid_sim is only imported; its log and resolve are wrapped to record what happens.
"""
import argparse, json, random
import battle_sim as bs
import companions
import grid_sim as gs


def record(stage, rounds, order, seed):
    units, frames, pending = [], [], {}

    real_player, real_monsters, real_resolve = gs.player, gs.monsters, gs.resolve

    def player(*a):
        u = real_player(*a)
        u.name = "You"
        units.append(u)
        return u

    def monsters(stage_id):
        out = real_monsters(stage_id)
        names = [m.name for m in out]
        for m in out:
            m.kind = m.name
        for i, m in enumerate(out):
            if names.count(m.name) > 1:
                m.name = "%s %d" % (m.name, names[:i].count(m.name) + 1)
        units.extend(out)
        return out

    def resolve(g, s, pos, cell, all_units, rng):
        areas = gs.aim(g, s, pos, cell)[2]          # pure: same areas resolve() is about to use
        pending["cells"] = sorted(set().union(*areas)) if areas else []
        res = real_resolve(g, s, pos, cell, all_units, rng)
        pending["hit"] = [units.index(o) for o, _, _ in res]
        return res

    class Log(list):
        def append(self, line):
            if line.startswith("    ="):            # your damage total for the turn
                if frames:
                    frames[-1]["total"] = line.strip()[2:]
                return
            who = next((i for i, u in enumerate(units) if line.strip().startswith(u.name + " (turn")), None)
            frames.append(dict(who=who, text=" ".join(line.split()), pos=[list(u.pos) for u in units],
                               face=[list(u.face) for u in units], cells=pending.pop("cells", []),
                               hit=pending.pop("hit", [])))

    gs.player, gs.monsters, gs.resolve = player, monsters, resolve
    try:
        gs.fight(stage, rounds, order, False, random.Random(seed), Log())
    finally:
        gs.player, gs.monsters, gs.resolve = real_player, real_monsters, real_resolve
    frames[0]["text"], frames[0]["who"] = "Start positions", None
    return dict(units=[dict(name=u.name, kind=getattr(u, "kind", u.name), side=u.side, cells=u.offsets, move=u.move) for u in units], frames=frames)


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Battle replay</title>
<style>
body{margin:0 auto;padding:12px;max-width:520px;background:#14171c;color:#e8eaee;font:15px/1.4 system-ui,sans-serif}
select,button{font:inherit;color:inherit;background:#252a33;border:0;border-radius:8px;padding:9px 12px}
select{width:100%}
.bar{display:flex;gap:8px;margin:8px 0}.bar button{flex:1}
#board{position:relative;width:100%;background:#0d0f13;border-radius:8px;overflow:hidden}
.c,.u{position:absolute;box-sizing:border-box}
.c{background:#20252d;border:1px solid #0d0f13}
.c.a{background:#a5621f}
.u{display:flex;align-items:center;justify-content:center;border-radius:8px;border:2px solid transparent;font-weight:700;background:#b0454f;transition:left .45s,top .45s}
.u.me{background:#3b7ddd}.u.now{border-color:#fff}.u.hit{background:#f08a4b}
.u i{position:absolute;width:6px;height:6px;border-radius:3px;background:#fff}
#text{min-height:4.3em;margin:8px 0}#total,#key,#order{color:#9aa3b2;font-size:13px}
</style></head><body>
<select id="stage"></select>
<div id="order"></div>
<div class="bar"><button id="back">Back</button><button id="play">Play</button><button id="next">Next</button></div>
<div id="board"></div>
<div id="text"></div><div id="total"></div>
<div id="key"></div>
<script>
const D = /*DATA*/null;
const $ = id => document.getElementById(id);
let s = 0, f = 0, timer = null, box, els = [], tiles = {};
D.stages.forEach((st, i) => $("stage").add(new Option(st.label, i)));
$("order").textContent = "Your skill slots, top first: " + D.order.join(", ");

function place(el, x, y, w, h) {
  el.style.left = (x - box.x0) / box.w * 100 + "%";
  el.style.top = (box.y1 - y - h + 1) / box.h * 100 + "%";
  el.style.width = w / box.w * 100 + "%";
  el.style.height = h / box.h * 100 + "%";
}
function build() {
  const st = D.stages[s], pts = [];
  st.frames.forEach(fr => {
    fr.cells.forEach(c => pts.push(c));
    fr.pos.forEach((p, i) => st.units[i].cells.forEach(o => pts.push([p[0] + o[0], p[1] + o[1]])));
  });
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  box = {x0: Math.min(...xs) - 1, x1: Math.max(...xs) + 1, y0: Math.min(...ys) - 1, y1: Math.max(...ys) + 1};
  box.w = box.x1 - box.x0 + 1; box.h = box.y1 - box.y0 + 1;
  const b = $("board");
  b.style.aspectRatio = box.w + "/" + box.h;
  b.textContent = ""; tiles = {}; els = [];
  D.ground.forEach(([x, y]) => {
    if (x < box.x0 || x > box.x1 || y < box.y0 || y > box.y1) return;
    const c = document.createElement("div");
    c.className = "c"; place(c, x, y, 1, 1); b.append(c); tiles[x + "," + y] = c;
  });
  const kinds = [...new Set(st.units.filter(u => u.side).map(u => u.kind))];
  st.units.forEach(u => {
    const e = document.createElement("div");
    e.label = u.side ? String(kinds.indexOf(u.kind) + 1) : "You";
    b.append(e); els.push(e);
  });
  $("key").textContent = "Blue is you. " + kinds.map((k, i) => (i + 1) + " = " + k + " (x" + st.units.filter(u => u.kind === k).length + ")").join(", ") +
    ". Orange squares show where a skill lands. The white dot is the way a unit faces.";
}
function draw() {
  const st = D.stages[s], fr = st.frames[f];
  Object.values(tiles).forEach(c => c.classList.remove("a"));
  fr.cells.forEach(([x, y]) => tiles[x + "," + y]?.classList.add("a"));
  st.units.forEach((u, i) => {
    const e = els[i], xs = u.cells.map(o => o[0]), ys = u.cells.map(o => o[1]);
    const x = Math.min(...xs), y = Math.min(...ys), w = Math.max(...xs) - x + 1, h = Math.max(...ys) - y + 1;
    place(e, fr.pos[i][0] + x, fr.pos[i][1] + y, w, h);
    e.className = "u" + (u.side ? "" : " me") + (fr.who === i ? " now" : "") + (fr.hit.includes(i) ? " hit" : "");
    const [dx, dy] = fr.face[i];
    e.textContent = e.label;
    const dot = document.createElement("i");
    dot.style.left = "calc(" + (50 + dx * 50) + "% - " + (3 + dx * 4) + "px)";
    dot.style.top = "calc(" + (50 - dy * 50) + "% - " + (3 - dy * 4) + "px)";
    e.append(dot);
  });
  $("text").textContent = (f + 1) + " / " + st.frames.length + "  " + fr.text;
  $("total").textContent = fr.total ? "Your damage: " + fr.total : "";
}
function stop() { clearInterval(timer); timer = null; $("play").textContent = "Play"; }
function step(d) { f = Math.max(0, Math.min(D.stages[s].frames.length - 1, f + d)); draw(); }
$("stage").onchange = e => { stop(); s = +e.target.value; f = 0; build(); draw(); };
$("back").onclick = () => { stop(); step(-1); };
$("next").onclick = () => { stop(); step(1); };
$("play").onclick = () => {
  if (timer) return stop();
  if (f === D.stages[s].frames.length - 1) f = -1;
  $("play").textContent = "Pause";
  step(1);
  timer = setInterval(() => f === D.stages[s].frames.length - 1 ? stop() : step(1), 1400);
};
$("stage").value = s = D.stages.length - 1;
build(); draw();
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--order", help="your skill ids in slot order, top to bottom")
    ap.add_argument("--rounds", type=int, default=6)
    ap.add_argument("--seed", type=int, default=1000)
    a = ap.parse_args()
    bs.use_companions(companions.load(None))
    order = [int(x) for x in a.order.split(",")] if a.order else gs.ORDER
    names = [bs.q("select name from items where id=?", i)[0][0] for i in order]
    stages = []
    for sid, label in bs.q("select Id, Name_en from TbDamageTestStageMonsterInfo order by Id"):
        stages.append(dict(record(sid, a.rounds, order, a.seed), label=label))
    data = dict(order=names, ground=sorted(gs.GROUND), stages=stages)
    out = bs.ROOT + "/notes/battle_replay.html"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(PAGE.replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/")))
    print(out, {s["label"]: len(s["frames"]) for s in stages}, names)


if __name__ == "__main__":
    main()
