# Unpacks .db / .xdb archives of Call of Pripyat and Anomaly (header LZHUF, files LZO1X). Standard library only.
# usage: python xdb.py <archive> <out dir>      as a module: Xdb(path).names, Xdb(path).read(name)
import os, re, struct, sys, zlib

N, F, THRESHOLD, MAX_FREQ = 4096, 60, 2, 0x4000
CHARS = 256 - THRESHOLD + F
T = CHARS * 2 - 1
R = T - 1
D_CODE = [c for n, w, first in ((1, 32, 0), (3, 16, 1), (8, 8, 4), (12, 4, 12), (24, 2, 24), (16, 1, 48))
          for c in range(first, first + n) for _ in range(w)]
D_LEN = [n for n, w in ((3, 32), (4, 48), (5, 64), (6, 48), (7, 48), (8, 16)) for _ in range(w)]


def lzhuf(src):
    size = struct.unpack_from('<I', src)[0]
    bits, nbits, pos = 0, 0, 4
    freq, son, prnt = [1] * CHARS + [0] * (T + 1 - CHARS), [i + T for i in range(CHARS)] + [0] * (T - CHARS), [0] * (T + CHARS + 1)
    for i in range(CHARS):
        prnt[i + T] = i
    i = 0
    for j in range(CHARS, R + 1):
        freq[j], son[j], prnt[i], prnt[i + 1] = freq[i] + freq[i + 1], i, j, j
        i += 2
    freq[T], prnt[R] = 0xffff, 0

    def get(n):
        nonlocal bits, nbits, pos
        while nbits < n:
            bits = bits << 8 | (src[pos] if pos < len(src) else 0)
            pos, nbits = pos + 1, nbits + 8
        nbits -= n
        v = bits >> nbits
        bits &= (1 << nbits) - 1
        return v

    out, buf, r = bytearray(), bytearray(b' ' * (N - F) + bytes(F)), N - F
    while len(out) < size:
        c = son[R]
        while c < T:
            c = son[c + get(1)]
        c -= T
        if freq[R] == MAX_FREQ:
            leaves = [((freq[i] + 1) // 2, son[i]) for i in range(T) if son[i] >= T]
            freq[:T], son[:] = [f for f, _ in leaves] + [0] * (T - CHARS), [s for _, s in leaves] + [0] * (T - CHARS)
            i = 0
            for j in range(CHARS, T):
                f, k = freq[i] + freq[i + 1], j - 1
                while f < freq[k]:
                    k -= 1
                k += 1
                freq[k + 1:j + 1], son[k + 1:j + 1] = freq[k:j], son[k:j]
                freq[k], son[k] = f, i
                i += 2
            for i in range(T):
                k = son[i]
                prnt[k] = i
                if k < T:
                    prnt[k + 1] = i
        p = prnt[c + T]
        while True:
            freq[p] += 1
            k, l = freq[p], p + 1
            if k > freq[l]:
                while k > freq[l + 1]:
                    l += 1
                freq[p], freq[l] = freq[l], k
                i, j = son[p], son[l]
                for node, up in ((i, l), (j, p)):
                    prnt[node] = up
                    if node < T:
                        prnt[node + 1] = up
                son[l], son[p], p = i, j, l
            p = prnt[p]
            if p == 0:
                break
        if c < 256:
            out.append(c)
            buf[r] = c
            r = r + 1 & N - 1
        else:
            i = get(8)
            back = D_CODE[i] << 6
            for _ in range(D_LEN[i] - 2):
                i = i << 1 | get(1)
            i = r - (back | i & 63) - 1
            for k in range(c - 255 + THRESHOLD):
                b = buf[i + k & N - 1]
                out.append(b)
                buf[r] = b
                r = r + 1 & N - 1
    return bytes(out)


def lzo1x(src, size):
    out, i, state = bytearray(), 0, 0
    if src[0] > 17:
        n = src[0] - 17
        out += src[1:1 + n]
        i, state = 1 + n, min(n, 4)
    while True:
        t = src[i]
        i += 1
        if t < 16 and state == 0:
            if t == 0:
                while src[i] == 0:
                    t += 255
                    i += 1
                t += 15 + src[i]
                i += 1
            out += src[i:i + t + 3]
            i, state = i + t + 3, 4
            continue
        if t >= 64:
            n, d, s = (t >> 5) + 1, (src[i] << 3) + (t >> 2 & 7) + 1, t & 3
            i += 1
        elif t >= 16:
            mask = 31 if t >= 32 else 7
            n = t & mask
            if n == 0:
                while src[i] == 0:
                    n += 255
                    i += 1
                n += mask + src[i]
                i += 1
            n, w = n + 2, src[i] | src[i + 1] << 8
            i, s, d = i + 2, w & 3, (w >> 2) + 1
            if t < 32:
                d += ((t & 8) << 11) + 0x3fff
                if d == 0x4000:
                    break
        else:
            n, d, s = (3, (src[i] << 2) + (t >> 2) + 0x801, t & 3) if state == 4 else (2, (src[i] << 2) + (t >> 2) + 1, t & 3)
            i += 1
        p = len(out) - d
        if p < 0:
            raise ValueError('bad lzo data')
        out += out[p:p + n] if n <= d else (out[p:] * (n // d + 1))[:n]
        out += src[i:i + s]
        i, state = i + s, s
    if len(out) != size:
        raise ValueError('lzo: %d bytes instead of %d' % (len(out), size))
    return bytes(out)


class Xdb:
    def __init__(self, path):
        self.path, self.names, o, head = path, {}, 0, None
        with open(path, 'rb') as f:
            end = f.seek(0, 2)
            while o + 8 <= end:
                f.seek(o)
                i, s = struct.unpack('<2I', f.read(8))
                if i & 0x7fffffff == 1:
                    head = f.read(s)
                    if i >> 31:
                        head = lzhuf(head)
                o += 8 + s
        o = 0
        while o + 2 <= len(head):
            n = struct.unpack_from('<H', head, o)[0]
            real, packed, crc = struct.unpack_from('<3I', head, o + 2)
            name = head[o + 14:o + n - 2].decode('cp1251').lower()
            ptr = struct.unpack_from('<I', head, o + n - 2)[0]
            if real:
                self.names[name] = ptr, packed, real, crc
            o += 2 + n

    def read(self, name):
        ptr, packed, real, crc = self.names[name]
        with open(self.path, 'rb') as f:
            f.seek(ptr)
            b = f.read(packed)
        if packed != real:
            b = lzo1x(b, real)
        if zlib.crc32(b) != crc and zlib.crc32(b[:packed]) != crc:
            self.bad = getattr(self, 'bad', 0) + 1
        return b


if __name__ == '__main__':
    a = Xdb(sys.argv[1])
    for n in a.names:
        if '..' in re.split(r'[\\/]', n) or ':' in n or n.startswith('\\'):
            sys.exit('bad name in the archive: ' + n)
        p = os.path.join(sys.argv[2], *n.split('\\'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(a.read(n))
    print(len(a.names), 'files,', getattr(a, 'bad', 0), 'with another checksum')
