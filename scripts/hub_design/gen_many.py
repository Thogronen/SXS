"""Several boards side by side, much faster than gen.py one after the other: python -X utf8 gen_many.py [--canvas] Phone_L Market ...  (every board whose file name holds one of the words)"""
import json, os, sys, time


def one(f):
    import gen, core, links
    t, fn, w, h = next((t, fn, w, h) for _, items in gen.rows() for g, t, fn, w, h in items if g == f)
    html = links.connect(f, core.board(t, fn(), w, h))
    if gen.CANVAS:
        html = gen.lighten(html)
        if len(html.encode()) > gen.LIMIT: raise ValueError(f'{f} is over the size the canvas takes')
    open(os.path.join(gen.OUT, f), 'w', encoding='utf-8').write(html)
    return f, len(html.encode()) // 1024


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    import core, gen
    words = [a for a in sys.argv[1:] if not a.startswith('--')]; t = time.time()
    todo = [g[0] for _, items in gen.rows() for g in items if any(w in g[0] for w in words)]
    json.dump([[f, w, h] for _, items in gen.rows() for f, _, _, w, h in items], open(os.path.join(core.ROOT, 'boards.json'), 'w'))
    with ProcessPoolExecutor(8) as pool:
        for f, n in pool.map(one, todo): print(f'{f:38s} {n:5d} KB')
    print(len(todo), 'boards in', round(time.time() - t), 's')
