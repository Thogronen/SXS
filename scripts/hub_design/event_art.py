"""Backdrop for the event page from an event's own key art: the characters sharp top left, melting into a dark blur of the same picture.
python event_art.py 209 -> sprites/event_209_bg.jpg (needs data/icons/events/209, see extract_event_art.py)"""
import sys, os
from PIL import Image, ImageFilter, ImageDraw, ImageChops
os.chdir(os.path.dirname(os.path.abspath(__file__)))
ev = sys.argv[1] if len(sys.argv) > 1 else '209'
art = Image.open(f'../../data/icons/events/{ev}/ImgChristmasBg_Task.png').convert('RGB').crop((0, 0, 1452, 640)); K = 2      # below 640 it fades to white
W, H = 1440 * K, 900 * K
bg = art.resize((int(H * 1452 / 640), H)).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(70 * K))
bg = Image.blend(bg, Image.new('RGB', (W, H), (16, 48, 66)), .8)
w = 960 * K; h = int(w * 640 / 1452); top = art.resize((w, h), Image.LANCZOS)
fade = Image.linear_gradient('L').resize((w, h)).point(lambda v: 255 if v < 150 else max(0, 255 - (v - 150) * 255 // 100))     # bottom
side = Image.linear_gradient('L').rotate(90).resize((w, h)).point(lambda v: 255 if v < 170 else max(0, 255 - (v - 170) * 255 // 80))
bg.paste(top, (-62 * K, 0), ImageChops.multiply(fade, side))
bg.save(f'sprites/event_{ev}_bg.jpg', quality=80); print(os.path.getsize(f'sprites/event_{ev}_bg.jpg') // 1024, 'KB')
