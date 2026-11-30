"""Embed tools/map/valley-map.json into index.html (ALTMAP, used only with ?map=valley). Then run tools/csp.py.
usage: python3 tools/map/inject-map.py"""
import json, os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
p = os.path.join(ROOT, 'index.html'); h = open(p).read()
d = json.load(open(os.path.join(ROOT, 'tools', 'map', 'valley-map.json')))
keep = {k: d[k] for k in ('w', 'h', 'ipad', 'img', 'territories', 'nodes', 'variants')}
h = re.sub(r'/\*ALTMAP\*/[\s\S]*?/\*/ALTMAP\*/', lambda m: '/*ALTMAP*/' + json.dumps(keep, separators=(',', ':')) + '/*/ALTMAP*/', h, count=1)
open(p, 'w').write(h); print('ALTMAP embedded', len(json.dumps(keep)), 'bytes')
