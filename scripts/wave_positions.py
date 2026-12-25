r"""Where each wave of monsters stands on each fight map (FightStageEntityLiteInfoPack in the Config package).
  python scripts\wave_positions.py [<Config folder>]     -> data\entities\wave_positions.json  {GameId: [[x, y], ...]}
The game places wave k of a stage around position k of the stage's GameId (StageMonsterArrayInfoParser)."""
import glob, json, os, re, sys

import UnityPy

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "data", "entities", "wave_positions.json")


def newest_config():
    found = glob.glob(os.path.join(ROOT, "data", "update_pull", "*", "Config", "ManifestFiles"))
    if not found:
        raise FileNotFoundError("no pulled Config folder")
    return os.path.dirname(max(found, key=os.path.getmtime))


def unpack(b, i):
    """One MessagePack value of maps, arrays and integers: (value, next offset)."""
    t = b[i]
    i += 1
    if t < 0x80:
        return t, i
    if t >= 0xE0:
        return t - 256, i
    if 0x80 <= t < 0xA0 or 0xDC <= t <= 0xDF:
        if t < 0xA0:
            n = t & 15
        else:
            w = 2 if t in (0xDC, 0xDE) else 4
            n, i = int.from_bytes(b[i:i + w], "big"), i + w
        is_map = 0x80 <= t < 0x90 or t >= 0xDE
        out = []
        for _ in range(n * 2 if is_map else n):
            v, i = unpack(b, i)
            out.append(v)
        return (dict(zip(out[::2], out[1::2])) if is_map else out), i
    w = {0xCC: 1, 0xCD: 2, 0xCE: 4, 0xD0: 1, 0xD1: 2, 0xD2: 4}[t]
    return int.from_bytes(b[i:i + w], "big", signed=t >= 0xD0), i + w


def read(config):
    version = open(os.path.join(config, "ManifestFiles", "PackageManifest_Config.version")).read().strip()
    with open(os.path.join(config, "ManifestFiles", "PackageManifest_Config_%s.v3.bytes" % version), "rb") as fh:
        manifest = fh.read()
    for x in re.finditer(rb"([\x20-\x7e]{3,200}\.bundle) \x00([0-9a-f]{32})", manifest):
        if x.group(1) != b"config_assets_config_ec.bundle":
            continue
        h = x.group(2).decode()
        for o in UnityPy.load(os.path.join(config, "CacheFiles", h[:2], h, "__data")).objects:
            if o.type.name == "TextAsset":
                d = o.read()
                if d.m_Name == "FightStageEntityLiteInfoPack.g":
                    s = d.m_Script
                    s = s.encode("utf-8", "surrogateescape") if isinstance(s, str) else bytes(s)
                    value, end = unpack(s, 0)
                    if end != len(s):
                        raise ValueError("wave position file not read to its end")
                    return value[0]
    raise FileNotFoundError("no FightStageEntityLiteInfoPack in " + config)


if __name__ == "__main__":
    waves = read(sys.argv[1] if len(sys.argv) > 1 else newest_config())
    with open(OUT, "w") as fh:
        json.dump(waves, fh, separators=(",", ":"))
    print("maps", len(waves))
