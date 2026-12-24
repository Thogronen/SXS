"""Build the relic page from web\\ and engine\\ into one self-contained file, notes\\relic_app.html.

  python scripts\\page_build.py          # about 10 s; the page works out the fights itself in the browser

The page holds game data and art: keep it local. Run engine_export.py first after changing battle_sim.py.
"""
import json, os, re
import page_data

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = ["engine/pyrandom.js", "engine/core.js", "engine/build.js", "engine/rust_game.js", "web/compute.js"]     # also run in the workers
APP = ["web/icons.js", "web/rules.js", "web/pool.js", "web/view.js"]


def read(path):
    return open(os.path.join(ROOT, *path.split("/")), encoding="utf-8").read()


def module(path):
    """An ES module as plain script: wrapped in a function, its exports left as constants of the same name."""
    src = read(path)
    name = os.path.basename(path)[:-3]
    star = re.findall(r'^import \* as (\w+) from "\./(\w+)\.js";', src, re.M)
    src = re.sub(r"^import [^;]*;[^\n]*\n", "", src, flags=re.M)
    names = ", ".join(re.findall(r"^export (?:function|class|const) (\w+)", src, re.M))
    src = re.sub(r"^export ", "", src, flags=re.M)
    aliases = "".join("const %s = %s_module;\n" % s for s in star)
    return "const %s_module = (() => {\n%s%s\nreturn {%s};\n})();\nconst {%s} = %s_module;\n" % (
        name, aliases, src, names, names, name)


def main():
    data = dict(page=page_data.build(), game=json.loads(read("engine/data/game.json")),
                rules=json.loads(read("engine/data/rules.json")))
    if not os.environ.get("SXS_PAGE_JS"):        # fights in the Rust engine (WASM); SXS_PAGE_JS=1 keeps the older build.js fights
        import base64
        data["wasm64"] = base64.b64encode(open(os.path.join(ROOT, "sim_port", "web", "sxs_sim.wasm"), "rb").read()).decode()
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    html = read("web/index.html")
    for mark, text in (("/*STYLE*/", read("web/style.css")), ("/*LIB*/", "".join(map(module, LIB))),
                       ("/*APP*/", "".join(map(module, APP))), ("/*DATA*/", blob)):
        assert html.count(mark) == 1, mark
        html = html.replace(mark, text)
    path = os.path.join(ROOT, "notes", "relic_app.html")
    open(path, "w", encoding="utf-8").write(html)
    print("wrote", path, round(os.path.getsize(path) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
