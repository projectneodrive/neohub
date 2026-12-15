import sys, os, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
t = ET.parse(sys.argv[1]).getroot()
got = {}
for n in t.find('nets'):
    name = n.get('name')
    for x in n.findall('node'):
        got[(x.get('ref'), x.get('pin'))] = name
def norm(nm):  # strip hierarchical prefix
    return nm.split('/')[-1]
exp = {}
for p in D.PARTS:
    if p.get('virtual'): continue
    for pin, net in p['pins'].items():
        exp[(p['ref'], pin)] = net
bad = 0
# group nets: expected net -> set of nodes, got net -> set of nodes; check partition equality
from collections import defaultdict
E = defaultdict(set); G = defaultdict(set)
for k, v in exp.items():
    if v: E[v].add(k)
    else:
        g = got.get(k)
        if g and not g.startswith('unconnected'): print('expected NC but', k, g); bad += 1
for k, v in got.items():
    if not v.startswith('unconnected'): G[v].add(k)
gsets = {frozenset(v): k for k, v in G.items()}
for net, nodes in E.items():
    if frozenset(nodes) not in gsets:
        bad += 1
        cands = {got.get(n) for n in nodes}
        print('MISMATCH', net, sorted(nodes)[:6], '->', cands)
    elif norm(gsets[frozenset(nodes)]) != net:
        print('name', net, '->', gsets[frozenset(nodes)])
missing = [k for k in exp if k not in got]
print('missing nodes', missing[:10])
print('nets expected', len(E), 'got', len(G), 'bad', bad)
