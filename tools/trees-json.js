// Export the technique trees (relationship-maps-trees.js) and the skill map's links
// (relationship-maps-skills.js) as JSON for the Balance RPG game: node tools/trees-json.js out.json
const fs = require('fs'), path = require('path');
global.$ = () => null; global.document = { querySelectorAll: () => [] };
global.localStorage = { getItem: () => null, setItem: () => {} };
const read = f => fs.readFileSync(path.join(process.env.TREES_DIR || path.join(__dirname, '..'), f), 'utf8');
const SKSEED = new Function(read('relationship-maps-skills.js') + ';return SK_SEED')();
global.SK = SKSEED;
const TR = new Function(read('relationship-maps-trees.js') + ';return TR')();
const out = { source: 'Art-Assets relationship-maps-trees.js and relationship-maps-skills.js', abilities: SKSEED.abilities, techniques: {} };
for (const [t, br] of Object.entries(TR)) {
  const v = SKSEED.techniques[t] || [[], [], []];
  out.techniques[t] = { professions: [...v[0], ...v[1]], trains: v[2], branches: {} };
  for (const [b, sk] of Object.entries(br)) out.techniques[t].branches[b] = sk.map(x => ({ skill: x.s, does: x.does, items: x.i, map: x.m, can: x.a, needs: x.n }));
}
fs.writeFileSync(process.argv[2] || 'techniques.json', JSON.stringify(out, null, 1));
console.log(Object.keys(out.techniques).length, 'techniques');
