"""Buttons that open another page. One list, links.json: change where a button goes there, never in a page.
The site should read the same file: door -> page -> address ('site')."""
import json, os, re
D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'links.json'), encoding='utf-8'))
DOOR = re.compile(r'href="#"([^>]*? aria-label="([^"]+)")')


def connect(file, html):
    """Fill in the links of one board: the day boards stay by day, the night boards by night."""
    side = file[:-8][-1]
    def one(m):
        page = D['doors'].get(m[2])
        if not page: return m[0]
        p = D['pages'][page]
        if 'Phone' in file and p.get('phone'): return f'href="{p["phone"]}_{side}.dc.html"{m[1]}'      # a phone page opens the phone page
        return f'href="{p["board"]}_{p.get("only", side)}.dc.html"{m[1]}' if p['board'] else m[0]
    return DOOR.sub(one, html)
