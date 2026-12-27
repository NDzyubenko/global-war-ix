# Loading screens: GW's level pictures (675x332 inside a black mask with round corners, blue) as full-screen ones.
# usage: gen_gw_loading.py <GW gamedata> <out layer>
import io, os, struct, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageChops, ImageFilter, ImageMath

SRC, OUT = os.path.join(sys.argv[1], 'textures', 'intro'), os.path.join(sys.argv[2], 'textures', 'intro')
W, H = 1600, 900
FOURCC = {70: b'DXT1', 71: b'DXT1', 72: b'DXT1', 73: b'DXT3', 74: b'DXT3', 75: b'DXT3', 76: b'DXT5', 77: b'DXT5', 78: b'DXT5'}
OTHER = {'intro_predban_1.dds': 'intro_predban_4.dds'}      # a poster of a faction that is not in the war any more


def load(name):
    b = open(os.path.join(SRC, name), 'rb').read()
    if b[84:88] == b'DX10':                      # Pillow does not know every DXGI number
        b = b[:84] + FOURCC[struct.unpack('<I', b[128:132])[0]] + b[88:128] + b[148:]
    im = Image.open(io.BytesIO(b)).convert('RGBA')
    return im.crop(im.getchannel('A').point(lambda v: 255 if v > 128 else 0).getbbox()).convert('RGB')


RAMP = ((8, 10, 12), (56, 60, 60), (138, 136, 126), (226, 216, 192))    # dark cold shadows, warm light: the tones of the interface


def one(args):
    name, box, side = args
    im = load(OTHER.get(name, name)).crop(box).convert('L')
    im = ImageMath.lambda_eval(lambda a: a['convert'](a['min'](a['float'](a['p']) * 255 / a['m'], 255), 'L'), p=im, m=side)
    hist, left, top = im.histogram(), im.width * im.height * .005, 255
    while top > 64 and left > 0:                 # every picture gets the same range of light
        left -= hist[top]
        top -= 1
    lut = [[], [], []]
    for v in range(256):
        x = min(v / top, 1) ** .82 * 3
        k = min(int(x), 2)
        for c in range(3):
            lut[c].append(round(RAMP[k][c] + (RAMP[k + 1][c] - RAMP[k][c]) * (x - k)))
    im = im.resize((W // 2, H // 2), Image.LANCZOS).filter(ImageFilter.MedianFilter(3)).resize((W, H), Image.BICUBIC).filter(ImageFilter.UnsharpMask(4, 90, 2))
    dark = Image.radial_gradient('L').resize((W, H)).point(lambda v: round(255 - max(0, v - 90) * 1.05))
    im = ImageChops.multiply(im, dark)
    im = ImageChops.add(im, Image.effect_noise((W, H), 9), 1, -128)
    Image.merge('RGB', [im.point(t) for t in lut]).save(os.path.join(OUT, name), pixel_format='DXT1')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    names = sorted(n for n in os.listdir(SRC) if n.lower().startswith('intro_') and n.lower().endswith('.dds'))
    pics = [load(n) for n in names]
    w, h = pics[0].size
    # the mask is the same everywhere: what is left of the light on average near the edges
    mean, n = None, 0
    for p in pics:
        p = p.resize((w, h)).convert('L')
        hist = p.histogram()
        if sum(i * c for i, c in enumerate(hist)) / w / h > 25:
            p, n = p.convert('F'), n + 1
            mean = p if mean is None else ImageMath.lambda_eval(lambda a: a['a'] + a['b'], a=mean, b=p)
    mean = mean.point(lambda v: v * (1 / n) + 0)
    rows = mean.crop((w // 4, 0, w - w // 4, h)).resize((1, h), Image.BOX).resize((w, h))
    side = ImageMath.lambda_eval(lambda a: a['convert'](a['max'](a['min'](a['m'] / (a['r'] + 1) * 255, 255), 90), 'L'), m=mean, r=rows)
    side = side.filter(ImageFilter.GaussianBlur(2))
    cw = round(w * .82)
    ch = min(h, round(cw * H / W))
    box = ((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h - ch) // 2 + ch)
    print('pictures', w, h, 'taken', box)
    with ProcessPoolExecutor(6) as ex:
        list(ex.map(one, [(n, box, side.crop(box)) for n in names]))
    print('gen_gw_loading: %d pictures' % len(names))
