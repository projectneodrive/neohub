import json, sys
from shapely.geometry import Polygon, box
g = json.load(open(sys.argv[1]))
polys = {r: Polygon(p[0]) for r, p in g["courtyards"].items() if p}
refs = sorted(polys)
B = box(0, 0, 110, 54)
for i, a in enumerate(refs):
    if not B.contains(polys[a]): print("outside", a, polys[a].bounds)
    for b in refs[i+1:]:
        if polys[a].intersection(polys[b]).area > 1e-4: print("overlap", a, b, round(polys[a].intersection(polys[b]).area, 3))
print("checked", len(refs))
