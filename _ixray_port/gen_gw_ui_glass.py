# the look of every part: dirty lined glass in dark metal, cracks, warm lamps at the sides of what is chosen
# (the main menu of Call of Pripyat). Part of gen_gw_ui.py (uses its names); the dirt comes from CoP's own atlases.
# Everything is drawn in pixels of a 1920x1080 screen, u times larger, then squeezed into its place in the atlas:
# the windows are written for 1024x768 and get stretched back by the game.
import math, random
import numpy as np

SCREEN = (1.875, 1.40625)                        # a pixel of an atlas on the screen, wide and high
LAMP, METAL = (255, 182, 56), 33                 # colour of the light, brightness of the metal (0..255)
CLEAR_K = 0.68                                   # how much of the old opacity is left: less - more transparent
PANE = (10, 13, 12)
_hint = Image.open(textures['ixcop/ui_ui_actor_hint_wnd.dds']).convert('RGBA').crop((522, 482, 982, 880))
_mp = Image.open(textures['ixcop/ui_ui_actor_mp_screen.dds']).convert('RGBA').crop((20, 42, 700, 280)).convert('L')
_a = np.asarray(_hint).astype(np.float32)[..., 3]
DIRT = Image.fromarray((np.clip((_a - np.median(_a) - 12) / 70, 0, 1) * 255).astype(np.uint8))      # dark splashes
DUST = _mp                                       # scratches and stains
count = [0]


def piece(im, w, h, r, k=1.0):
    """a random part of a texture, w x h"""
    im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.BICUBIC)
    if r.random() < .5:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    f = max(w / im.width, h / im.height, 1)
    im = im.resize((math.ceil(im.width * f), math.ceil(im.height * f)), Image.BICUBIC)
    x, y = r.randint(0, im.width - w), r.randint(0, im.height - h)
    return np.asarray(im.crop((x, y, x + w, y + h))).astype(np.float32)


class Sheet:
    """colour and opacity as floats, drawn over one after another"""
    def __init__(self, w, h):
        self.c, self.a = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)
        self.w, self.h = w, h

    def over(self, col, al):
        """col: one colour or a picture; al: 0..1, a number or a picture"""
        al = np.broadcast_to(np.asarray(al, np.float32), self.a.shape)
        out = al + self.a * (1 - al)
        k = np.divide(al, out, out=np.zeros_like(al), where=out > 0)[..., None]
        self.c = self.c * (1 - k) + np.asarray(col, np.float32) * k
        self.a = out

    def pic(self, im, x=0, y=0):
        full = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0))
        full.paste(im, (x, y))
        a = np.asarray(full).astype(np.float32)
        self.over(a[..., :3], a[..., 3] / 255)

    def light(self, g):
        """light of a lamp: 0..1, white-hot near 1.4"""
        t = np.clip(g, 0, 1.4)
        stops = ((0, .12, .4, .8, 1.15, 1.4), (214, 232, 250, 255, 255, 255), (128, 150, 186, 218, 240, 250), (24, 30, 46, 84, 164, 216))
        self.over(np.stack([np.interp(t, stops[0], c) for c in stops[1:]], -1), np.clip(g, 0, 1) ** .85)

    def image(self):
        a = np.concatenate([self.c, self.a[..., None] * 255], -1)
        return Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8), 'RGBA')


def fit(im, w, h):
    """to the size of its place, without dark rims"""
    if im.size == (w, h):
        return im
    p = np.asarray(im).astype(np.float32)
    al = p[..., 3:] / 255
    ch = [Image.fromarray(c).resize((w, h), Image.LANCZOS if im.width > w * 1.05 or im.height > h * 1.05 else Image.BICUBIC)
          for c in (p[..., 0] * al[..., 0], p[..., 1] * al[..., 0], p[..., 2] * al[..., 0], al[..., 0])]
    c = [np.asarray(x) for x in ch]
    A = np.clip(c[3], 0, 1)
    out = np.stack([np.clip(c[i] / np.maximum(A, .004), 0, 255) for i in range(3)] + [A * 255], -1)
    return Image.fromarray(np.clip(out + .5, 0, 255).astype(np.uint8), 'RGBA')


def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return xx, yy


def cloud(w, h, size, r, octaves=4, stretch=1.0):
    """soft noise 0..1 with spots of about this size; stretch: taller than wide"""
    g = np.random.default_rng(r.randint(0, 1 << 30))
    out, k, total = np.zeros((h, w), np.float32), 1.0, 0
    for _ in range(octaves):
        a, b = max(2, math.ceil(h / (size * stretch)) + 2), max(2, math.ceil(w / size) + 2)
        out += k * np.asarray(Image.fromarray(g.random((a, b)).astype(np.float32)).resize((w, h), Image.BICUBIC))
        total += k
        k, size = k * .55, max(1.5, size / 2.1)
    return np.clip((out / total - .5) * 2.1 + .5, 0, 1)


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def scratches(w, h, r, n, u=1.0, longest=150):
    """0..1: thin scratches in bundles, as if something was dragged over it"""
    im = Image.new('L', (w * 2, h * 2), 0)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, an = r.uniform(0, w), r.uniform(0, h), r.gauss(-.6, .55)
        for _ in range(r.choice([1, 1, 2, 3, 5, 8])):
            L, a = r.uniform(.12, 1) ** 2 * longest * u, an + r.uniform(-.08, .08)
            q, bend, al = [(x + r.gauss(0, 9 * u), y + r.gauss(0, 7 * u))], r.uniform(-.05, .05), r.uniform(28, 150)
            for i in range(7):
                q.append((q[-1][0] + math.cos(a) * L / 7, q[-1][1] + math.sin(a) * L / 7))
                a += bend
            for i in range(7):                   # it starts and ends lightly
                d.line([v * 2 for v in q[i] + q[i + 1]], fill=int(al * math.sin((i + .7) / 7.4 * math.pi)), width=1 if r.random() < .8 else 2)
    return np.asarray(im.resize((w, h), Image.BOX)).astype(np.float32) / 255


def wear(s, r, u=1.0, k=1.0, e=None):
    """years in the Zone: rubbed dull places, dried stains, streaks, dirt in the corners, scratches"""
    w, h = s.w, s.h
    big = min(1.0, min(w, h) / (150 * u))
    rim = np.exp(-np.clip(e, 0, None) / (60 * u))
    low, fine = cloud(w, h, 170 * u, r), cloud(w, h, 9 * u, r, 3)
    s.over((118, 128, 120), smooth(low, .38, .85) * (.55 + .45 * fine) * .17 * k)                      # rubbed dull
    photo = piece(DUST, w, h, r, 1.3 * u)
    photo = np.clip((photo - photo.mean()) / (photo.std() + 1) * .5 + .35, 0, 1)                      # a real dirty screen
    spot = smooth(cloud(w, h, 150 * u, r, 5) + rim * .10, .62, .86)
    s.over((150, 158, 142), np.clip(spot * (.25 + photo * .5 + (fine - .5) * .7), 0, 1) * .30 * k * (.4 + .6 * big))    # dried stains
    s.over((150, 158, 148), photo ** 2 * .13 * k)
    run = smooth(cloud(w, h, 15 * u, r, 3, 26), .56, .86) * smooth(cloud(w, h, 210 * u, r, 2), .35, .75)
    s.over((132, 138, 122), run * .11 * k)                                                           # streaks of rain
    s.over((9, 9, 6), smooth(cloud(w, h, 15 * u, r, 3, 20), .60, .9) * .18 * k)
    g = rim * 1.0 + cloud(w, h, 42 * u, r, 5) * .62
    s.over((13, 12, 8), smooth(g, .74, 1.12) * .72 * k)                                               # dirt grown in from the frame
    s.over((86, 78, 56), smooth(g, .66, .9) * (1 - smooth(g, .9, 1.15)) * smooth(fine, .4, .8) * .28 * k)
    n = max(1, round(w * h / (15000 * u * u)))
    s.over((188, 198, 188), scratches(w, h, r, n, u) * .70 * k)
    s.over((0, 0, 0), scratches(w, h, r, max(1, n // 2), u, 90) * .5 * k)


def metal(s, mask, r, base=METAL, u=1.0, plain=False):
    """metal where the mask is, with a light upper edge; plain: it can be repeated"""
    m = np.asarray(mask).astype(np.float32) / 255
    w, h = s.w, s.h
    v = np.full((h, w), float(base), np.float32)
    if not plain:
        t = piece(DUST, w, h, r, 1.2 * u)
        g = np.random.default_rng(r.randint(0, 1 << 30))
        v += (t - t.mean()) * .55 + g.normal(0, 2.2, (h, w)) + np.linspace(4, -4, h)[:, None]
    if s.a.max() > 0 and not plain:              # its shadow on the glass
        sh = Image.new('L', mask.size, 0)
        sh.paste(mask, (0, round(2 * u)))
        s.over((0, 0, 0), np.asarray(sh.filter(ImageFilter.GaussianBlur(4 * u))) / 255 * .5)
    s.over(np.stack([v * .98, v * 1.02, v], -1), m)
    n = max(1, round(u))

    def edge(dx, dy):
        q = np.zeros_like(m)
        q[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
        return np.clip(m - q, 0, 1)
    s.over((150, 158, 154), edge(0, n) * .5)
    s.over((112, 118, 115), edge(n, 0) * .3)
    s.over((0, 0, 0), edge(0, -n) * .8)
    s.over((0, 0, 0), edge(-n, 0) * .6)
    if plain or min(w, h) < 24:
        return
    # age: rust, soot, paint rubbed off at the edges, scratches
    soft = np.asarray(mask.filter(ImageFilter.GaussianBlur(2.2 * u))).astype(np.float32) / 255
    near = np.clip((1 - soft) * 2.2, 0, 1)
    grain, spots = cloud(w, h, 5 * u, r, 2), cloud(w, h, 34 * u, r, 4)
    s.over((0, 0, 0), m * smooth(cloud(w, h, 60 * u, r, 4), .5, .85) * .38)
    s.over((58, 42, 29), m * smooth(spots + near * .12, .62, .92) * (.2 + .8 * grain) * .62)
    s.over((140, 140, 132), m * near * smooth(cloud(w, h, 13 * u, r, 3), .56, .84) * .45)
    s.over((150, 152, 146), m * scratches(w, h, r, max(2, round((w + h) / (70 * u))), u, 26) * .75)


def rivets(s, points, r):
    im = Image.new('RGBA', (s.w * 3, s.h * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x, y in points:
        x, y = x * 3, y * 3
        q = r * 3
        d.ellipse((x - q - 3, y - q - 3, x + q + 3, y + q + 3), fill=(8, 9, 9, 255))
        d.ellipse((x - q, y - q, x + q, y + q), fill=(54, 58, 56, 255))
        d.arc((x - q, y - q, x + q, y + q), 180, 300, fill=(140, 146, 142, 255), width=3)
        d.line((x - q * .6, y + q * .3, x + q * .6, y - q * .3), fill=(14, 15, 15, 255), width=3)
    s.pic(im.resize((s.w, s.h), Image.BOX))


def crack(s, cx, cy, R, r, rays=8, hole=0, u=1.0, power=1.0):
    """a web of cracks around a point; hole: a piece of the glass is missing"""
    S = 2
    im = Image.new('RGBA', (s.w * S, s.h * S), (190, 202, 194, 0))
    d = ImageDraw.Draw(im)

    def ln(a, b, al):
        al = int(min(255, al * power))
        w = max(1, round(1.5 * u))
        d.line([a[0] * S + S * u, a[1] * S + S * u, b[0] * S + S * u, b[1] * S + S * u], fill=(0, 0, 0, al), width=w)
        d.line([a[0] * S, a[1] * S, b[0] * S, b[1] * S], fill=(196, 208, 200, al), width=w)
    out = []
    for i in range(rays):
        an = (i + r.uniform(-.48, .48)) / rays * math.tau
        L = R * r.choice([.14, .22, .3, .5, .75, 1.15])
        k = max(4, int(L / (12 * u)))
        x, y, p = cx, cy, []
        for j in range(k + 1):
            p.append((x, y))
            an += r.uniform(-.16, .16)
            x, y = x + math.cos(an) * L / k, y + math.sin(an) * L / k
        out.append(p)
        for j in range(k):
            ln(p[j], p[j + 1], 170 * (1 - j / k) ** .6 + 20)
        if r.random() < .6 and k > 5:
            q, b = p[k // 2], an + r.choice([-1, 1]) * r.uniform(.5, .9)
            ln(q, (q[0] + math.cos(b) * L * .3, q[1] + math.sin(b) * L * .3), 80)
    for i in range(rays):
        A, B = out[i], out[(i + 1) % rays]
        for j in range(1, min(len(A), len(B), 7)):
            if r.random() < .40 / (1 + .5 * j):
                m = ((A[j][0] + B[j][0]) / 2 + r.uniform(-3, 3) * u, (A[j][1] + B[j][1]) / 2 + r.uniform(-3, 3) * u)
                ln(A[j], m, 125 - 12 * j)
                ln(m, B[j], 125 - 12 * j)
    s.pic(im.resize((s.w, s.h), Image.BOX))
    if hole:
        pts, q0 = [], 1
        for i in range(26):
            q0 = q0 * .45 + r.uniform(.55, 1.25) * .55
            pts.append(((cx + math.cos(i / 26 * math.tau) * hole * q0 * 1.25) * S, (cy + math.sin(i / 26 * math.tau) * hole * q0 * .8) * S))
        m = Image.new('L', (s.w * S, s.h * S), 0)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        s.a *= 1 - np.asarray(m.resize((s.w, s.h), Image.BOX)) / 255
        im = Image.new('RGBA', m.size, (6, 8, 7, 0))
        d = ImageDraw.Draw(im)
        d.line(pts + pts[:1], fill=(6, 8, 7, 255), width=round(4 * u))
        d.line([(x + 2, y + 3) for x, y in pts + pts[:1]], fill=(160, 174, 166, 255), width=round(1.6 * u))
        s.pic(im.resize((s.w, s.h), Image.BOX))


def lamps(s, x0, y0, x1, y1, power=1.0, reach=70.0, core=5.0, sides='lr'):
    """a bulb behind the metal at the ends of a box: a white-hot spot, its light spreads, dies away and shows the dust"""
    xx, yy = grid(s.w, s.h)
    h, mid = y1 - y0, (y0 + y1) / 2
    reach = min(max(reach, h * .9), (x1 - x0) * (.62 if len(sides) > 1 else 1.1))
    lit = s.c.mean(-1) / 255 * s.a                # what is light on the glass catches the light
    dust = np.clip(.80 + (lit - lit.mean()) * 2.4, .5, 1.5)
    dy = yy + .5 - mid
    out = np.clip(np.abs(dy) - h / 2, 0, None)
    g = np.zeros_like(xx)
    for side in sides:
        d = xx + .5 - x0 if side == 'l' else x1 - xx - .5
        t = np.clip(d / reach, 0, 1)
        fan = np.exp(-(dy / (h * (.30 + .42 * t))) ** 2)
        far = (1 / (1 + (t * 4.2) ** 2) - .054) / .946 * (1 - t) ** .6
        hot = np.exp(-(np.clip(d, 0, None) / max(2.2, core * 1.15)) ** 2 - (dy / (h * .27)) ** 2)
        g = np.maximum(g, np.where(d < 0, 0, far * fan * dust * .84 + hot * .95))
    s.light(g * power * np.exp(-out / 2.5))


def halo(s, x0, y0, x1, y1, power, size, sides='lr'):
    """the same light on the metal around the bulb"""
    xx, yy = grid(s.w, s.h)
    g = np.zeros_like(xx)
    for side in sides:
        d = np.hypot(xx + .5 - (x0 if side == 'l' else x1), (yy + .5 - (y0 + y1) / 2) * .62)
        g = np.maximum(g, np.exp(-(d / size) ** 1.25))
    rim = np.minimum(np.minimum(xx, s.w - 1 - xx), np.minimum(yy, s.h - 1 - yy))
    s.over((255, 176, 62), np.clip(g - .06, 0, 1) * power * np.clip(rim / (size * .5), 0, 1))


def lines(s, y0, y1, period, x0=0, x1=None, alpha=.27):
    x1 = s.w if x1 is None else x1
    a, b = np.zeros_like(s.a), np.zeros_like(s.a)
    y = y0 + period / 2
    while y < y1:
        for q, al, dst in ((y, alpha, a), (y + 1, alpha * .13, b)):
            i, f = int(q), q - int(q)
            for row, k in ((i, 1 - f), (i + 1, f)):
                if 0 <= row < s.h and row < y1:
                    dst[row, x0:x1] += al * k
        y += period
    s.over((0, 0, 0), np.clip(a, 0, 1))
    s.over((200, 220, 210), np.clip(b, 0, 1))


def pane(w, h, alpha, r, u=1.0, plain=False, period=7, dirt=.8, frame=0):
    """the glass itself; plain: without anything that shows where it is repeated"""
    s = Sheet(w, h)
    s.over(PANE, alpha)
    if plain:
        return s
    xx, yy = grid(w, h)
    e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) - frame
    s.over((96, 112, 104), np.clip(1 - yy / (h * .5 + 1), 0, 1) ** 1.5 * .10)
    if min(w, h) > 26:
        wear(s, r, u, min(1.0, dirt ** 1.8 * 1.05), e)
    s.over((112, 124, 116), np.clip(piece(DUST, w, h, r, 1.6 * u) - 34, 0, 120) / 255 * .42)
    s.over((4, 6, 5), piece(DIRT, w, h, r, 1.1 * u) / 255 * np.clip(1.15 - e / (90 * u), .3, 1) * dirt * .75)
    s.over((0, 0, 0), np.clip(1 - e / (34 * u), 0, 1) ** 1.6 * .42)
    lines(s, 0, h, period * u)
    return s


def border(w, h, t, big, k=2):
    """mask of the metal; big: thick corners and a step in the middle, as in CoP"""
    m = Image.new('L', (w * k, h * k), 0)
    d = ImageDraw.Draw(m)
    W, H, t = w * k, h * k, t * k
    c = t if big else t / 2
    d.polygon([(c, 0), (W - c, 0), (W, c), (W, H - c), (W - c, H), (c, H), (0, H - c), (0, c)], fill=255)
    if big:
        T, B, q = t * 1.7, t * 1.45, t * 2
        d.polygon([(t, T + q * .6), (t + q * .5, T + q * .6), (t + q * 1.1, T), (W * .36, T), (W * .36 + t, T + t * .7), (W * .64 - t, T + t * .7), (W * .64, T),
                   (W - t - q * 1.1, T), (W - t - q * .5, T + q * .6), (W - t, T + q * .6), (W - t, H - B - q * .6), (W - t - q * .5, H - B - q * .6),
                   (W - t - q * 1.1, H - B), (W * .62, H - B), (W * .62 - t, H - B - t * .5), (W * .38 + t, H - B - t * .5), (W * .38, H - B),
                   (t + q * 1.1, H - B), (t + q * .5, H - B - q * .6), (t, H - B - q * .6)], fill=0)
    else:
        d.polygon([(t, 2 * t), (2 * t, t), (W - 2 * t, t), (W - t, 2 * t), (W - t, H - 2 * t), (W - 2 * t, H - t), (2 * t, H - t), (t, H - 2 * t)], fill=0)
    return m.resize((w, h), Image.BOX)


def glass(w, h, alpha=.6, t=5, big=False, u=1.0, cracks=(), lamp=0, sides='lr', seed=None, dirt=.8, period=7, lamp_box=None, base=METAL, lift=0):
    """a pane in its frame. cracks: (x, y, radius, hole) in parts of the size; lamp: 0..1"""
    count[0] += 1
    r = random.Random(seed if seed is not None else w * 7919 + h * 31 + count[0])
    t = max(1.5, t * u)
    s = pane(w, h, alpha, r, u, period=period, dirt=dirt, frame=t)
    if lift:
        s.over((150, 176, 168), np.linspace(1, 0, h)[:, None] ** 1.6 * lift)
    for x, y, R, hole in cracks:
        crack(s, x * w, y * h, R * u, r, hole=hole * u, u=u)
    if lamp:
        x0, y0, x1, y1 = lamp_box or (t, t + u, w - t, h - t - u)
        lamps(s, x0, y0, x1, y1, lamp, 80 * u, 5 * u, sides)
    m = border(w, h, t, big)
    keep = np.asarray(border(w, h, 0.01, False)).astype(np.float32) / 255
    if t >= 2:                                   # the glass ends where the metal ends
        c = Image.new('L', (w * 2, h * 2), 0)
        q = (t if big else t / 2) * 2
        ImageDraw.Draw(c).polygon([(q, 0), (2 * w - q, 0), (2 * w, q), (2 * w, 2 * h - q), (2 * w - q, 2 * h), (q, 2 * h), (0, 2 * h - q), (0, q)], fill=255)
        keep = np.asarray(c.resize((w, h), Image.BOX)).astype(np.float32) / 255
    s.a *= keep
    metal(s, m, r, base, u)
    if lamp:
        halo(s, x0, y0, x1, y1, .5 * lamp, max(6 * u, min(24 * u, (y1 - y0) * .42)), sides)
    s.a *= keep
    if big:
        rivets(s, [(x, y) for x in (t * 1.6, w - t * 1.6) for y in (t * 1.35, h - t * 1.25)], max(2.2 * u, t * .32))
    return s


def flat(w, h, radius=8, fill=BG + (232,), line=LIGHT + (34,), lw=1.0, corners=None):
    return old_rounded(w, h, radius, fill, line, lw, corners)


def rounded(w, h, radius=8, fill=BG + (232,), line=LIGHT + (34,), lw=1.0, corners=None, scale=None):
    """the old plates by their meaning: a window, a box in it, a mark of what is chosen, a plain strip"""
    if w < 14 or h < 9 or not line:
        return flat(w, h, radius, fill, line, lw, corners)
    sx, sy = scale or SCREEN
    W, H = max(8, round(w * sx)), max(8, round(h * sy))
    r = random.Random(W * 131 + H)
    if fill[:3] == GOLD or (fill[3] == 0 and line[:3] == GOLD):       # under something that is chosen: only light and clamps
        s = Sheet(W, H)
        s.over((150, 176, 168), np.linspace(1, .25, H)[:, None] * .16 * (fill[3] > 0))
        lamps(s, 0, 1, W, H - 1, min(1, line[3] / 170), 60, 4)
        e = Image.new('L', (W, H), 255)
        ImageDraw.Draw(e).rectangle((1, 1, W - 2, H - 2), fill=0)
        s.over(LAMP, np.asarray(e) / 255 * line[3] / 255 * .8)
        return fit(s.image(), w, h)
    if fill[3] == 0:                             # a frame around a picture
        s = Sheet(W, H)
        metal(s, border(W, H, 4, False), r)
        return fit(s.image(), w, h)
    a = fill[3] / 255 * CLEAR_K
    big = radius >= 10 and min(W, H) > 300
    if big:
        c = [(.90, .88, min(W, H) * .30, 0)] + ([(.02, .60, min(W, H) * .16, 0)] if W * H > 450000 else [])
        return fit(glass(W, H, a, 11 if min(W, H) > 460 else 8, True, cracks=c).image(), w, h)
    c = [(r.choice([.06, .94]), r.choice([.1, .9]), min(W, H) * .42, 0)] if min(W, H) > 120 and r.random() < .4 else []
    t = 6 if min(W, H) > 110 else 4 if min(W, H) > 40 else 3
    return fit(glass(W, H, a, t, cracks=c, dirt=.8 if min(W, H) > 60 else .5, period=7 if H > 60 else 5).image(), w, h)


def tiled(w, h, x0, x1, y0, y1, fill, line, t=5):
    """a window from pieces: what lies between x0..x1 and y0..y1 is repeated, so nothing there may differ. Pixels of the screen"""
    t = max(2, min(t, x0 - 1, y0 - 1, w - x1 - 1, h - y1 - 1)) if line else 0
    r = random.Random(w * 31 + h)
    s = pane(w, h, fill[3] / 255 * (CLEAR_K + .08), r, plain=True)
    mid = max(1, y1 - y0)
    p = mid / max(1, round(mid / 6))
    lines(s, y0 - math.ceil(y0 / p) * p, h, p)
    if t:
        m = border(w, h, t, False)
        c = Image.new('L', (w * 2, h * 2), 0)
        ImageDraw.Draw(c).polygon([(t, 0), (2 * w - t, 0), (2 * w, t), (2 * w, 2 * h - t), (2 * w - t, 2 * h), (t, 2 * h), (0, 2 * h - t), (0, t)], fill=255)
        keep = np.asarray(c.resize((w, h), Image.BOX)).astype(np.float32) / 255
        s.a *= keep
        metal(s, m, r, METAL + 4, plain=True)
        s.a *= keep
    return s.image()


def bar(w, h, hot=False, vertical=False):
    """the box of a scroll bar: a piece of metal, warm under the cursor"""
    s = Sheet(w, h)
    m = Image.new('L', (w, h), 255)
    metal(s, m, random.Random(1), 66, plain=True)
    if hot:
        s.over(LAMP, .45)
    return s.image()


def key(w, h, state, bulb=None, scale=None):
    """a button. e - normal, h - under the cursor, t - pressed or chosen, d - disabled"""
    sx, sy = scale or SCREEN
    W, H = max(10, round(w * sx)), max(8, round(h * sy))
    small = W < 70
    s = glass(W, H, {'e': .62, 'h': .58, 't': .5, 'd': .4}[state], 3 if H < 44 else 4, lamp={'e': 0, 'h': .5, 't': 1, 'd': 0}[state], period=5, dirt=.45,
              seed=W * 31 + H, base=METAL + 8, lift={'e': .05, 'h': .10, 't': .20, 'd': 0}[state], lamp_box=None if not small else (3, 4, W - 3, H - 4))
    if bulb is not None:
        lit(s, 17, H / 2, min(6.5, H * .24), bulb)
    if state == 'd':
        s.a *= .6
    return fit(s.image(), w, h)


def lit(s, x, y, r, on, power=1.0):
    """a round lamp in a metal socket"""
    k = 4
    n = int(r + 5)
    x0, y0 = int(x) - n, int(y) - n
    im = Image.new('RGBA', (2 * n * k, 2 * n * k), (20, 22, 21, 0))
    d = ImageDraw.Draw(im)
    cx, cy = (x - x0) * k, (y - y0) * k

    def dot(q, col, dx=0, dy=0):
        d.ellipse((cx + dx * k - q * k, cy + dy * k - q * k, cx + dx * k + q * k, cy + dy * k + q * k), fill=col)
    dot(r + 2.6, (7, 8, 8, 255))
    dot(r + 1.6, (76, 81, 78, 255))
    dot(r + .4, (12, 13, 13, 255))
    dot(r, (222, 146, 34, 255) if on else (31, 35, 33, 255))
    if on:
        dot(r * .72, (250, 190, 74, 255))
    dot(r * .34, (255, 240, 196, 255) if on else (84, 91, 87, 255), -r * .28, -r * .3)
    s.pic(im.resize((2 * n, 2 * n), Image.BOX), x0, y0) if x0 >= 0 and y0 >= 0 else s.pic(im.resize((2 * n, 2 * n), Image.BOX).crop((max(0, -x0), max(0, -y0), 2 * n, 2 * n)), max(0, x0), max(0, y0))
    if on:
        xx, yy = grid(s.w, s.h)
        d2 = np.hypot(xx + .5 - x, yy + .5 - y)
        rim = np.minimum(np.minimum(xx, s.w - 1 - xx), np.minimum(yy, s.h - 1 - yy))
        s.over(LAMP, np.where(d2 > r + 1.5, np.exp(-(d2 - r - 1.5) / (r * .8)) * .38 * power, 0) * np.clip(rim / max(1, r * .9), 0, 1))


def segments(w, h, step, on=None, gap=2, u=1.0):
    """lit cells of a bar, white: the markup colours them; on=None, or the dark cells under them"""
    xx, yy = grid(w, h)
    cell = np.where(xx % step < step - gap, 1.0, 0.0)
    prof = .62 + .38 * np.exp(-(((yy + .5) / h - .38) / .27) ** 2)
    s = Sheet(w, h)
    if on is None:
        s.over(np.repeat((prof * 255)[..., None], 3, 2), cell)
    else:
        s.over((5, 6, 6), .8)
        s.over((44, 50, 47), cell * .8 * prof)
    return s.image()


# the pieces above take the place of the flat ones
class Atlas(Atlas):
    def frame(self, base, **kv):
        P = {s: self.get(base + '_' + s) for s in ('lt', 't', 'rt', 'l', 'back', 'r', 'lb', 'b', 'rb')}
        if not (P['lt'] and P['rb'] and P['back']):
            return
        lw, rw, th, bh = P['lt'][2], P['rt'][2], P['lt'][3], P['lb'][3]
        mh, tw = max(P['l'][3], P['back'][3]), max(P['t'][2], P['back'][2])
        fill, line = kv.get('fill', BG + (232,)), kv.get('line', LIGHT + (34,))
        if line and fill[:3] == GOLD:
            im = flat(lw + tw + rw, th + mh + bh, **kv)
        else:
            im = tiled(lw + tw + rw, th + mh + bh, lw, lw + tw, th, th + mh, fill, line)
        at = {'lt': (0, 0), 't': (lw, 0), 'rt': (lw + tw, 0), 'l': (0, th), 'back': (lw, th), 'r': (lw + tw, th),
              'lb': (0, th + mh), 'b': (lw, th + mh), 'rb': (lw + tw, th + mh)}
        for s, (x, y) in at.items():
            if P[s]:
                self.put(P[s], im.crop((x, y, x + P[s][2], y + P[s][3])))

    def strip(self, base, vertical=False, pad=0, **kv):
        b, m, e = (self.get(base + '_' + s) for s in ('b', 'back', 'e'))
        if not (b and m and e):
            return
        k, o = (3, 2) if vertical else (2, 3)
        size = [0, 0]
        size[k - 2] = b[k] + m[k] + e[k]
        size[o - 2] = max(b[o], m[o], e[o])
        fill, line = kv.get('fill', BG + (232,)), kv.get('line', LIGHT + (34,))
        w, h = size[0] - (2 * pad if vertical else 0), size[1] - (0 if vertical else 2 * pad)
        n0, n1 = b[k], b[k] + m[k]
        if pad and (fill[:3] == GOLD or fill[3] > 90):
            top = bar(w, h, fill[:3] == GOLD, vertical)
        elif not line and fill[:3] == GOLD:      # a chosen line of a list
            s = Sheet(w, h)
            s.over((150, 176, 168), .13)
            lamps(s, 0, 1, w, h - 1, .75, 46, 4) if n0 >= 20 and size[0] - n1 >= 20 else s.over(LAMP, .16)
            top = s.image()
        elif not line or fill[3] == 0 or fill[:3] == GOLD or min(w, h) < 8:
            top = flat(w, h, **kv)
        elif vertical:
            top = tiled(w, h, 8, w - 8, n0, n1, fill, line, 4)
        else:
            top = tiled(w, h, n0, n1, 5, h - 5, fill, line, 3)
        im = Image.new('RGBA', size, BG + (0,))
        im.paste(top, (pad, 0) if vertical else (0, pad))
        at = 0
        for r in (b, m, e):
            self.put(r, im.crop((0, at, r[2], at + r[3]) if vertical else (at, 0, at + r[2], r[3])))
            at += r[k]

    def state(self, q, s, r=5, inset=(0, 0), bulb=None):
        im = Image.new('RGBA', q[2:], BG + (0,))
        im.paste(key(q[2] - 2 * inset[0], q[3] - 2 * inset[1], s, bulb), inset)
        self.put(q, im)

    def check(self, base, size=16):
        """a lamp that is on or off; its place is taken from the old picture"""
        for s in 'dthe':
            r, b = self.spot('%s_%s' % (base, s))
            if not r:
                continue
            _, common = self.spot(base + '_e')
            b = common or b or (0, 0, r[2], r[3])
            W, H = round(r[2] * SCREEN[0]), round(r[3] * SCREEN[1])
            p = Sheet(W, H)
            q = min(size * 1.2, W, H) / 2 - 3
            lit(p, (b[0] + b[2]) / 2 * SCREEN[0], (b[1] + b[3]) / 2 * SCREEN[1], q, s == 't')
            if s == 'd':
                p.a *= .5
            elif s == 'h':
                p.over((255, 210, 120), (p.a > .5) * .16)
            self.put(r, fit(p.image(), r[2], r[3]))


def lined(w, h, alpha, period=5):
    """a pane without edges: neighbours of the same height continue it"""
    s = Sheet(w, h)
    s.over(PANE, alpha)
    lines(s, 0, h, period)
    return s.image()
