"""Skill / status description text from the game's own strings (item_<id>_func_desc, entry_<id>_desc).
Evidence only: 'description-stated', never table-verified."""
import csv, re, sys, os
CSV = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'strings_en_zh.csv')
_KEY = re.compile(r'^(item_(\d+)_func_desc|entry_(\d+)_desc)$')
def load():
    out = {}
    with open(CSV, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            m = _KEY.match(r.get('key_or_source') or '')
            if m:
                out[r['key_or_source']] = r['english']
    return out
def clean(s): return re.sub(r'<[^>]+>', '', s)
if __name__ == '__main__':
    d = load()
    for k in sys.argv[1:]:
        print(k, '->', clean(d.get(k, '(none)')))


_D = None
def D():
    global _D
    if _D is None: _D = load()
    return _D
def func(i): return clean(D().get("item_%s_func_desc" % i, ""))
def entry(i): return clean(D().get("entry_%s_desc" % i, ""))
def num(text, pattern, group=1, conv=float):
    """first number matched by pattern in text, or None. Evidence only (description-stated)."""
    m = re.search(pattern, text)
    return conv(m.group(group)) if m else None
