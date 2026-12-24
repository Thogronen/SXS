"""Faces for the companions page: everyone cropped to head and shoulders in front of their island. people_face.webp for the wall and the card, people_face_s.webp (tighter) for the small pictures. python people_face.py [out folder for a contact sheet]
AT = middle of the face in the raw contact picture (cells of 230 x 250, 9 a row, 27 a sheet), so it can be checked by eye."""
import os, sys
from PIL import Image, ImageEnhance, ImageFilter
import p_people as p
from core import SPRITES
AT = {8401: (97, 78), 8402: (318, 76), 8404: (524, 80), 8406: (772, 88), 8407: (1030, 88), 8408: (1240, 92), 8409: (1465, 88), 8411: (1700, 82), 8416: (1912, 80), 8421: (88, 335), 8422: (318, 338), 8423: (556, 325), 8424: (783, 328), 8427: (1018, 332), 8438: (1241, 328), 8439: (1473, 325), 8440: (1712, 315), 8441: (1942, 312), 8442: (97, 566), 8451: (313, 578), 8452: (551, 605), 8453: (796, 580), 8454: (1012, 588), 8455: (1248, 582), 10501: (1482, 565), 10502: (1712, 565), 10503: (1937, 596),
      10504: (93, 68), 10505: (318, 92), 10506: (554, 84), 10507: (767, 82), 10601: (1005, 98), 10602: (1240, 98), 10603: (1458, 60), 10604: (1690, 112), 10605: (1936, 72), 10606: (95, 338), 10607: (322, 345), 10608: (548, 352), 10701: (795, 318), 10702: (1022, 325), 10703: (1247, 315), 10704: (1477, 318), 10705: (1697, 305), 10706: (1932, 300), 10707: (92, 575), 10708: (315, 595), 10801: (540, 595), 10802: (796, 565), 10803: (1007, 583), 10804: (1247, 598), 10805: (1527, 568), 10806: (1700, 580)}
WIN = {8407: 390, 8416: 400, 10602: 380, 10604: 400}      # width of the crop in the game's picture; 345 for the rest
def face(k, q, w, h, z=1.0):
    b = Image.open(os.path.join(p.SCR, f"BG_NPCFavor_{p.BG[q['bg']]}.png")).convert('RGB').crop((160, 110, 860, 850)); r = max(w / b.width, h / b.height); b = b.resize((round(b.width * r) + 1, round(b.height * r) + 1), Image.LANCZOS).crop((0, 0, w, h)); b = ImageEnhance.Brightness(ImageEnhance.Contrast(ImageEnhance.Color(b).enhance(1.5)).enhance(1.3)).enhance(.74).filter(ImageFilter.GaussianBlur(w / 160))
    a = Image.open(os.path.join(p.SRC, f"npc_portrait_{q['id']}.png")).convert('RGBA'); a = a.crop(a.getchannel('A').point(lambda v: 255 if v > 60 else 0).getbbox()); s = min(224 / a.width, 230 / a.height); X, Y = AT[q['id']]; kk = k % 27; X = (X - kk % 9 * 230 - 3) / s; Y = (Y - kk // 9 * 250 - 16) / s
    z = 1 if q['id'] == 8416 else z; W = WIN.get(q['id'], 345) * z; f = w / W; H = h / f; L, T = X - W / 2, Y - H * (.47 if z == 1 else .5); a = a.transform((w, h), Image.AFFINE, (1 / f, 0, L, 0, 1 / f, T), Image.BICUBIC) if f >= 1 else a.crop((round(L), round(T), round(L + W), round(T + H))).resize((w, h), Image.LANCZOS)
    o = b.convert('RGBA'); sh = Image.new('RGBA', (w, h)); sh.paste((30, 22, 32, 130), (round(w * .02), round(h * .015)), a.getchannel('A')); o.alpha_composite(sh.filter(ImageFilter.GaussianBlur(w / 40))); o.alpha_composite(a); return o.convert('RGB')
def sheet(n, w, h, z, q):
    P, _ = p.people(); N = 8; o = Image.new('RGB', (N * w, -(-len(P) // N) * h))
    for k, c in enumerate(P): o.paste(face(k, c, w, h, z), (k % N * w, k // N * h))
    o.save(os.path.join(SPRITES, n), quality=q, method=6); return o
if __name__ == '__main__':
    a = sheet('people_face.webp', 232, 264, 1.0, 86); b = sheet('people_face_s.webp', 116, 132, .74, 88)
    if len(sys.argv) > 1: a.resize((a.width * 3 // 5, a.height * 3 // 5)).save(sys.argv[1] + '/faces.jpg', quality=88)
    print([os.path.getsize(os.path.join(SPRITES, f)) // 1024 for f in ('people_face.webp', 'people_face_s.webp')], 'KB')
