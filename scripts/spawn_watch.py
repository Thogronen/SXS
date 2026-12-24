r"""Tell the user when a rare gather node appears, and where. Records and reads only.

  python scripts\spawn_watch.py --want potato,blue   only these (any part of a name), not just the rare ones
  python scripts\spawn_watch.py                      record the game's traffic on this PC and watch it
  python scripts\spawn_watch.py captures\file.pcap   report on a saved capture, once

The phone or tablet must send its traffic through this PC (Tailscale exit node), and this must be running
BEFORE the game is opened so the whole-map list is seen. Never sends anything to the game.
"Rare" = respawn interval of at least --min-respawn seconds in TbMapAreaInfo.
"""
import argparse, collections, datetime, json, os, re, sqlite3, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import sxs_decode as D
import map_scan as M
import places as P
import spawn_page
from live_tail import Tail

DUMPCAP = r"C:\Program Files\Wireshark\dumpcap.exe"


def rare_classes(min_respawn):
    """{node class: shortest respawn interval} for nodes that never come back faster than min_respawn."""
    db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
    ents = {g: json.loads(e or "[]") for g, e in db.execute('select "Group", Entitys from TbMapEntityGroupInfo')}
    best = {}
    for groups, times in db.execute("select RefreshGroups, RefreshIntervals from TbMapAreaInfo"):
        for g, secs in zip(json.loads(groups or "[]"), json.loads(times or "[]")):
            for c in ents.get(g, []):
                if 8000 <= c < 8100:
                    best[c] = min(secs, best.get(c, secs))
    return {c: s for c, s in best.items() if s >= min_respawn}


def message_types():
    """Message numbers to names, from the one file that lists them (S.load_names reads every game file: minutes)."""
    text = open(os.path.join(ROOT, "decompiled", "src_Console", "Common", "MsgType.cs"), encoding="utf8").read()
    return {int(n): name for name, n in re.findall(r"(\w+) = (\d+),", text)}


def toast(title, text):
    """Windows notification with sound. Only node names and tile numbers go in."""
    q = lambda s: s.replace("'", "''").replace("&", "and").replace("<", "").replace(">", "")
    script = (
        "[void][Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime];"
        "[void][Windows.Data.Xml.Dom.XmlDocument,Windows.Data.Xml.Dom,ContentType=WindowsRuntime];"
        "$x=[Windows.Data.Xml.Dom.XmlDocument]::new();"
        "$x.LoadXml('<toast><visual><binding template=\"ToastGeneric\"><text>%s</text><text>%s</text></binding></visual></toast>');"
        "$id='{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe';"
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id).Show("
        "[Windows.UI.Notifications.ToastNotification]::new($x))" % (q(title), q(text)))
    subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, timeout=30)


class Watch:
    def __init__(self, rare, name, notify, want=()):
        self.rare, self.name, self.notify, self.seen, self.first = rare, name, notify, {}, True
        self.want, self.map = [w.strip().lower() for w in want if w.strip()], None
        self.since = {}
        self.listed = False

    def label(self, cls, tile):
        area, part = P.where(self.map, tile)
        what = self.name.get(cls, "node %d" % cls).replace(" node", "")
        return "%s - %s, %s" % (what, area, part) if part else "%s at (%d,%d)" % (what, *tile)

    def publish(self, present, whole):
        """State for the private page: every gather node, with when it appeared if seen while watching."""
        clock = datetime.datetime.now().strftime("%H:%M")
        first = not self.since
        self.since = {k: self.since.get(k, "" if first else clock) for k in present.items()}
        nodes = []
        for key, (cls, tile) in present.items():
            area, part = P.where(self.map, tile)
            nodes.append({"what": self.name.get(cls, "node %d" % cls).replace(" node", ""), "area": area, "part": part,
                          "rare": cls in self.rare, "since": self.since[(key, (cls, tile))], "x": tile[0], "y": tile[1]})
        spawn_page.state.update(nodes=nodes, whole=whole, checked=clock, map=self.map,
                                island=P.strings().get("Mainland_%s" % self.map, "This map"))

    def update(self, present, whole):
        if self.want:
            now = {i: v for i, v in present.items() if any(w in self.name.get(v[0], "").lower() for w in self.want)}
        else:
            now = {i: v for i, v in present.items() if v[0] in self.rare}
        if not present:
            return
        island = P.map_of({c for c, _ in present.values()})
        if island != self.map or (whole and not self.listed):   # the list arriving is not a spawn
            self.first, self.since = True, {}
        self.map, self.listed = island, whole
        self.publish(present, whole)
        clock = datetime.datetime.now().strftime("%H:%M:%S")
        new = [v for i, v in now.items() if self.seen.get(i) != v]
        if self.first:
            print("%s  on the map now (%s):" % (clock, "whole-map list" if whole else
                  "PARTIAL: restart the game with this running to get the whole map"))
            for line, n in sorted(collections.Counter(self.label(*v) for v in now.values()).items()):
                print("    " + line + (" (x%d)" % n if n > 1 else ""))
            if self.notify:
                toast("Watching", "%d watched nodes on the map now" % len(now))
        else:
            for i, v in self.seen.items():
                if i not in now:
                    print("%s  gone      %s" % (clock, self.label(*v)))
            for v in new:
                print("%s  APPEARED  %s" % (clock, self.label(*v)))
            if new and self.notify:
                toast("Spawned", ", ".join(self.label(*v) for v in new[:4]))
        self.seen, self.first = now, False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pcap", nargs="?", help="saved capture to report on; leave out to watch live")
    ap.add_argument("--iface", default="Ethernet", help="adapter this PC reaches the internet through")
    ap.add_argument("--every", type=int, default=3, help="seconds between checks")
    ap.add_argument("--min-respawn", type=int, default=300, help="shortest respawn that counts as rare, seconds")
    ap.add_argument("--want", default="", help="comma list of names to watch instead of every rare node")
    ap.add_argument("--page", action="store_true", help="also show a private live page on this PC")
    ap.add_argument("--page-phone", action="store_true", help="private page reachable from your Tailscale devices")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--follow", help="watch a capture another watcher is already recording (records nothing)")
    ap.add_argument("--seed", help="earlier recording to take the current map from, so the game need not restart")
    a = ap.parse_args()
    D.SC = D.Schema()
    types = message_types()
    watch = Watch(rare_classes(a.min_respawn), M.names(), notify=not (a.pcap or a.follow), want=a.want.split(","))
    if a.page or a.page_phone:
        host = "127.0.0.1"
        if a.page_phone:   # the PC's own tailnet address: only your Tailscale devices can reach it
            host = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=15).stdout.split()[0]
        names = M.names()
        print("private page: " + spawn_page.serve(host, a.port, lambda m: P.map_data(m, names)))
    if a.pcap:
        watch.update(*Tail(types).poll(a.pcap))
        if a.page or a.page_phone:
            sys.stdout.flush()
            try:
                while True:
                    time.sleep(60)
            except KeyboardInterrupt:
                pass
        return
    path = a.follow or os.path.join(ROOT, "captures", "live_%s.pcapng" % datetime.datetime.now().strftime("%m%d_%H%M%S"))
    rec = None if a.follow else subprocess.Popen([DUMPCAP, "-i", a.iface, "-f", "udp portrange 8000-8099", "-w", path, "-q"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("%s %s. Ctrl+C stops." % ("following" if a.follow else "recording, now open the game:", os.path.basename(path)), flush=True)
    tail, last, quiet, warned, conv = Tail(types), -1, 0, "", 0
    seed = a.seed
    try:
        pause = 1
        while rec is None or rec.poll() is None:
            time.sleep(pause)
            pause = a.every
            if seed:
                tail.poll(seed)
                seed = None
            size = os.path.getsize(path) if os.path.exists(path) else 0
            if size == last:
                quiet += a.every
                if quiet >= 120 and quiet - a.every < 120:
                    print("no game traffic for two minutes: is the game open and the exit node on?", flush=True)
                continue
            last, quiet = size, 0
            try:
                present, whole = tail.poll(path)
                if tail.restarts != conv:   # game reopened: the list arriving again is not a spawn
                    conv, watch.listed = tail.restarts, False
                watch.update(present, whole)
            except Exception as e:   # half-written file or nothing from the game yet: try again next round
                if type(e).__name__ != warned:
                    warned = type(e).__name__
                    print("nothing readable yet (%s)" % warned)
            sys.stdout.flush()
        print("the recorder stopped: check the adapter name with --iface")
    except KeyboardInterrupt:
        pass
    finally:
        if rec:
            rec.terminate()
        print("saved " + path + " (holds your login traffic: keep it private)")


if __name__ == "__main__":
    main()
