r"""Decode coverage of layout.py over every component of every fight entity (exact consumption required).  python sim_port\rules\coverage_layout.py [off|unique|all] -> out\layout_coverage.md   (LAYOUT_GUESS env, set before import)"""
import os as _o
_o.environ["LAYOUT_GUESS"] = (__import__("sys").argv[1] if len(__import__("sys").argv) > 1 else "unique")
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import graph as g, layout as LY
ok = bad = 0; fails = collections.Counter()
for e, cs in g.ENT.items():
    for c, v in cs.items():
        if not (isinstance(v, dict) and "_raw" in v): continue
        try: LY.decode(e, c); ok += 1
        except Exception as x: bad += 1; m = str(x); fails[(c, (m.split("): ")[0] if m.startswith("@") else m)[:110])] += 1
L = ["# layout.py decode coverage", "", "mode %s: components decoded exactly: %d of %d (%.1f%%) [components stored as raw blobs]" % (LY.GUESS_MODE, ok, ok + bad, 100.0 * ok / (ok + bad)), "",
     "Opcodes not in the decompiled client, resolved by field count + clean decode (%d): " % len(LY.GUESSES) + ", ".join("%d -> %s" % (k, v[0]) + ("" if len(v[1]) == 1 else " (of %d)" % len(v[1])) for k, v in sorted(LY.GUESSES.items())), "",
     "| component | failure | count |", "|---|---|---|"] + ["| %s | %s | %d |" % (c, m, n) for (c, m), n in fails.most_common(25)]
open(os.path.join(HERE, "out", "layout_coverage_%s.md" % LY.GUESS_MODE), "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L[:6]))
