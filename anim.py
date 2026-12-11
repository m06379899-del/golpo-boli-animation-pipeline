#!/usr/bin/env python3
"""Golpo Boli science Ep.42 — 'Chaler Bhitore Poka Ashe Kivabe?' Pillow animation.
1080x1920 @24fps. Short visual beats (2-3.5s) inside every scene.
Captions drawn directly with Pillow (Noto Sans Bengali Bold, raqm on VM).
Reads captions.json + durations.json in WORK dir (env WORK_DIR).
Writes frames/%05d.jpg."""
import json, math, os, random, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WORK = os.environ.get('WORK_DIR') or os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 24
DUR = json.load(open(os.path.join(WORK, 'durations.json'), encoding='utf-8'))['dur']
caps = json.load(open(os.path.join(WORK, 'captions.json'), encoding='utf-8'))
BOUNDS = [0.0]
for d in DUR:
    BOUNDS.append(BOUNDS[-1] + d)
TOTAL = BOUNDS[-1]
FONT_PATH = '/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf'
_fcache = {}
def font(sz):
    if sz not in _fcache:
        _fcache[sz] = ImageFont.truetype(FONT_PATH, sz)
    return _fcache[sz]

def ss(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return a + (b - a) * t

_grad_cache = {}
def vgrad(stops):
    key = tuple((round(p, 2), c) for p, c in stops)
    if key in _grad_cache:
        return _grad_cache[key]
    ys = np.linspace(0, 1, H, dtype=np.float32)
    arr = np.zeros((H, 3), dtype=np.float32)
    pos = np.array([p for p, _ in stops], dtype=np.float32)
    for ch in range(3):
        vals = np.array([c[ch] for _, c in stops], dtype=np.float32)
        arr[:, ch] = np.interp(ys, pos, vals)
    img = Image.fromarray(np.repeat(arr[:, None, :], W, axis=1).astype(np.uint8), 'RGB').convert('RGBA')
    _grad_cache[key] = img
    return img

WARM = [(0.0, (252, 243, 222)), (0.55, (247, 226, 182)), (1.0, (238, 205, 150))]
DARK = [(0.0, (24, 48, 62)), (0.6, (18, 38, 52)), (1.0, (12, 28, 40))]

def make_glow(color, R, max_alpha):
    yy, xx = np.mgrid[0:2 * R, 0:2 * R]
    dist = np.sqrt((xx - R) ** 2 + (yy - R) ** 2) / R
    a = (np.clip(1 - dist, 0, 1) ** 1.8 * max_alpha).astype(np.uint8)
    img = Image.new('RGBA', (2 * R, 2 * R), color + (0,))
    img.putalpha(Image.fromarray(a, 'L'))
    return img

GLOW_WARM = make_glow((255, 214, 120), 300, 120)
GLOW_SOFT = make_glow((255, 244, 200), 260, 90)

_vig = None
def vignette():
    global _vig
    if _vig is None:
        yy, xx = np.mgrid[0:H, 0:W]
        dist = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2)
        a = np.clip((dist - 0.8) * 90, 0, 40).astype(np.uint8)
        _vig = Image.merge('RGBA', (Image.new('L', (W, H), 0), Image.new('L', (W, H), 0),
                                    Image.new('L', (W, H), 8), Image.fromarray(a, 'L')))
    return _vig

# ---------------- sprites ----------------
def make_grain(w=300, h=110, fill=(250, 246, 230, 255), outline=(198, 172, 118, 255),
               hollow=False, shell=(240, 230, 200, 255)):
    img = Image.new('RGBA', (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = []
    for i in range(61):
        t = 2 * math.pi * i / 60
        x = (w / 2) * math.cos(t) * (1 - 0.13 * abs(math.sin(t)))
        y = (h / 2) * math.sin(t)
        pts.append((w / 2 + 4 + x, h / 2 + 4 + y))
    d.polygon(pts, fill=fill, outline=outline)
    if hollow:
        pts2 = []
        for i in range(61):
            t = 2 * math.pi * i / 60
            x = (w / 2 - 16) * math.cos(t) * (1 - 0.13 * abs(math.sin(t)))
            y = (h / 2 - 15) * math.sin(t)
            pts2.append((w / 2 + 4 + x, h / 2 + 4 + y))
        d.polygon(pts2, fill=shell)
    else:
        d.line([(w * 0.16, h / 2 + 4), (w * 0.86, h / 2 + 4)], fill=(228, 210, 165, 255), width=4)
    return img

GRAIN = make_grain()
GRAIN_SMALL = make_grain(170, 64)

def paste_rot(base, sprite, cx, cy, angle=0, fade=1.0):
    s = sprite.rotate(angle, expand=True, resample=Image.BICUBIC) if angle else sprite
    if fade < 1.0:
        a = s.split()[3].point(lambda v: int(v * fade))
        s = s.copy(); s.putalpha(a)
    base.paste(s, (int(cx - s.width / 2), int(cy - s.height / 2)), s)

def make_weevil(scale=1.0, body=(96, 60, 34, 255)):
    w, h = int(380 * scale), int(300 * scale)
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = scale
    # legs
    for i, lx in enumerate([120, 175, 230]):
        sw = math.sin(i * 1.7) * 6
        d.line([(lx * s, 185 * s), ((lx - 34) * s, (248 + sw) * s)], fill=(60, 36, 20, 255), width=max(3, int(9 * s)))
        d.line([(lx * s, 185 * s), ((lx + 30) * s, (248 - sw) * s)], fill=(60, 36, 20, 255), width=max(3, int(9 * s)))
    # body
    d.ellipse([70 * s, 78 * s, 268 * s, 198 * s], fill=body, outline=(56, 32, 16, 255))
    d.ellipse([92 * s, 96 * s, 180 * s, 150 * s], fill=(122, 82, 46, 160))
    # wing split line
    d.line([(86 * s, 138 * s), (252 * s, 138 * s)], fill=(56, 32, 16, 255), width=max(2, int(5 * s)))
    # head
    d.ellipse([248 * s, 104 * s, 306 * s, 162 * s], fill=(70, 42, 22, 255))
    # long snout (pointing right-down)
    d.polygon([(296 * s, 128 * s), (368 * s, 176 * s), (356 * s, 190 * s), (288 * s, 148 * s)],
              fill=(70, 42, 22, 255))
    # antennae from snout mid
    d.line([(330 * s, 158 * s), (352 * s, 118 * s)], fill=(56, 32, 16, 255), width=max(2, int(5 * s)))
    d.line([(330 * s, 158 * s), (366 * s, 140 * s)], fill=(56, 32, 16, 255), width=max(2, int(5 * s)))
    # eye
    d.ellipse([282 * s, 122 * s, 294 * s, 134 * s], fill=(20, 12, 6, 255))
    return img

WEEVIL = make_weevil(1.0)
WEEVIL_SM = make_weevil(0.42)
WEEVIL_MD = make_weevil(0.62)

def draw_larva(d, cx, cy, size, col=(250, 244, 224, 255)):
    """C-shaped grub: overlapping circles along an arc."""
    n = 6
    for i in range(n):
        a = math.pi * (0.15 + 0.75 * i / (n - 1))
        x = cx + math.cos(a) * size * 0.9
        y = cy + math.sin(a) * size * 0.55
        r = size * (0.42 - 0.03 * i)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=(214, 198, 164, 255))
    hx = cx + math.cos(math.pi * 0.15) * size * 0.9
    hy = cy + math.sin(math.pi * 0.15) * size * 0.55
    d.ellipse([hx - size * 0.16, hy - size * 0.16, hx + size * 0.16, hy + size * 0.16],
              fill=(150, 108, 62, 255))

def draw_dibba(d, cx, top, wdt=560, hgt=620, lid=1.0, rice_top=None, outline=(120, 92, 60, 255)):
    """Storage jar: body + lid (lid: 0 closed .. 1 lifted away)."""
    x0, x1 = cx - wdt / 2, cx + wdt / 2
    y1 = top + hgt
    d.rounded_rectangle([x0, top, x1, y1], radius=46, fill=(214, 196, 164, 255), outline=outline, width=7)
    if rice_top is not None:
        d.rounded_rectangle([x0 + 16, rice_top, x1 - 16, y1 - 14], radius=34, fill=(246, 238, 216, 255))
    ly = top - 58 - int(120 * lid)
    lx = int(90 * lid)
    d.rounded_rectangle([x0 - 26 + lx, ly, x1 + 26 + lx, ly + 62], radius=28,
                        fill=(164, 128, 84, 255), outline=outline, width=6)
    d.ellipse([cx - 42 + lx, ly - 34, cx + 42 + lx, ly + 6], fill=(164, 128, 84, 255), outline=outline, width=5)
    return (x0, x1, y1)

def rice_pile(base, cx, cy, n, seed, spread=250, spr=GRAIN_SMALL):
    rnd = random.Random(seed)
    for _ in range(n):
        x = cx + rnd.randint(-spread, spread)
        y = cy + rnd.randint(-36, 36)
        paste_rot(base, spr, x, y, rnd.randint(-28, 28))

def big_x(d, cx, cy, r=54, col=(214, 48, 40, 255), wdt=17):
    d.line([(cx - r, cy - r), (cx + r, cy + r)], fill=col, width=wdt)
    d.line([(cx - r, cy + r), (cx + r, cy - r)], fill=col, width=wdt)

def check_mark(d, cx, cy, r=54, col=(46, 160, 74, 255), wdt=17):
    d.line([(cx - r, cy), (cx - r * 0.25, cy + r * 0.7)], fill=col, width=wdt)
    d.line([(cx - r * 0.25, cy + r * 0.7), (cx + r, cy - r * 0.8)], fill=col, width=wdt)

def question_mark(img, cx, cy, size=150, col=(214, 90, 40, 255), fade=1.0):
    ov = Image.new('RGBA', (size * 2, size * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.text((size, size), '?', font=font(size * 2), fill=col[:3] + (255,), anchor='mm',
           stroke_width=4, stroke_fill=(120, 50, 16, 255))
    if fade < 1.0:
        a = ov.split()[3].point(lambda v: int(v * fade))
        ov.putalpha(a)
    img.paste(ov, (int(cx - size), int(cy - size)), ov)

def sun(d, cx, cy, r=92, pulse=0.0):
    rr = r * (1 + 0.05 * math.sin(pulse))
    for i in range(12):
        a = 2 * math.pi * i / 12 + pulse * 0.15
        x0 = cx + math.cos(a) * rr * 1.25; y0 = cy + math.sin(a) * rr * 1.25
        x1 = cx + math.cos(a) * rr * 1.62; y1 = cy + math.sin(a) * rr * 1.62
        d.line([(x0, y0), (x1, y1)], fill=(244, 178, 44, 255), width=13)
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(250, 196, 64, 255), outline=(232, 158, 34, 255), width=6)
    d.ellipse([cx - rr * 0.62, cy - rr * 0.62, cx + rr * 0.62, cy + rr * 0.62], fill=(252, 214, 100, 255))

# ---------------- scenes ----------------
def scene1(img, lt, t):
    img.paste(vgrad(WARM), (0, 0))
    d = ImageDraw.Draw(img)
    top = 560
    if lt < 3.3:  # closed jar, mystery
        wob = math.sin(t * 6) * 4 if lt > 1.2 else 0
        draw_dibba(d, 540 + wob, top, rice_top=None, lid=0.0)
        question_mark(img, 830, 420, 130, fade=ss((lt - 0.6) / 0.8))
        question_mark(img, 250, 470, 84, fade=ss((lt - 1.4) / 0.8))
    elif lt < 6.6:  # lid opens
        p = ss((lt - 3.3) / 2.2)
        draw_dibba(d, 540, top, rice_top=top + 120, lid=p)
        rice_pile(img, 540, top + 150, 16, 7)
    else:  # zoom into rice: weevils!
        p = ss((lt - 6.6) / 1.2)
        d.rounded_rectangle([70, 330, 1010, 1330], radius=60, fill=(233, 214, 172, 255),
                            outline=(150, 118, 74, 255), width=8)
        rice_pile(img, 540, 800, 30, 21, spread=330)
        rice_pile(img, 540, 640, 18, 33, spread=300)
        rice_pile(img, 540, 980, 18, 47, spread=300)
        wob = math.sin(t * 3.2) * 16
        paste_rot(img, WEEVIL_MD, 380 + wob, 700, -14)
        paste_rot(img, WEEVIL_MD, 700 - wob, 900, 160)
        paste_rot(img, WEEVIL_SM, 560 + wob * 0.6, 1080, 40)
        pr = 92 + 16 * math.sin(t * 5)
        d.ellipse([380 - pr, 700 - pr, 380 + pr, 700 + pr], outline=(214, 48, 40, 255), width=9)

def scene2(img, lt, t):
    if lt < 7.0:
        img.paste(vgrad(WARM), (0, 0))
        d = ImageDraw.Draw(img)
        img.paste(GLOW_WARM, (540 - 300, 760 - 300), GLOW_WARM)
        if lt < 3.5:  # portrait of the weevil
            bob = math.sin(t * 2) * 10
            paste_rot(img, WEEVIL, 520, 800 + bob, -6)
            d.rounded_rectangle([240, 1030, 840, 1120], radius=40, fill=(120, 84, 48, 255))
            d.rounded_rectangle([262, 1050, 818, 1100], radius=26, fill=(146, 108, 64, 255))
        else:  # snout drilling a grain
            paste_rot(img, GRAIN, 700, 900, 8)
            mv = math.sin(t * 14) * 7
            paste_rot(img, WEEVIL_MD, 350, 700 + mv, 24)
            d = ImageDraw.Draw(img)
            d.ellipse([648, 862, 676, 890], fill=(60, 40, 22, 255))
            for i in range(5):
                a = t * 2 + i * 1.7
                x = 662 + math.cos(a) * (46 + (i * 13) % 30)
                y = 876 + math.sin(a) * 26 - ((t * 30 + i * 20) % 40)
                d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(178, 148, 102, 255))
    elif lt < 11.0:  # does NOT come from outside
        img.paste(vgrad(WARM), (0, 0))
        d = ImageDraw.Draw(img)
        draw_dibba(d, 540, 620, wdt=480, hgt=540, rice_top=740, lid=0.0)
        rice_pile(img, 540, 770, 12, 5, spread=170)
        ax = 130 + (lt - 7.0) * 60
        d.polygon([(ax, 760), (ax + 110, 800), (ax, 840)], fill=(214, 90, 40, 255))
        d.rectangle([ax - 90, 782, ax + 4, 818], fill=(214, 90, 40, 255))
        big_x(d, 235, 560, 62)
    else:  # born INSIDE the grain
        img.paste(vgrad(DARK), (0, 0))
        img.paste(GLOW_SOFT, (540 - 260, 800 - 260), GLOW_SOFT)
        g = make_grain(680, 250, fill=(250, 246, 230, 200), outline=(230, 205, 150, 255))
        paste_rot(img, g, 540, 800, -4)
        f = ss((lt - 12.2) / 1.6)
        paste_rot(img, WEEVIL_SM, 540, 800, 10, fade=f)
        d = ImageDraw.Draw(img)
        pr = 300 + 20 * math.sin(t * 3)
        d.ellipse([540 - pr, 800 - pr * 0.45, 540 + pr, 800 + pr * 0.45],
                  outline=(255, 214, 120, 200), width=6)

def scene3(img, lt, t):
    img.paste(vgrad(DARK), (0, 0))
    img.paste(GLOW_SOFT, (540 - 260, 780 - 260), GLOW_SOFT)
    d = ImageDraw.Draw(img)
    big = make_grain(760, 280)
    if lt < 3.3:  # mother drills
        paste_rot(img, big, 540, 800, 0)
        mv = math.sin(t * 13) * 6
        paste_rot(img, WEEVIL_MD, 400, 560 + mv, 32)
        d = ImageDraw.Draw(img)
        hp = ss((lt - 1.0) / 1.8)
        r = 6 + 15 * hp
        d.ellipse([618 - r, 726 - r, 618 + r, 726 + r], fill=(52, 34, 18, 255))
    elif lt < 6.6:  # egg hidden inside (cross-section)
        hg = make_grain(760, 280, hollow=True, shell=(233, 218, 178, 255))
        paste_rot(img, hg, 540, 800, 0)
        d = ImageDraw.Draw(img)
        d.ellipse([600, 690, 648, 742], fill=(52, 34, 18, 255))
        ef = ss((lt - 3.8) / 1.2)
        er = 34 * ef
        d.ellipse([560 - er, 800 - er * 0.8, 560 + er, 800 + er * 0.8],
                  fill=(255, 252, 240, 255), outline=(206, 188, 150, 255), width=4)
        if ef >= 1:
            pr = 66 + 10 * math.sin(t * 4)
            d.ellipse([560 - pr, 800 - pr, 560 + pr, 800 + pr], outline=(255, 214, 120, 220), width=6)
    elif lt < 9.9:  # hole sealed again
        paste_rot(img, big, 540, 800, 0)
        d = ImageDraw.Draw(img)
        hp = 1 - ss((lt - 6.6) / 2.0)
        r = 4 + 16 * hp
        if hp > 0.03:
            d.ellipse([618 - r, 726 - r, 618 + r, 726 + r], fill=(52, 34, 18, 255))
        paste_rot(img, WEEVIL_SM, 330, 590, -18)
        if lt > 8.6:
            check_mark(d, 800, 600, 46, col=(120, 220, 140, 255))
    else:  # looks just like the others
        rice_pile(img, 540, 760, 22, 91, spread=320)
        rice_pile(img, 540, 900, 16, 92, spread=280)
        paste_rot(img, GRAIN, 540, 800, 6)
        d = ImageDraw.Draw(img)
        # magnifier passes over, sees nothing special
        mx = 300 + (lt - 9.9) * 130
        d.ellipse([mx - 130, 620, mx + 130, 880], outline=(200, 205, 215, 255), width=16)
        d.line([(mx + 92, 812), (mx + 190, 950)], fill=(200, 205, 215, 255), width=26)

def scene4(img, lt, t):
    img.paste(vgrad(DARK), (0, 0))
    img.paste(GLOW_SOFT, (540 - 260, 780 - 260), GLOW_SOFT)
    d = ImageDraw.Draw(img)
    if lt < 6.5:  # egg -> larva grows, eats from inside
        grow = ss(lt / 6.0)
        hg = make_grain(780, 290, hollow=True,
                        shell=(233 - int(60 * grow), 218 - int(52 * grow), 178 - int(40 * grow), 255))
        paste_rot(img, hg, 540, 800, 0)
        d = ImageDraw.Draw(img)
        if lt < 1.6:
            er = 30
            d.ellipse([540 - er, 800 - er * 0.8, 540 + er, 800 + er * 0.8],
                      fill=(255, 252, 240, 255), outline=(206, 188, 150, 255), width=4)
            cr = 8 + 8 * math.sin(t * 9)
            d.line([(540 - 26, 800 - 20), (540 + 10, 800 + 4)], fill=(120, 96, 60, 255), width=5)
        else:
            draw_larva(d, 520, 810, 46 + 74 * grow)
    elif lt < 9.7:  # nearly hollow shell + pupa
        hg = make_grain(780, 290, hollow=True, shell=(196, 178, 138, 255))
        paste_rot(img, hg, 540, 800, 0)
        d = ImageDraw.Draw(img)
        d.ellipse([452, 726, 628, 876], fill=(168, 122, 74, 255), outline=(120, 84, 46, 255), width=5)
        d.line([(470, 800), (610, 800)], fill=(120, 84, 46, 255), width=5)
    else:  # solid vs hollow side by side
        paste_rot(img, make_grain(430, 160), 300, 740, -8)
        hg = make_grain(430, 160, hollow=True, shell=(206, 188, 148, 255))
        paste_rot(img, hg, 780, 740, 8)
        d = ImageDraw.Draw(img)
        check_mark(d, 300, 980, 48, col=(120, 220, 140, 255))
        pr = 120 + 12 * math.sin(t * 4)
        d.ellipse([780 - pr, 740 - pr * 0.5, 780 + pr, 740 + pr * 0.5],
                  outline=(255, 214, 120, 220), width=6)

def scene5(img, lt, t):
    if lt < 3.5:  # adult bursts out
        img.paste(vgrad(DARK), (0, 0))
        img.paste(GLOW_SOFT, (540 - 260, 780 - 260), GLOW_SOFT)
        hg = make_grain(760, 280, hollow=True, shell=(206, 188, 148, 255))
        paste_rot(img, hg, 540, 820, 0)
        d = ImageDraw.Draw(img)
        hp = ss((lt - 0.8) / 1.4)
        r = 10 + 44 * hp
        d.ellipse([600 - r, 780 - r, 600 + r, 780 + r], fill=(30, 20, 12, 255))
        if hp > 0.5:
            out = ss((lt - 1.8) / 1.4)
            paste_rot(img, WEEVIL_MD, 600 + 130 * out, 690 - 60 * out, -24)
            for i in range(6):
                a = i * 1.05 + 0.4
                rr = 66 + 26 * out
                x = 600 + math.cos(a) * rr; y = 780 + math.sin(a) * rr * 0.6
                d.polygon([(x, y), (x + 14, y + 6), (x + 2, y + 16)], fill=(206, 188, 148, 255))
    elif lt < 7.0:  # cycle repeats
        img.paste(vgrad(WARM), (0, 0))
        d = ImageDraw.Draw(img)
        rice_pile(img, 540, 900, 20, 55, spread=330)
        paste_rot(img, GRAIN, 620, 860, 4)
        paste_rot(img, WEEVIL_MD, 380, 660, 18)
        d = ImageDraw.Draw(img)
        d.ellipse([676, 812, 700, 836], fill=(52, 34, 18, 255))
        d.ellipse([560, 800, 612, 842], fill=(255, 252, 240, 255), outline=(206, 188, 150, 255), width=4)
        # circular arrow (cycle)
        d.arc([700, 380, 990, 670], start=-40, end=210, fill=(214, 90, 40, 255), width=14)
        d.polygon([(712, 420), (676, 486), (748, 486)], fill=(214, 90, 40, 255))
    elif lt < 10.5:  # eggs multiply: hundreds!
        img.paste(vgrad(WARM), (0, 0))
        d = ImageDraw.Draw(img)
        paste_rot(img, WEEVIL_MD, 540, 500, 0)
        n_show = int(4 + (lt - 7.0) / 3.5 * 44)
        rnd = random.Random(3)
        cells = [(150 + (i % 8) * 118, 760 + (i // 8) * 105) for i in range(48)]
        rnd.shuffle(cells)
        for i, (x, y) in enumerate(cells[:n_show]):
            d.ellipse([x - 24, y - 19, x + 24, y + 19], fill=(255, 252, 240, 255),
                      outline=(198, 172, 118, 255), width=3)
    elif lt < 14.0:  # jar fills up fast
        img.paste(vgrad(WARM), (0, 0))
        d = ImageDraw.Draw(img)
        draw_dibba(d, 540, 480, wdt=540, hgt=660, rice_top=610, lid=0.0)
        rice_pile(img, 540, 660, 14, 8, spread=200)
        n = int(2 + (lt - 10.5) / 3.5 * 9)
        rnd = random.Random(17)
        spots = [(540 + rnd.randint(-210, 210), 700 + rnd.randint(0, 330)) for _ in range(11)]
        for i in range(n):
            x, y = spots[i]
            paste_rot(img, WEEVIL_SM, x, y, rnd.randint(-40, 40))
    else:  # hot + wet bazaar sack: they breed faster
        img.paste(vgrad(WARM), (0, 0))
        d = ImageDraw.Draw(img)
        sun(d, 872, 330, 84, pulse=t)
        # jute sack
        d.rounded_rectangle([270, 620, 810, 1180], radius=70, fill=(186, 148, 96, 255),
                            outline=(128, 96, 56, 255), width=8)
        d.rounded_rectangle([270, 620, 810, 720], radius=40, fill=(164, 128, 78, 255))
        rice_pile(img, 540, 660, 12, 61, spread=200)
        paste_rot(img, WEEVIL_SM, 430, 900, -20)
        paste_rot(img, WEEVIL_SM, 640, 1020, 130)
        if lt > 16.2:
            paste_rot(img, WEEVIL_SM, 560, 800, 60)
        # heat waves + droplets
        d = ImageDraw.Draw(img)
        for k in range(3):
            x = 330 + k * 60
            pts = [(x + math.sin(t * 3 + yy * 0.05 + k) * 12, 540 - yy) for yy in range(0, 130, 16)]
            d.line(pts, fill=(226, 120, 60, 200), width=7)
        for k, (x, y) in enumerate([(880, 620), (930, 720), (850, 800)]):
            yy = y + math.sin(t * 2 + k * 2) * 8
            d.polygon([(x, yy - 26), (x - 15, yy + 8), (x + 15, yy + 8)], fill=(90, 160, 220, 255))
            d.ellipse([x - 15, yy - 2, x + 15, yy + 22], fill=(90, 160, 220, 255))

def scene6(img, lt, t):
    if lt < 3.2:  # dry place + tight lid
        img.paste(vgrad(WARM), (0, 0))
        d = ImageDraw.Draw(img)
        draw_dibba(d, 470, 560, wdt=500, hgt=580, rice_top=690, lid=0.0)
        rice_pile(img, 470, 730, 12, 12, spread=180)
        check_mark(d, 838, 640, 56)
        # droplet pushed away with X
        d.polygon([(838, 830), (812, 884), (864, 884)], fill=(90, 160, 220, 255))
        d.ellipse([812, 872, 864, 906], fill=(90, 160, 220, 255))
        big_x(d, 838, 1010, 40)
    elif lt < 6.4:  # sun-drying: weevils flee
        img.paste(vgrad(WARM), (0, 0))
        d = ImageDraw.Draw(img)
        sun(d, 540, 330, 96, pulse=t)
        d.rounded_rectangle([140, 800, 940, 1010], radius=36, fill=(172, 132, 84, 255),
                            outline=(120, 88, 50, 255), width=7)
        rice_pile(img, 540, 880, 22, 71, spread=330)
        flee = ss((lt - 3.4) / 2.6)
        paste_rot(img, WEEVIL_SM, 200 - 130 * flee, 760 - 40 * flee, -150, fade=1 - flee * 0.7)
        paste_rot(img, WEEVIL_SM, 880 + 130 * flee, 760 - 40 * flee, -30, fade=1 - flee * 0.7)
        paste_rot(img, WEEVIL_SM, 540, 700 - 130 * flee, -90, fade=1 - flee * 0.7)
    elif lt < 9.5:  # clean jar, sparkles
        img.paste(vgrad(WARM), (0, 0))
        d = ImageDraw.Draw(img)
        img.paste(GLOW_WARM, (540 - 300, 800 - 300), GLOW_WARM)
        draw_dibba(d, 540, 540, wdt=520, hgt=600, rice_top=680, lid=0.0)
        rice_pile(img, 540, 720, 14, 23, spread=190)
        d = ImageDraw.Draw(img)
        for i, (x, y) in enumerate([(250, 500), (830, 560), (770, 1080), (300, 1150)]):
            r = 16 + 8 * math.sin(t * 4 + i * 1.6)
            d.polygon([(x, y - r * 1.7), (x + r * 0.42, y - r * 0.42),
                       (x + r * 1.7, y), (x + r * 0.42, y + r * 0.42), (x, y + r * 1.7),
                       (x - r * 0.42, y + r * 0.42), (x - r * 1.7, y), (x - r * 0.42, y - r * 0.42)],
                      fill=(255, 226, 120, 255))
        check_mark(d, 540, 1290, 52)
    else:  # end card: question to viewers
        img.paste(vgrad(WARM), (0, 0))
        img.paste(GLOW_WARM, (540 - 300, 720 - 300), GLOW_WARM)
        paste_rot(img, GRAIN, 430, 720, -14)
        paste_rot(img, WEEVIL_MD, 660, 760, 12)
        question_mark(img, 540, 420, 150, fade=0.85 + 0.15 * math.sin(t * 3))

SCENES = [scene1, scene2, scene3, scene4, scene5, scene6]

# ---------------- captions ----------------
def draw_caption(img, text):
    d = ImageDraw.Draw(img)
    f = font(50)
    if d.textlength(text, font=f) <= 960:
        lines = [text]
    else:
        words = text.split()
        lines, cur = [], ''
        for w in words:
            trial = (cur + ' ' + w).strip()
            if d.textlength(trial, font=f) <= 940 or not cur:
                cur = trial
            else:
                lines.append(cur); cur = w
        if cur:
            lines.append(cur)
    lh = 68
    box_h = lh * len(lines) + 36
    y0 = 1560
    ov = Image.new('RGBA', (W, box_h + 20), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([24, 6, W - 24, box_h + 14], radius=30, fill=(12, 10, 8, 168))
    ov.putalpha(ov.split()[3])
    img.paste(ov, (0, y0 - 10), ov)
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        wdt = d.textlength(ln, font=f)
        d.text(((W - wdt) / 2, y0 + 14 + i * lh), ln, font=f, fill=(255, 255, 255, 255))

def caption_at(t):
    lo, hi = 0, len(caps) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        c = caps[mid]
        if t < c['start']:
            hi = mid - 1
        elif t >= c['end']:
            lo = mid + 1
        else:
            return c['text']
    return None

def main():
    outdir = os.path.join(WORK, 'frames')
    os.makedirs(outdir, exist_ok=True)
    total_frames = round(TOTAL * FPS)
    t0 = time.time()
    for fr in range(total_frames):
        t = fr / FPS
        si = 0
        for i in range(6):
            if BOUNDS[i] <= t < BOUNDS[i + 1]:
                si = i
                break
        else:
            si = 5
        img = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        SCENES[si](img, t - BOUNDS[si], t)
        img.paste(vignette(), (0, 0), vignette())
        txt = caption_at(t)
        if txt:
            draw_caption(img, txt)
        img.convert('RGB').save(os.path.join(outdir, f'{fr:05d}.jpg'), quality=88)
        if fr % 240 == 0:
            print(f'frame {fr}/{total_frames} ({time.time() - t0:.0f}s)', flush=True)
    print(f'RENDER_SECONDS {time.time() - t0:.1f} FRAMES {total_frames}')

if __name__ == '__main__':
    main()
