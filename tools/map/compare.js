// Balance comparison for a map swap: every start x seeds x level x bot style, on the map chosen by GI_MAP/GI_MAPV.
// usage: [GI_MAP=valley GI_MAPV=matched] node -r ./tools/map/map-patch.js tools/map/compare.js [seedsPerStart]
// prints one JSON line: per level and bot: win %, median win week, Tablet ratified %, timeouts; per start win %.
const path = require('path');
const S = require(path.join(__dirname, '..', '..', 'sim.js'));
const { play, BUILDS } = require(path.join(__dirname, '..', '..', 'v10-bot.js'));
const N = +(process.argv[2] || 4);
const win = r => r.over === 'win' || r.over === 'collapse';
const med = a => { const b = a.slice().sort((x, y) => x - y); return b.length ? b[b.length >> 1] : 0; };
const out = { map: process.env.GI_MAP || 'world', variant: process.env.GI_MAP ? (process.env.GI_MAPV || 'matched') : '-', n: N, levels: {} };
for (const level of (process.env.GI_LEVELS || 'casual,normal,brutal').split(',')) {
  const L = {};
  for (const sharp of [true, false]) {
    const rs = []; const per = {};
    for (const c of S.COUNTRIES) {
      let w = 0, t = 0;
      for (const b of Object.keys(BUILDS)) for (let k = 1; k <= N; k++) {
        const r = play(c.id, k * 101 + 7, { rush: true, level, v10t: Object.assign({}, (require(path.join(__dirname, '..', '..', 'sim.js')).LEVELS || {})[level] ? {} : {}, process.env.GI_V10T ? JSON.parse(process.env.GI_V10T) : {}) }, b, sharp);
        rs.push(r); t++; if (win(r)) w++;
      }
      per[c.id] = Math.round(100 * w / t);
    }
    const ww = rs.filter(win);
    L[sharp ? 'sharp' : 'casual'] = { win: Math.round(100 * ww.length / rs.length), winWkMed: med(ww.map(r => r.week)),
      ratified: Math.round(100 * rs.filter(r => r.ratAt).length / rs.length), timeouts: rs.filter(r => r.over === 'timeout').length, games: rs.length, perStart: per };
  }
  out.levels[level] = L;
}
console.log(JSON.stringify(out));
