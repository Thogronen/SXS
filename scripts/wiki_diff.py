"""Compare two wiki exports by stable id, field by field. Doubles as the player-facing change list.

  python scripts\\wiki_diff.py <old folder> <new folder> [--side public]

A folder holds public\\ and private\\ (data\\wiki, or data\\wiki\\versions\\<version>). Writes diff.md into the new folder.
Exit code 1 if something looks like our fault rather than the game's (see GATES), so a publish step can stop on it.
"""
import argparse, json, os, sys

SHRINK = 0.02       # GATES: a kind losing more than this share of its entries, a new broken link,
                    # names going blank, or source coverage dropping by more than this


def load(folder, side):
    out = []
    for name in ("meta", "entities", "edges"):
        with open(os.path.join(folder, side, name + ".json"), encoding="utf-8") as f:
            out.append(json.load(f))
    meta, entities, edges = out
    return meta, {e["key"]: e for e in entities}, edges


def edge_key(e):
    return (e["from"], e["rel"], e["to"], e.get("qty"), e.get("price"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--side", default="public", choices=("public", "private"))
    ap.add_argument("--limit", type=int, default=40)
    a = ap.parse_args()
    meta0, ent0, edge0 = load(a.old, a.side)
    meta1, ent1, edge1 = load(a.new, a.side)

    added, removed = sorted(set(ent1) - set(ent0)), sorted(set(ent0) - set(ent1))
    # A field one export never filled (effect text is only read for the current database) is not a change.
    skipped = {f for f in ("effect", "bonus") if any(f in e for e in ent0.values()) != any(f in e for e in ent1.values())}
    changed = {}
    for k in sorted(set(ent0) & set(ent1)):
        for field in sorted((set(ent0[k]) | set(ent1[k])) - skipped):
            if ent0[k].get(field) != ent1[k].get(field):
                changed.setdefault(field, []).append((k, ent0[k].get(field), ent1[k].get(field)))
    before, after = {edge_key(e) for e in edge0}, {edge_key(e) for e in edge1}

    def name(k, ent):
        return "%s (%s)" % (ent.get(k, {}).get("name") or "?", k)

    def kinds(ent):
        out = {}
        for e in ent.values():
            out.setdefault(e["kind"], []).append(e)
        return out

    gates, k0, k1 = [], kinds(ent0), kinds(ent1)
    for kind, was in sorted(k0.items()):
        now = k1.get(kind, [])
        if len(now) < len(was) * (1 - SHRINK):
            gates.append("%s shrank from %d to %d" % (kind, len(was), len(now)))
        had = lambda es: sum(bool(e.get("sources")) for e in es) / max(1, len(es))
        if had(now) < had(was) - SHRINK:
            gates.append("%s with a known source fell from %.0f%% to %.0f%%" % (kind, 100 * had(was), 100 * had(now)))
    blanked = [k for k, old, new in changed.get("name", []) if old and not new]
    if blanked:
        gates.append("%d names went blank" % len(blanked))
    broken = [e for e in after if e[0] not in ent1 or e[2] not in ent1]
    if broken:
        gates.append("%d broken links" % len(broken))

    lines = ["# Wiki changes, %s to %s (%s)" % (meta0["game_version"], meta1["game_version"], a.side), "",
             "Added %d, removed %d, fields changed on %d entries. Links: %d added, %d removed." % (
                 len(added), len(removed), len({k for rows in changed.values() for k, _, _ in rows}),
                 len(after - before), len(before - after))]
    if skipped:
        lines += ["", "Not compared, only one export has them: %s." % ", ".join(sorted(skipped))]
    lines += ["", "## Stop before publishing (%d)" % len(gates)] + ["- " + g for g in gates]
    for title, keys, ent in (("Added", added, ent1), ("Removed", removed, ent0)):
        lines += ["", "## %s (%d)" % (title, len(keys))]
        per = {}
        for k in keys:
            per.setdefault(ent[k]["kind"], []).append(k)
        for kind, ks in sorted(per.items()):
            lines.append("- %s %d: %s%s" % (kind, len(ks), ", ".join(name(k, ent) for k in ks[:a.limit]),
                                            ", ..." if len(ks) > a.limit else ""))
    for field, rows in sorted(changed.items()):
        lines += ["", "## Changed: %s (%d)" % (field, len(rows))]
        lines += ["- %s: %s -> %s" % (name(k, ent1), json.dumps(old, ensure_ascii=False), json.dumps(new, ensure_ascii=False))
                  for k, old, new in rows[:a.limit]]
    for title, keys, ent in (("Links added", after - before, ent1), ("Links removed", before - after, ent0)):
        keys = sorted(keys, key=str)
        lines += ["", "## %s (%d)" % (title, len(keys))]
        lines += ["- %s %s %s%s" % (name(e[0], ent), e[1].replace("_", " "), name(e[2], ent),
                                  "" if e[3] is None else " (%s)" % (e[3] if e[4] is None else "%s for %s" % (e[3], e[4])))
                  for e in keys[:a.limit]]

    path = os.path.join(a.new, "diff.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:5 + len(gates) + 3]))
    print("wrote", path)
    sys.exit(1 if gates else 0)


if __name__ == "__main__":
    main()
