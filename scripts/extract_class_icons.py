"""Export class emblems (TbProfessionBaseInfo.Icon3) to data\\icons\\classes\\<Profession>.png. Read-only on game files."""
import json, os, re, sys, zipfile, sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import yoo_manifest, UnityPy

apk = os.path.join(ROOT, "apk_pull", "split_UnityDataAssetPack.apk")
man = os.path.join(ROOT, "data", "manifests", "PackageManifest_DefaultPackage_160_157112.v3.bytes")
out = os.path.join(ROOT, "data", "icons", "classes")
os.makedirs(out, exist_ok=True)

db = sqlite3.connect("file:%s?mode=ro" % os.path.join(ROOT, "data", "sxs.db").replace("\\", "/"), uri=True)
paths = [x["path"] for x in yoo_manifest.parse(man)[0] if x["path"].lower().endswith(".png")]
bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(
    rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(man, "rb").read())}
z = zipfile.ZipFile(apk)
done = 0
for prof, icon in db.execute("select Profession, Icon3 from TbProfessionBaseInfo where Profession<>'None'"):
    found = sorted(p for p in paths if p.lower().endswith("/" + icon.lower() + ".png")
                   or p.lower().endswith(icon.lower() + ".png"))
    if not found:
        print("no asset for", prof, icon)
        continue
    bn = "defaultpackage_" + os.path.dirname(found[0]).lower().replace("/", "_") + ".bundle"
    env = UnityPy.load(z.read("assets/yoo/DefaultPackage/%s.bundle" % bundles[bn]))
    objs = {o.type.name: o for k, o in env.container.items() if k.lower() == found[0].lower()}
    obj = objs.get("Sprite") or objs.get("Texture2D")
    obj.read().image.convert("RGBA").save(os.path.join(out, prof + ".png"))
    done += 1
print("saved", done)
