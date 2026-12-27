# Unpacker for X-Ray (CoP) .db archives: header chunk is LZHuf, files are LZO1X (or stored).
# usage: xdb_unpack.py <out dir> <prefix filter (comma list, '' = all)> <archive.db> [...]
#        xdb_unpack.py --list <archive.db>
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lzh_tables import D_CODE, D_LEN

N, F, THRESHOLD = 4096, 60, 2
N_CHAR = 256 - THRESHOLD + F
T = N_CHAR * 2 - 1
R = T - 1
MAX_FREQ = 0x4000


def lzhuf_decode(src):
    pos = [0]
    gb = [0, 0]  # getbuf, getlen

    def getb():
        if pos[0] >= len(src):
            return 0
        c = src[pos[0]]; pos[0] += 1
        return c

    def fill():
        while gb[1] <= 8:
            gb[0] = (gb[0] | (getb() << (8 - gb[1]))) & 0xFFFF
            gb[1] += 8

    def get_bit():
        fill()
        i = gb[0]; gb[0] = (gb[0] << 1) & 0xFFFF; gb[1] -= 1
        return (i & 0x8000) >> 15

    def get_byte():
        fill()
        i = gb[0]; gb[0] = (gb[0] << 8) & 0xFFFF; gb[1] -= 8
        return (i & 0xff00) >> 8

    size = src[0] | src[1] << 8 | src[2] << 16 | src[3] << 24
    pos[0] = 4
    freq = [0] * (T + 1); son = [0] * T; prnt = [0] * (T + N_CHAR + 1)
    for i in range(N_CHAR):
        freq[i] = 1; son[i] = i + T; prnt[i + T] = i
    i, j = 0, N_CHAR
    while j <= R:
        freq[j] = freq[i] + freq[i + 1]; son[j] = i; prnt[i] = prnt[i + 1] = j
        i += 2; j += 1
    freq[T] = 0xffff; prnt[R] = 0

    def reconst():
        j = 0
        for i in range(T):
            if son[i] >= T:
                freq[j] = (freq[i] + 1) // 2; son[j] = son[i]; j += 1
        i, j = 0, N_CHAR
        while j < T:
            f = freq[j] = freq[i] + freq[i + 1]
            k = j - 1
            while f < freq[k]:
                k -= 1
            k += 1
            freq[k + 1:j + 1] = freq[k:j]; freq[k] = f
            son[k + 1:j + 1] = son[k:j]; son[k] = i
            i += 2; j += 1
        for i in range(T):
            k = son[i]
            if k >= T:
                prnt[k] = i
            else:
                prnt[k] = prnt[k + 1] = i

    def update(c):
        if freq[R] == MAX_FREQ:
            reconst()
        c = prnt[c + T]
        while True:
            freq[c] += 1; k = freq[c]
            l = c + 1
            if k > freq[l]:
                l += 1
                while k > freq[l]:
                    l += 1
                l -= 1
                freq[c] = freq[l]; freq[l] = k
                i = son[c]; prnt[i] = l
                if i < T: prnt[i + 1] = l
                j = son[l]; son[l] = i
                prnt[j] = c
                if j < T: prnt[j + 1] = c
                son[c] = j
                c = l
            c = prnt[c]
            if c == 0:
                break

    text = bytearray(b' ' * (N + F))
    out = bytearray()
    r = N - F
    while len(out) < size:
        c = son[R]
        while c < T:
            c = son[c + get_bit()]
        c -= T
        update(c)
        if c < 256:
            out.append(c); text[r] = c; r = (r + 1) & (N - 1)
        else:
            i = get_byte()
            cc = D_CODE[i] << 6
            jj = D_LEN[i] - 2
            while jj:
                i = (i << 1) + get_bit(); jj -= 1
            p = cc | (i & 0x3f)
            i = (r - p - 1) & (N - 1)
            for k in range(c - 255 + THRESHOLD):
                b = text[(i + k) & (N - 1)]
                out.append(b); text[r] = b; r = (r + 1) & (N - 1)
    return bytes(out[:size])


def lzo1x_decompress(src, out_len):
    out = bytearray(); ip = 0
    def copy_match(m_pos, n):
        if m_pos + n <= len(out):
            out.extend(out[m_pos:m_pos + n])
        else:
            for k in range(n):
                out.append(out[m_pos + k])
    state = 'loop'
    t = 0
    if src[0] > 17:
        t = src[0] - 17; ip = 1
        if t < 4:
            state = 'match_next'
        else:
            out.extend(src[ip:ip + t]); ip += t
            state = 'first_literal_run'
    while True:
        if state == 'loop':
            t = src[ip]; ip += 1
            if t >= 16:
                state = 'match'; continue
            if t == 0:
                while src[ip] == 0:
                    t += 255; ip += 1
                t += 15 + src[ip]; ip += 1
            out.extend(src[ip:ip + t + 3]); ip += t + 3
            state = 'first_literal_run'
        if state == 'first_literal_run':
            t = src[ip]; ip += 1
            if t >= 16:
                state = 'match'
            else:
                m_pos = len(out) - (1 + 0x0800) - (t >> 2) - (src[ip] << 2); ip += 1
                copy_match(m_pos, 3)
                state = 'match_done'
        if state == 'match':
            if t >= 64:
                m_pos = len(out) - 1 - ((t >> 2) & 7) - (src[ip] << 3); ip += 1
                copy_match(m_pos, (t >> 5) - 1 + 2)
            elif t >= 32:
                t &= 31
                if t == 0:
                    while src[ip] == 0:
                        t += 255; ip += 1
                    t += 31 + src[ip]; ip += 1
                m_pos = len(out) - 1 - ((src[ip] | src[ip + 1] << 8) >> 2); ip += 2
                copy_match(m_pos, t + 2)
            elif t >= 16:
                m_pos = len(out) - ((t & 8) << 11)
                t &= 7
                if t == 0:
                    while src[ip] == 0:
                        t += 255; ip += 1
                    t += 7 + src[ip]; ip += 1
                m_pos -= (src[ip] | src[ip + 1] << 8) >> 2; ip += 2
                if m_pos == len(out):
                    break
                m_pos -= 0x4000
                copy_match(m_pos, t + 2)
            else:
                m_pos = len(out) - 1 - (t >> 2) - (src[ip] << 2); ip += 1
                copy_match(m_pos, 2)
            state = 'match_done'
        if state == 'match_done':
            t = src[ip - 2] & 3
            if t == 0:
                state = 'loop'; continue
            state = 'match_next'
        if state == 'match_next':
            out.extend(src[ip:ip + t]); ip += t
            t = src[ip]; ip += 1
            state = 'match'
    return bytes(out)


def read_index(path):
    f = open(path, 'rb')
    while True:
        h = f.read(8)
        if len(h) < 8:
            raise ValueError('no file table in ' + path)
        typ, sz = struct.unpack('<II', h)
        if typ & 0x7fffffff == 1:
            data = f.read(sz)
            if typ & 0x80000000:
                data = lzhuf_decode(data)
            break
        f.seek(sz, 1)
    p = 0; files = []
    while p < len(data):
        bs = struct.unpack_from('<H', data, p)[0]; p += 2
        real, comp, crc = struct.unpack_from('<III', data, p)
        name = data[p + 12:p + bs - 4].decode('cp1251')
        ptr = struct.unpack_from('<I', data, p + bs - 4)[0]
        p += bs
        files.append((name, real, comp, ptr))
    return files


def main():
    a = sys.argv[1:]
    if a[0] == '--list':
        for n, real, comp, ptr in read_index(a[1]):
            print(n, real)
        return
    out, prefixes, archives = a[0], [x.lower() for x in a[1].split(',') if x], a[2:]
    count = 0
    for arc in archives:
        f = open(arc, 'rb')
        for name, real, comp, ptr in read_index(arc):
            ln = name.lower()
            if prefixes and not any(ln.startswith(x) for x in prefixes):
                continue
            if real == 0 and comp == 0 and ln.endswith('\\'):
                continue
            f.seek(ptr); raw = f.read(comp)
            data = raw if real == comp else lzo1x_decompress(raw, real)
            assert len(data) == real, (name, len(data), real)
            dst = os.path.join(out, name)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(data)
            count += 1
    print('extracted', count)


if __name__ == '__main__':
    main()
