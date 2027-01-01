"""The facts of the event page and its computer boards (drawn in p_eventphone.py, with event_desk.css). The template for every event.
First one: Starfrost Fete (activity 209). Quests TbActivityTaskInfo/TbTaskInfo, sign-in TbActivitySignDaysInfo, shop 508, boss TbActivityDomainBossInfo, party limit TbActivityAwardLimitInfo (750 Crests, 1,500 from its 8th day).
Art from the APK (data/icons/events/209). What you have and what is ticked are examples."""
import released
import json, sqlite3
from p_one import *

GOODS = [  # in priority order: name, item, price, how many, what it gives. Power first, by average Dawnium value per Crest (facts EV209b), then looks
    ('Starfrost Gift Card', 3007, 160, 5, 'Stellatie, Auroral Badges or Dawnium'), ('Wheel Ticket', 23, 100, 10, 'Companion gifts and Auroral Badges'), ('Mystery Coin', 24, 120, 10, 'Realm tools, gifts and a small chance at a Visage'),
    ('Reindeer Jingles', 36326, 600, 1, 'Main hand Visage'), ('Starwish Pine', 36226, 600, 1, 'Main hand Visage'), ('Redberry Shield', 36426, 600, 1, 'Off-Hand Visage'),
    ('Cozy Knits', 36526, 600, 1, 'Off-Hand Visage'), ('Wrapped Wonder', 36626, 600, 1, 'Off-Hand Visage'), ('Frosted Gingerbread', 36726, 600, 1, 'Off-Hand Visage'),
    ('Heart Shell', 3008, 200, 3, 'Fireworks'), ('Spiral Shell', 3009, 200, 3, 'Fireworks'), ('Rainbow Shell', 3010, 200, 3, 'Fireworks'), ('1,000 Rolla', 1, 20, 999, 'For what is left over')]
# text, Crests, first day it can be done (0 = from the start)
DAILY = [('Log in', 20, 0), ('Buy 6 things at the Vendor Booth', 20, 0), ('Pray once at the Goddess Statue', 20, 0), ('Draw once at the Gacha', 20, 0), ('Summon a pet once', 20, 0), ('Open a Wonder Box', 40, 7)]
ONCE = [('Reach the top 4 in Savage Epoch', 250, 0), ('Reach the top 4 twice', 330, 0), ('Guess right 10 times in Savage Epoch', 300, 0), ('Play Savage Epoch 4 times', 1000, 0), ('Join Starfrost Bash 14 times', 700, 7)]


def facts():
    con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
    sign = [(next(iter(json.loads(r).items()))) for _, r in con.execute('select Days,Rewards from TbActivitySignDaysInfo where Id=209 order by Days')]
    nm = lambda i: con.execute('select name from items where id=?', (int(i),)).fetchone()[0]
    return dict(goods=GOODS, daily=DAILY, once=ONCE, sign=[[int(i), n, nm(i)] for i, n in sign])


def page(theme=''):
    import p_eventphone      # draws both, so the phone and the computer always do the same
    return p_eventphone.desk(theme)


ROWS = [('Event page', [(f'Event_Page_{s}.dc.html', f'Event page · {t}', (lambda th=th: page(th)), 1440, 900) for s, t, th in (('L', 'day', L), ('D', 'night', D))])]
