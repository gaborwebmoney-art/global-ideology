"""Map 1 'Valley and Bay' as game data (prototype, behind ?map=valley; the live map is untouched).
Reads art/tissue/valley.npz (v41 generator), writes tools/map/valley-map.json:
  territories  id -> SVG path in the game's 1024x596 map space
  nodes        id -> [x, y] (deepest point of each tribe's land)
  adj          every land contact with its shared border length
  sea          sea links (islands, short crossings)
  variants     natural: BORDERS = every land contact, TRADE = sea links
               matched: same edge count as the world map (12 borders + 15 trails): the 12 longest land borders,
                        then sea links and the next-longest contacts as barter trails; slivers dropped
usage: python3 tools/map/valley.py"""
import json, os
import numpy as np
from collections import Counter
from scipy.ndimage import distance_transform_edt, binary_dilation, gaussian_filter
from skimage import measure

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
Z = np.load(os.path.join(ROOT, 'art', 'tissue', 'valley.npz'), allow_pickle=True)
lab, land, biome = Z['lab'], Z['land'], Z['biome']
ids = [str(i) for i in Z['ids']]
H0, W0 = lab.shape
SX, SY = 1024 / W0, 596 / H0


def path_of(mask, tol=1.1):
    out = []
    for c in measure.find_contours(np.pad(mask.astype(float), 1), 0.5):
        if len(c) < 8: continue
        c = measure.approximate_polygon(c, tol)
        out.append('M' + 'L'.join(f'{(p[1] - 1) * SX:.1f},{(p[0] - 1) * SY:.1f}' for p in c) + 'Z')
    return ''.join(out)


def main():
    terr, nodes = {}, {}
    for k, tid in enumerate(ids, 1):
        m = gaussian_filter((lab == k).astype(float), 0.8) > 0.5
        terr[tid] = path_of(m)
        d = distance_transform_edt(lab == k)
        y, x = np.unravel_index(np.argmax(d), d.shape)
        nodes[tid] = [round(float(x * SX), 1), round(float(y * SY), 1)]
    c = Counter()
    for dy, dx in ((0, 1), (1, 0)):
        a = lab[:H0 - dy, :W0 - dx]; b = lab[dy:, dx:]
        mm = (a != b) & (a > 0) & (b > 0)
        for x, y in zip(a[mm], b[mm]): c[tuple(sorted((int(x), int(y))))] += 1
    adj = sorted(([ids[a - 1], ids[b - 1], n] for (a, b), n in c.items()), key=lambda t: -t[2])
    # sea links: from each tribe's coast, how far over water to the next tribe (only pairs with no land contact)
    landpair = {tuple(sorted((a, b))) for a, b, _ in adj}
    sea = []
    sea_m = ~land
    best = {}
    for k, tid in enumerate(ids, 1):
        cur = lab == k; seen = {}
        for step in range(1, 221):
            cur = binary_dilation(cur, mask=sea_m | (lab == k))
            touch = binary_dilation(cur) & land & (lab != k)
            for j in np.unique(lab[touch]):
                j = int(j)
                if j and j not in seen: seen[j] = step
        for j, st in seen.items():
            pr = tuple(sorted((tid, ids[j - 1])))
            if pr in landpair: continue
            best[pr] = min(best.get(pr, 1e9), float(st))
    # islands = tribes with no land contact at all
    contact = Counter(); [contact.update([a, b]) for a, b, _ in adj]
    islands = [t for t in ids if contact[t] == 0]
    for isl in islands:
        cands = sorted(((d, pr) for pr, d in best.items() if isl in pr), key=lambda t: t[0])[:2]
        for d, pr in cands: sea.append([pr[0], pr[1], round(d, 1)])
    # plus the shortest crossings between mainland tribes (bays), up to 3, under 60 px
    for pr, d in sorted(best.items(), key=lambda t: t[1]):
        if len([s for s in sea if s[0] not in islands and s[1] not in islands]) >= 3: break
        if any(t in islands for t in pr) or d > 60: continue
        sea.append([pr[0], pr[1], round(d, 1)])
    nat = {'borders': [a[:2] for a in adj], 'trade': [s[:2] for s in sea]}
    top = [a[:2] for a in adj[:12]]
    rest = [a[:2] for a in adj[12:]]
    trade = [s[:2] for s in sea] + rest[:max(0, 15 - len(sea))]
    # every tribe must keep at least one link; add back its longest dropped contact if needed
    have = Counter(); [have.update(e) for e in top + trade]
    for a, b, n in adj[12:]:
        if [a, b] in trade: continue
        if have[a] == 0 or have[b] == 0: trade.append([a, b]); have.update([a, b])
    out = {'w': 1024, 'h': 596, 'ipad': 160, 'img': 'art/tissue/map/valley.webp', 'territories': terr, 'nodes': nodes,
           'adj': adj, 'sea': sea, 'islands': islands,
           'variants': {'natural': nat, 'matched': {'borders': top, 'trade': trade}}}
    p = os.path.join(ROOT, 'tools', 'map', 'valley-map.json')
    json.dump(out, open(p, 'w'), separators=(',', ':'))
    print(p, os.path.getsize(p), 'bytes')
    print('land contacts', len(adj), 'sea links', sea, 'islands', islands)
    print('natural:', len(nat['borders']), 'borders', len(nat['trade']), 'trails')
    print('matched:', len(top), 'borders', len(trade), 'trails; dropped', [a for a in adj[12:] if a[:2] not in trade])


if __name__ == '__main__':
    main()
