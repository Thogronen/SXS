r"""Watch a capture while it is recorded and say who should win each arena vote fight. Reads files only.

  python scripts\royale_live.py            newest capture in captures\ (start the recording first)
"""
import glob, os, re, struct, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import sxs_decode as D
import live_tail as LT

EXE = os.path.join(ROOT, "sim_port", "rust", "target", "release", "royale.exe")
FIGHT = "PlayerBattleRoyaleFightCreateMsg"


LETTERS = {  # five rows each, drawn as coloured blocks
    "R": ("#### ", "#   #", "#### ", "#  # ", "#   #"), "E": ("#####", "#    ", "#### ", "#    ", "#####"),
    "D": ("#### ", "#   #", "#   #", "#   #", "#### "), "B": ("#### ", "#   #", "#### ", "#   #", "#### "),
    "L": ("#    ", "#    ", "#    ", "#    ", "#####"), "U": ("#   #", "#   #", "#   #", "#   #", " ### ")}
# the game's Blue camp is team 0 (the simulator's first group), Red is team 127 (TbGameSettings.BattleRoyaleSetting)
CAMPS = (("BLUE", "44", "94"), ("RED", "41", "91"))  # name, background, text colour
OFF = "\x1b[0m"


def banner(name, background):
    """The camp's name in large letters on a solid block of its colour."""
    blank = "\x1b[%sm%s%s" % (background, " " * 44, OFF)
    rows = [blank]
    for i in range(5):
        word = "  ".join(LETTERS[ch][i] for ch in name)
        line = "".join("\x1b[107m  " if c == "#" else "\x1b[%sm  " % background for c in word)
        width = 2 * len(word)
        left = (44 - width) // 2
        rows.append("\x1b[%sm%s%s\x1b[%sm%s%s" % (background, " " * left, line, background, " " * (44 - width - left), OFF))
    return "\n".join(rows + [blank])


def show(number, run):
    """The camp to vote for, large and in its colour, with the odds and line-ups under it."""
    sides = re.findall(r"wins\s+([\d.]+)%\s+\((.*)\)(?:\n\s*when it wins: (.*))?", run.stdout)
    os.system("cls" if os.name == "nt" else "clear")
    if len(sides) != 2:
        print("Round %s: could not simulate\n%s%s" % (number, run.stdout, run.stderr), flush=True)
        return
    odds = [float(s[0]) for s in sides]
    best = 0 if odds[0] >= odds[1] else 1
    name, background, colour = CAMPS[best]
    print(banner(name, background))
    print("\n  ROUND %s   \x1b[1;%sm%s %.0f%%%s%s\n" % (number, colour, name, odds[best], OFF,
          "   \x1b[30;103m CLOSE CALL \x1b[0m" if odds[best] < 60 else ""))
    for i, (camp, _, c) in enumerate(CAMPS):
        print("  \x1b[%sm%-4s %3.0f%%%s  %s" % (c, camp, odds[i], OFF, sides[i][1]))
        if sides[i][2]:
            print("             when it wins: %s" % sides[i][2].strip())
    buffs = re.search(r"round buffs: (.*?)(?:   \(|$)", run.stdout, re.M)
    if buffs:
        print("\n  buffs: %s" % buffs.group(1))
    for gap in re.findall(r"not simulated for .*", run.stdout):
        print("  \x1b[93m%s%s" % (gap, OFF))
    sys.stdout.flush()


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else max(glob.glob(os.path.join(ROOT, "captures", "*.pcapng")), key=os.path.getmtime)
    print("loading message definitions...", flush=True)
    D.SC = D.Schema()
    found = []

    def apply(self, t, kind, body):
        if len(body) > 2 and D.SC.ops.get(struct.unpack("<H", body[:2])[0]) == FIGHT:
            found.append(D.decode_record(bytes(body))[1])
    LT.Stream.apply = apply
    tail, done = LT.Tail(set()), set()
    print("watching", os.path.basename(path), "(Ctrl+C to stop)", flush=True)
    while True:
        tail.poll(path)
        new = [f for f in found if f["FightId"] not in done]
        for f in new:
            done.add(f["FightId"])
        if new:  # only the latest: an older one is already being fought
            f = new[-1]
            team = dict(f["FightMonsterInfo"])
            buffs = ",".join(map(str, f["BuffIds"]))
            args = [EXE, str(team[0]), str(team[127]), "500"] + (["--buffs", buffs] if buffs else [])
            show(f["Round"], subprocess.run(args, cwd=ROOT, capture_output=True, encoding="utf8", errors="replace"))
        time.sleep(1)


if __name__ == "__main__":
    main()
