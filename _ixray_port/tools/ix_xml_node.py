# Put IX's copy of one top-level xml node into GW's file of the same name.
# usage: python ix_xml_node.py <IX ui dir> <GW ui dir> <node>[:attr=value,...] <file> [<file> ...]
import os, re, sys
ix_dir, gw_dir, node = sys.argv[1:4]
node, _, attrs = node.partition(':')
attrs = [a.split('=', 1) for a in attrs.split(',') if a]
pat = re.compile(r'<%s\b.*?</%s>' % (node, node), re.S)
for name in sys.argv[4:]:
    gp, ip = os.path.join(gw_dir, name), os.path.join(ix_dir, name)
    if not os.path.exists(ip): ip = os.path.join(ix_dir, name.replace('_16.xml', '.xml'))
    if not (os.path.exists(gp) and os.path.exists(ip)): continue
    g = open(gp, encoding='cp1251', errors='replace', newline='').read()
    m = pat.search(open(ip, encoding='cp1251', errors='replace', newline='').read())
    if not m or not pat.search(g): continue
    block = m.group(0)
    for k, v in attrs:
        block = re.sub(r'^(<%s\b[^>]*?\b%s=")[^"]*"' % (node, k), lambda mm: mm.group(1) + v + '"', block, count=1)
    g = pat.sub(lambda _: block, g, count=1)
    open(gp, 'w', encoding='cp1251', errors='replace', newline='').write(g)
    print(f'ix_xml_node: {name} <{node}> from IX')
