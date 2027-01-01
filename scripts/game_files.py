"""Where the game's pictures and scenes come from, for the released game version (data\\release.json). Read-only.
Nothing to fill in after an update: every package says itself which version it is, and a file is named after its content.

  MAN    the list of everything in the game, for that version (data\\manifests, taken out of the package when missing)
  Pack() reads like zipfile.ZipFile(split_UnityDataAssetPack.apk), but looks in every package we keep and in what the phone downloaded
  CAB    CAB name -> file, for that version (made once, about a minute)
SXS_ART_VERSION=173_157356 looks at another version (the update command's try-out)."""
import glob, json, os, re, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRE = 'assets/yoo/DefaultPackage/'


def version():
    v = os.environ.get('SXS_ART_VERSION')
    if v: return v
    with open(os.path.join(ROOT, 'data', 'release.json'), encoding='utf-8') as f: return json.load(f)['released']


def packages():
    """every installed game we kept: the big package and the base one next to it"""
    a = glob.glob(os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk')) + sorted(glob.glob(os.path.join(ROOT, 'apk_pull', '*', 'split_UnityDataAssetPack.apk')))
    return a + [b for b in (os.path.join(os.path.dirname(x), 'base.apk') for x in a) if os.path.exists(b)]


def downloads(): return glob.glob(os.path.join(ROOT, 'data', 'update_pull', '*', 'DefaultPackage'))


def manifest(ver):
    name = f'PackageManifest_DefaultPackage_{ver}.v3.bytes'; at = os.path.join(ROOT, 'data', 'manifests', name)
    if not os.path.exists(at):
        got = next((open(p, 'rb').read() for p in (os.path.join(d, 'ManifestFiles', name) for d in downloads()) if os.path.exists(p)), None)
        for p in packages() if got is None else ():
            with zipfile.ZipFile(p) as z:
                if PRE + name in z.NameToInfo: got = z.read(PRE + name); break
        if got is None: raise SystemExit(f'no pictures kept for game version {ver}: pull the game from the phone first (scripts\\update_hub.py)')
        with open(at + '.part', 'wb') as f: f.write(got)
        os.replace(at + '.part', at)
    return at


class Pack:
    """the files of every version we keep, by their content name"""
    def __init__(s, *_):
        s.zips = [zipfile.ZipFile(p) for p in packages()]; s.at = {}
        for z in reversed(s.zips): s.at.update(dict.fromkeys(z.NameToInfo, z))
        s.got = {}
        for d in downloads():
            for p in glob.glob(os.path.join(d, 'CacheFiles', '*', '*', '__data')): s.got[PRE + os.path.basename(os.path.dirname(p)) + '.bundle'] = p

    def namelist(s): return list({**s.at, **s.got})

    def open(s, name):
        if name in s.at: return s.at[name].open(name)
        if name in s.got: return open(s.got[name], 'rb')
        raise KeyError(name)

    def read(s, name):
        with s.open(name) as f: return f.read()


def bundles(ver):
    with open(manifest(ver), 'rb') as f: b = f.read()
    return {m[1].decode(): m[2].decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', b)}


def cab_index(ver):
    at = os.path.join(ROOT, 'work', 'cab_index.json' if ver == '160_157112' else f'cab_index_{ver}.json')
    if not os.path.exists(at):
        sys.path.insert(0, os.path.join(ROOT, 'scripts')); from yoo_cab_index import cabs
        print('listing the files of', ver, flush=True); z = Pack(); out = {}; away = odd = 0
        for h in set(bundles(ver).values()):
            try:
                with z.open(f'{PRE}{h}.bundle') as f: head = f.read(65536)
            except KeyError: away += 1; continue          # the game downloads it later
            try: names = cabs(head)
            except Exception: names = None
            if names is None: odd += 1; continue
            out.update(dict.fromkeys(names, h))
        with open(at + '.part', 'w') as f: json.dump(out, f)
        os.replace(at + '.part', at); print(len(out), 'names,', away, 'not on this computer,', odd, 'unreadable')
    return at


VERSION = version()
DB = os.path.join(ROOT, 'data', 'sxs.db' if os.environ.get('SXS_ART_VERSION') else 'sxs_public.db')      # the tables of that version, so nothing held gets a picture or a name
MAN = manifest(VERSION)
def __getattr__(k):          # made only when asked for
    if k == 'CAB': return cab_index(VERSION)
    raise AttributeError(k)


if __name__ == '__main__': print(VERSION, MAN, cab_index(VERSION), packages(), sep='\n')
