"""Buttons that open another page. One list, links.json: change where a button goes there, never in a page.
The site should read the same file: door -> page -> address ('site')."""
import json, os, re
D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'links.json'), encoding='utf-8'))
# the event pages: [(door, icons of its calendar events)]; home and calendar make their links from this
EVENTS = [(next(d for d, q in D['doors'].items() if q == k), p['events']) for k, p in D['pages'].items() if p.get('events')]
EVJS = 'const EVP = ' + json.dumps({i: 'p%d' % n for n, (_, ics) in enumerate(EVENTS) for i in ics}) + ', EVPG = (im, on = true) => { const k = on && EVP[im.replace("im ", "")]; return { ' + ', '.join(f'p{n}: k === "p{n}"' for n in range(len(EVENTS))) + ', np: !k }; };\n'


def event_links(row, inner, attrs=''):
    """The link of a row to its event page; the row carries ...EVPG(icon, running). An address cannot be chosen while the page runs, so there is one link per page and one of them shows."""
    return ''.join(f'<sc-if value="{{{{{row}.p{n}}}}}"><a {attrs} href="#" aria-label="{door}">{inner}</a></sc-if>' for n, (door, _) in enumerate(EVENTS))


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
