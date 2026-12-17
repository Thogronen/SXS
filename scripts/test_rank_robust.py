r"""Rank readout must not change under re-encoding or rescaling of the test screenshot (data\screens\skills.jpg). Local only."""
import io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import import_screens as s
icons = s.setup_icons()
base = Image.open(os.path.join(s.ROOT, "data/screens/skills.jpg")).convert("RGB")
ref = [(x["id"], x["rank"]) for x in json.load(open(os.path.join(s.ROOT, "engine/test/import_cases.json")))["skills"]["slots"]]
tmp = os.path.join(s.ROOT, "data", "screens", "_tmp_rank.png")
bad = 0
for name, im in (("png", base), ("w900", base.resize((900, 2000), Image.LANCZOS)), ("w1440", base.resize((1440, 3200), Image.BICUBIC)), ("w720", base.resize((720, 1600), Image.BILINEAR))):
    im.save(tmp)
    got = [(x["id"], x["rank"]) for x in s.read_screen(tmp, "skills", icons)["slots"]]
    print(name, "ok" if got == ref else "DIFF %s" % [(a, b) for a, b in zip(ref, got) if a != b]); bad += got != ref
for q in (40, 70):
    base.save(tmp.replace(".png", ".jpg"), quality=q)
    got = [(x["id"], x["rank"]) for x in s.read_screen(tmp.replace(".png", ".jpg"), "skills", icons)["slots"]]
    print("jpg%d" % q, "ok" if got == ref else "DIFF %s" % [(a, b) for a, b in zip(ref, got) if a != b]); bad += got != ref
for e in (tmp, tmp.replace(".png", ".jpg")):
    os.path.exists(e) and os.remove(e)
# Technique tab screenshot, ranks read by eye: purple+1 star = 4, orange+1 star = 7 (eight icons), then orange bare = 6 (three icons)
tech = os.path.join(s.ROOT, "data/screens/technique.jpg")
if os.path.exists(tech):
    want = [6, 7, 6, 5, 6, 6, 5, 6, 4] + [7] * 8 + [6] * 3
    for name, im in (("tech png", Image.open(tech).convert("RGB")), ("tech w720", Image.open(tech).convert("RGB").resize((720, 1600), Image.BILINEAR))):
        im.save(tmp)
        got = [x["rank"] for x in s.read_screen(tmp, "skills", icons)["slots"]]
        print(name, "ok" if got == want else "DIFF %s" % got); bad += got != want
    os.path.exists(tmp) and os.remove(tmp)
sys.exit(bad)
