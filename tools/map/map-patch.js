// Swap the map graph for bots (prototype). Loads with node -r, before sim.js is required:
//   GI_MAP=valley GI_MAPV=matched node -r ./tools/map/map-patch.js v10-balance-bot.js 4 sharp,casual
// GI_MAPV = matched (default) | natural. Without GI_MAP nothing changes.
// Mutates COUNTRIES x/y, BORDERS and TRADE in place, the same way the browser does with ?map=valley.
const Module = require('module');
const fs = require('fs');
const path = require('path');

function applyMap(sim, trade, data, variant) {
  const v = data.variants[variant];
  if (!v) throw new Error('unknown map variant ' + variant);
  sim.COUNTRIES.forEach(c => { const n = data.nodes[c.id]; if (n) { c.x = n[0]; c.y = n[1]; } });
  sim.BORDERS.splice(0, sim.BORDERS.length, ...v.borders.map(e => e.slice()));
  trade.splice(0, trade.length, ...v.trade.map(e => e.slice()));
}

if (process.env.GI_MAP) {
  const data = JSON.parse(fs.readFileSync(path.join(__dirname, process.env.GI_MAP + '-map.json'), 'utf8'));
  const variant = process.env.GI_MAPV || 'matched';
  const orig = Module._extensions['.js'];
  Module._extensions['.js'] = function (m, filename) {
    if (path.basename(filename) !== 'sim.js') return orig(m, filename);
    const src = fs.readFileSync(filename, 'utf8') + '\n;module.exports.__TRADE = TRADE;\n';
    m._compile(src, filename);
    applyMap(m.exports, m.exports.__TRADE, data, variant);
  };
}
module.exports = { applyMap };
