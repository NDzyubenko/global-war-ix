# GW has oggs whose comment header is split into two packets (bad lacing from an old X-Ray comment tool):
# old libvorbis played them, IX's rejects them (OV_EBADHEADER / OV_ENOTVORBIS) -> silence.
# Usage: fix_ogg_headers.py <sounds dir> <out dir>  writes repaired copies under out dir, same relative paths.
import os, struct, sys

T = []
for i in range(256):
    r = i << 24
    for _ in range(8):
        r = ((r << 1) ^ 0x04c11db7) & 0xffffffff if r & 0x80000000 else (r << 1) & 0xffffffff
    T.append(r)


def crc(data):
    c = 0
    for x in data:
        c = ((c << 8) & 0xffffffff) ^ T[((c >> 24) & 0xff) ^ x]
    return c


def pages(b):
    i = 0
    while i + 27 <= len(b) and b[i:i + 4] == b'OggS':
        nseg = b[i + 26]
        segs = b[i + 27:i + 27 + nseg]
        L = 27 + nseg + sum(segs)
        yield b[i:i + L]
        i += L


def page_packets(p):
    """(list of (bytes, complete)) for one page"""
    nseg = p[26]; segs = p[27:27 + nseg]; o = 27 + nseg; out = []; cur = b''
    for s in segs:
        cur += p[o:o + s]; o += s
        if s < 255:
            out.append((cur, True)); cur = b''
    if cur:
        out.append((cur, False))
    return out


def make_page(hdr_type, granule, serial, seq, packets):
    lacing = b''
    body = b''
    for pk in packets:
        n = len(pk)
        lacing += b'\xff' * (n // 255) + bytes([n % 255])
        body += pk
    assert len(lacing) <= 255
    h = b'OggS\x00' + bytes([hdr_type]) + struct.pack('<qIII', granule, serial, seq, 0) + bytes([len(lacing)]) + lacing
    pg = bytearray(h + body)
    pg[22:26] = struct.pack('<I', crc(pg))
    return bytes(pg)


def fix(b):
    pgs = list(pages(b))
    if sum(len(p) for p in pgs) != len(b) or len(pgs) < 3:
        return None
    # header packets: read packets until the setup packet is complete
    pk = []; cur = b''; used = 0
    for p in pgs:
        used += 1
        for data, done in page_packets(p):
            cur += data
            if done:
                pk.append(cur); cur = b''
        if any(x[:7] == b'\x05vorbis' for x in pk) and not cur:
            break
    if len(pk) == 3 or not pk or pk[0][:7] != b'\x01vorbis':
        return None            # healthy (or not vorbis at all)
    si = next((i for i, x in enumerate(pk) if x[:7] == b'\x05vorbis'), None)
    if si is None or pk[1][:7] != b'\x03vorbis':
        return None
    comment = b''.join(pk[1:si])
    setup = pk[si]
    if len(pk) != si + 1:
        return None            # audio data on a header page: leave it
    serial = struct.unpack('<I', pgs[0][14:18])[0]
    out = [make_page(2, 0, serial, 0, [pk[0]]), make_page(0, 0, serial, 1, [comment, setup])]
    seq = 2
    for p in pgs[used:]:
        pg = bytearray(p)
        pg[18:22] = struct.pack('<I', seq); seq += 1
        pg[22:26] = b'\0\0\0\0'
        pg[22:26] = struct.pack('<I', crc(pg))
        out.append(bytes(pg))
    return b''.join(out)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    n = 0
    for root, _, files in os.walk(src):
        for f in files:
            if not f.lower().endswith('.ogg'):
                continue
            p = os.path.join(root, f)
            with open(p, 'rb') as fh:
                b = fh.read()
            r = fix(b)
            if r:
                o = os.path.join(dst, os.path.relpath(p, src))
                os.makedirs(os.path.dirname(o), exist_ok=True)
                with open(o, 'wb') as fh:
                    fh.write(r)
                n += 1
    print('fixed oggs:', n)


if __name__ == '__main__':
    main()
