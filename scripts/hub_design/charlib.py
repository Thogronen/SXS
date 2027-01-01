import os, sys; sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import game_files
import re, zipfile, UnityPy, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
man = open(game_files.MAN, 'rb').read()
B = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e]{3,400}\.bundle) \x00([0-9a-f]{32})', man)}
z = game_files.Pack()
P = 'defaultpackage_assets_appearanceassets_character_'
load = lambda n: UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{B[n]}.bundle'))

def texts(bundle):
    out = {}
    for o in load(P + bundle).objects:
        if o.type.name == 'TextAsset':
            d = o.read(); s = d.m_Script
            out[d.m_Name] = s.encode('utf-8', 'surrogateescape') if isinstance(s, str) else bytes(s)
    return out

class Textures(dict):
    """atlas page name -> premultiplied float picture, loaded from whichever atlas bundle holds it"""
    def __init__(self):
        super().__init__(); self.where = None
    def index(self, gender):
        if self.where is None: self.where = {}
        for n in B:
            if n.startswith(P) and '_atlas' in n and (f'model_{gender}_1_' in n or 'model_common' in n or 'weapon' in n or 'backdecoration' in n):
                for o in load(n).objects:
                    if o.type.name == 'Texture2D': self.where.setdefault(o.peek_name(), n)
    def get(self, page, default=None):
        if page not in self:
            n = (self.where or {}).get(page); v = None
            if n:
                for o in load(n).objects:
                    if o.type.name == 'Texture2D' and o.peek_name() == page:
                        v = __import__('spine').premultiply(o.read().image, False); break
            self[page] = v
        return self[page]
