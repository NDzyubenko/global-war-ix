# reads the [gw_hand] trace of autotest_hold: how firmly the hand holds the grip in each phase and how fast it moves
import sys, re
HOLD = (-.030, -.062, -.036)      # the palm in the hold pose
phase, rows, order = None, {}, []
for l in open(sys.argv[1], encoding='cp1251', errors='replace'):
    m = re.search(r'\[gw_hand\] phase (\S+) (\S+)', l)
    if m: phase = (m[1], m[2]); order.append(phase); rows[phase] = []; continue
    m = re.search(r'\[gw_hand\] t (\d+) dt (\S+) state (\d+) weight (\S+) want (\S+) hand (\S+) (\S+) (\S+)', l)
    if m and phase: rows[phase].append([float(x) for x in m.groups()])
gun = None
for p in order:
    r = rows[p]
    if not r or p[1] == 'end': continue
    if p[0] != gun: gun = p[0]; print(gun)
    pos = [[x[5+k]+(HOLD[k]-x[5+k])*(x[3]*x[3]*(3-2*x[3])) for k in range(3)] for x in r]
    v = max([sum((a-b)**2 for a, b in zip(q, s))**.5/max(x[1], 1e-3) for q, s, x in zip(pos[1:], pos, r[1:])] or [0])
    vo = max([sum((a-b)**2 for a, b in zip(q[5:], s[5:]))**.5/max(q[1], 1e-3) for q, s in zip(r[1:], r)] or [0])
    ch = [r[0][3]]
    for x in r:
        if abs(x[3]-ch[-1]) >= .5: ch.append(x[3])
    print('  %-8s frames %4d weight %.2f..%.2f end %.2f swings %d  hand speed %.1f m/s (animation alone %.1f)' % (p[1], len(r), min(x[3] for x in r), max(x[3] for x in r), r[-1][3], len(ch)-1, v, vo))
