# signs drawn as shapes, sharp at any size: part of gen_gw_ui.py (uses its names)
import math
SS = 384                                         # a sign is drawn in a square of -1..1, this many pixels wide


def sign(f):
    """f(draw, k): 255 draws, 0 cuts; k turns -1..1 into pixels"""
    m = Image.new('L', (SS, SS), 0)
    f(ImageDraw.Draw(m), lambda *v: [(x + 1) * SS / 2 for x in v])
    return m


def ring(d, k, x, y, r, c=255):
    d.ellipse(k(x - r, y - r, x + r, y + r), fill=c)


def poly(d, k, pts, c=255):
    p = k(*[v for q in pts for v in q])
    d.polygon(list(zip(p[::2], p[1::2])), fill=c)


def bezier(a, b, c, e, n=24):
    return [tuple((1 - t) ** 3 * a[i] + 3 * (1 - t) ** 2 * t * b[i] + 3 * (1 - t) * t * t * c[i] + t ** 3 * e[i] for i in (0, 1)) for t in (j / n for j in range(n + 1))]


def limb(d, k, x0, y0, x1, y1, t):
    d.line(k(x0, y0, x1, y1), fill=255, width=round(t * SS / 2))
    for x, y in ((x0, y0), (x1, y1)):
        ring(d, k, x, y, t / 2)


def s_radiation(d, k):
    for a in (90, 210, 330):
        d.pieslice(k(-.96, -.96, .96, .96), a - 30, a + 30, fill=255)
    ring(d, k, 0, 0, .32, 0)
    ring(d, k, 0, 0, .19)


def s_chemical(d, k):                            # a flask with bubbles
    poly(d, k, [(-.3, -.9), (.3, -.9), (.3, -.3), (.84, .74), (.7, .94), (-.7, .94), (-.84, .74), (-.3, -.3)])
    poly(d, k, [(-.14, -.72), (.14, -.72), (.14, -.24), (.36, .2), (-.36, .2), (-.14, -.24)], 0)
    d.rounded_rectangle(k(-.44, -.98, .44, -.78), .08 * SS / 2, fill=255)
    for x, y, r in ((-.22, .56, .13), (.24, .68, .1), (.12, .4, .08)):
        ring(d, k, x, y, r, 0)


def s_shock(d, k):
    poly(d, k, [(.24, -.98), (-.58, .14), (-.06, .14), (-.26, .98), (.6, -.24), (.08, -.24)])


def s_fire(d, k):
    poly(d, k, bezier((.04, -.98), (.1, -.5), (.72, -.2), (.68, .38)) + bezier((.68, .38), (.64, .8), (.3, .97), (0, .97)) +
         bezier((0, .97), (-.38, .97), (-.68, .74), (-.68, .34)) + bezier((-.68, .34), (-.68, 0), (-.46, -.14), (-.4, -.42)) +
         bezier((-.4, -.42), (-.22, -.32), (-.18, -.16), (-.16, -.04)) + bezier((-.16, -.04), (.08, -.3), (.12, -.64), (.04, -.98)))
    poly(d, k, bezier((.06, .12), (.1, .34), (.34, .42), (.32, .66)) + bezier((.32, .66), (.3, .84), (.12, .86), (0, .86)) +
         bezier((0, .86), (-.16, .86), (-.32, .8), (-.32, .62)) + bezier((-.32, .62), (-.3, .4), (.04, .4), (.06, .12)), 0)


def s_psi(d, k):                                 # waves around a head
    ring(d, k, 0, -.12, .25)
    d.pieslice(k(-.48, .24, .48, 1.4), 180, 360, fill=255)
    for r in (.62, .93):
        for a in (180, 0):
            d.arc(k(-r, -.12 - r, r, -.12 + r), a - 42, a + 42, fill=255, width=round(.13 * SS / 2))


def s_wound(d, k):                               # three claws
    for x, y0, y1 in ((-.5, -.62, .82), (.02, -.94, .94), (.54, -.78, .62)):
        poly(d, k, bezier((x + .3, y0), (x + .2, y0 + .5), (x + .02, y1 - .5), (x - .28, y1)) + bezier((x - .28, y1), (x - .24, y1 - .6), (x - .06, y0 + .4), (x + .3, y0)))


def s_vest(d, k):
    poly(d, k, [(-.62, -.94), (-.3, -.94), (-.26, -.5), (.26, -.5), (.3, -.94), (.62, -.94), (.64, -.36), (.86, -.1), (.84, .92), (-.84, .92), (-.86, -.1), (-.64, -.36)])
    d.rectangle(k(-.86, .2, .86, .28), fill=0)
    d.rectangle(k(-.04, .28, .04, .92), fill=0)


def s_run(d, k):
    ring(d, k, .3, -.76, .2)
    for q in ((.12, -.4, -.1, .14, .32), (.14, -.42, .46, -.16, .15), (.46, -.16, .74, -.34, .15), (.08, -.44, -.32, -.42, .15), (-.32, -.42, -.52, -.12, .15),
              (-.06, .16, .3, .38, .19), (.3, .38, .2, .86, .17), (-.12, .16, -.34, .56, .19), (-.34, .56, -.78, .6, .17)):
        limb(d, k, *q)


def s_blood(d, k):
    poly(d, k, bezier((0, -.96), (.18, -.5), (.62, -.08), (.62, .34)) + bezier((.62, .34), (.62, .72), (.34, .94), (0, .94)) +
         bezier((0, .94), (-.34, .94), (-.62, .72), (-.62, .34)) + bezier((-.62, .34), (-.62, -.08), (-.18, -.5), (0, -.96)))
    d.arc(k(-.4, 0, .4, .74), 100, 170, fill=0, width=round(.11 * SS / 2))


def s_power(d, k):                               # leave the window
    d.arc(k(-.84, -.76, .84, .92), -52, 232, fill=255, width=round(.2 * SS / 2))
    limb(d, k, 0, -.82, 0, -.02, .2)


SIGN = {n: sign(f) for n, f in (('radiation', s_radiation), ('chemical', s_chemical), ('shock', s_shock), ('fire', s_fire), ('psi', s_psi),
                                ('wound', s_wound), ('vest', s_vest), ('run', s_run), ('blood', s_blood), ('power', s_power))}


def stamp(im, name, cx, cy, w, h, col=LIGHT + (225,)):
    """the sign over the picture, its middle at cx, cy"""
    x, y = round(cx - w / 2), round(cy - h / 2)
    m = SIGN[name].resize((round(w), round(h)), Image.BOX).point(lambda v: v * col[3] // 255)
    top = Image.new('RGBA', m.size, col[:3] + (0,))
    top.putalpha(m)
    im.paste(Image.alpha_composite(im.crop((x, y, x + m.width, y + m.height)), top), (x, y))


def badge(w, h, name, col, fill=(5, 7, 8, 235), line=90, part=.5):
    """a round badge with a sign"""
    im = Image.new('RGBA', (w * K, h * K), col + (0,))
    ImageDraw.Draw(im).ellipse([2 * K, 2 * K, (w - 2) * K, (h - 2) * K], fill=fill, outline=col + (line,), width=round(1.4 * K))
    im = shrink(im, w, h)
    stamp(im, name, w / 2, h / 2, w * part, h * part, col + (235,))
    return im


GREEN = (124, 190, 112)
SENSORS = (('radiation', 'chemical', 'shock', 'fire'), ('psi', 'wound', 'vest', 'run'))


def condition(im, x0, y0, sx, sy, dy=0, bars=False):
    """tracks, signs and the two badges of the condition block; its markup is in units, sx and sy are pixels in one"""
    def track(x, y, w, t):
        top = segments(round(w * sx), max(5, round(t * sy)), 7.5 if bars else 5, on=False, gap=2 if bars else 1)
        p = (round(x0 + x * sx), round(y0 + (y - t / 2) * sy))
        im.paste(Image.alpha_composite(im.crop((p[0], p[1], p[0] + top.width, p[1] + top.height)), top), p)
    track(11, 39 + dy, 171, 5)
    for x, n in ((189, 'blood'), (229, 'radiation')):
        b = badge(round(36 * sx), round(45 * sy), n, (120, 125, 122), line=130)
        p = (round(x0 + x * sx), round(y0 + 7 * sy))
        im.paste(Image.alpha_composite(im.crop((p[0], p[1], p[0] + b.width, p[1] + b.height)), b), p)
    for x, names in zip((12, 139), SENSORS):
        for i, n in enumerate(names):
            y = 82 + 28 * i
            track(x + 19, y, 98, 5)
            stamp(im, n, x0 + (x + 7) * sx, y0 + y * sy, 12.8 * sx, 17 * sy)
