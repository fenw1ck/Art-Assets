/* Technique trees (proposal, 10 Dec 2026): each technique splits into branches, the different ways of
   doing it (Navigation: by magnetism, by the stars, by landmarks and maps, by lights, by reading the sea),
   and each branch is a short chain of specific skills. A skill says what it lets you do and what it
   unlocks: items (i:), map areas and routes (m:), actions (a:), and what it needs from another technique
   (n:). Skills are grounded in how the craft really works, then fitted to Balance's world.

   Points: each technique level gives one point; a technique tops out at level 10, and has about 13
   skills, so a player chooses branches. Within a branch, skills unlock in order. Teachers, books and the
   codex can grant a skill without a point. A skill that needs another technique's skill (n:) is where
   professions overlap.

   Line format: 'Skill|what it does|tags' with tags separated by ';' */
const TREES={
 'Navigation':{
  'By magnetism':[
   'Lodestone needle|a needle stroked on lodestone and floated in a bowl finds north|i:Lodestone;i:Needle bowl;a:the map shows north',
   'Compass|a pivoted needle in a box: your heading anywhere above ground|i:Compass;a:the minimap shows your heading;n:Fire and heat › Forge heat',
   'Dip needle|a needle that tips toward iron below: ore under your feet|i:Dip needle;a:ore veins hint in the mines;m:the iron seams of the mines',
   'Deviation card|correct the compass near iron and starmetal|i:Deviation card;a:the compass works deep in the mines and aboard iron ships'],
  'By the stars':[
   'Pole star|north at night from the one star that does not move|a:travel by night without a compass',
   'Noon sun and quadrant|your latitude from the sun\'s height at noon|i:Quadrant;a:the world map marks your latitude row',
   'Star chart|the constellations through the year|i:Star chart;m:the night crossings',
   'Sextant and chronometer|latitude and longitude at sea: your exact position|i:Sextant;i:Chronometer;m:the open sea and the far coasts;n:Fire and heat › Lenses;n:Measuring and mixing › Scales'],
  'By landmarks and maps':[
   'Cairns|stack stones to mark a way you can find again|i:Cairn;a:place your own map pins',
   'Survey|pace and sight a road as you walk it|i:Surveyor\'s chain;m:each road\'s next map section is drawn as you walk it',
   'Mapmaking|draw, copy and sell maps|i:Blank map;i:Ink;a:give or sell a map; m:a shared map opens its area for friends',
   'Lead line|sound the depth from a boat|i:Lead line;m:shallow harbours and the river mouth'],
  'By lights and signals':[
   'Beacon fire|a fire on a high place that guides you home|a:light a beacon to see your way back;n:Fire and heat › Kindling',
   'Lighthouse keeping|tend a lighthouse lamp and lens|m:each lit lighthouse opens its stretch of coast as a fast route;n:Fire and heat › Lenses',
   'Lanterns and flags|signal ships and fliers|i:Signal lantern;i:Signal flags;a:call a boat or a pilot to you',
   'Dead reckoning|speed, heading and time: sail through fog|i:Log line;i:Traverse board;a:travel in fog and at night'],
  'By reading the sea':[
   'Swells|feel the ocean swell to hold a course without tools|a:steer by the swell at sea',
   'Homing birds|land birds fly home at dusk|a:land lies where the birds fly at dusk;n:Reading animals › Tracks',
   'Currents and tides|ride the current, cross at low water|m:the tidal passages, open at low tide;n:Weather reading › Tides']},
 'Knots and rope':{
  'Knots':[
   'Square knot and bowline|the two knots everyone needs|a:tie bundles: carry 5 logs as one load',
   'Hitches|clove and timber hitches to drag and tie off|i:Drag rope;a:drag logs and crates',
   'Bends|join two ropes into one|a:longer ropes for deeper shafts',
   'Fancy knots|knotwork that sells|i:Knotwork mat;i:Lanyard;a:sell knotwork at market'],
  'Rope making':[
   'Twine|twist plant fibre into twine|i:Twine;n:Growing › Soil reading',
   'Laid rope|three strands laid at the rope walk|i:Rope;m:the rope walk at Good Road',
   'Splicing|eye and long splices: rope that never fails|i:Spliced line;a:ropes no longer break',
   'Hawser|ship\'s cable|i:Hawser;a:large ships can dock and tow'],
  'Lifting and climbing':[
   'Climbing rope|climb trees, cliffs and shafts|i:Climbing rope;m:cliff ledges and tree platforms',
   'Block and tackle|pulleys: lift twice your weight|i:Pulley block;a:lift heavy stones and crates',
   'Rigging|mend and set a ship\'s rigging|a:repair masts and yards',
   'Windlass|a winding drum to raise loads from deep shafts|i:Windlass;m:the deep mine lifts;n:Joinery and building › Barns'],
  'Nets and lashings':[
   'Netting|knot a net|i:Fishing net;i:Net bag;n:Mending and stitching › Net mending',
   'Lashing|bind poles: rafts and scaffolds|i:Raft;m:river crossings by raft',
   'Rope bridge|span a gorge|m:rope bridges open the far side of gorges']},
 'Edges':{
  'Sharpening':[
   'Whetstone|keep an edge|i:Whetstone;a:tools dull more slowly',
   'Strop and hone|a finer edge|a:one fewer swing to fell or mine',
   'Grinding wheel|reshape a notched blade|i:Grinding wheel;a:repair chipped tools;n:Joinery and building › Pegs and joints',
   'Master edge|tools never dull below half|a:tools hold half their edge forever'],
  'Knife work':[
   'Filleting|clean cuts: more from each fish and carcass|a:more from each fish and harvest',
   'Whittling and carving|spoons, bowls, pegs|i:Wooden spoon;i:Bowl;i:Peg',
   'Pruning cuts|cut just above the bud|a:prune without harm;n:Growing › Pruning'],
  'Tools for the job':[
   'Axe and felling notch|a notch decides where the tree falls|i:Felling axe;a:choose which way a tree falls',
   'Scythe|mow a whole row in one stroke|i:Scythe;a:mow hay and grain by the row',
   'Ice saw|cut ice blocks clean|i:Ice saw;m:the ice cuts at Coldspot',
   'Peat spade|cut peat turves|i:Peat spade;m:the peat bogs'],
  'Fine cutting':[
   'Chisel|cut stone and wood to a line|i:Chisel;a:carve stone',
   'Lapidary|grind and facet gems|i:Faceting wheel;a:cut raw gems into jewels',
   'Engraving|cut fine lines in metal|i:Graver;a:sign and decorate your work']},
 'Fire and heat':{
  'Hearth':[
   'Kindling|fires light first time|i:Flint and steel',
   'Banked fire|fires last the night|a:a fire that keeps until morning',
   'Heat control|simmer, sear, roast|a:cook dishes that need steady heat',
   'Smokehouse fire|a cool smoky fire|n:Preserving food › Smoking'],
  'Fuel':[
   'Charcoal clamp|wood burned slowly under earth|i:Charcoal;a:hot fuel for forges',
   'Peat fuel|dried turves|i:Peat bricks;n:Edges › Peat spade',
   'Coal|mined fuel, hottest of all|i:Coal;m:the coal seams']
  ,'Forge':[
   'Forge heat|iron glows and bends|i:Forge;a:work iron',
   'Bellows|more air, more heat|i:Bellows;a:reach welding heat',
   'Tempering|read the colours: hard but not brittle|a:tools last twice as long',
   'White heat|the heat that works starmetal|a:work starmetal;n:Measuring and mixing › Fluxes'],
  'Kiln and glass':[
   'Pit firing|pots baked in a pit fire|i:Clay pot',
   'Kiln|glazed, watertight ware|i:Kiln;i:Crock;i:Glazed jar',
   'Glassblowing|sand, ash and great heat|i:Glass;i:Bottle;i:Window pane',
   'Lenses|grind glass to bend light|i:Lens;i:Spyglass;a:see far; lenses for lighthouses and sextants']},
 'Weather reading':{
  'Sky':[
   'Clouds|tomorrow\'s weather from this morning\'s clouds|a:tomorrow\'s forecast',
   'Red skies and halos|signs a day or two ahead|a:a two-day forecast',
   'Barometer|falling pressure warns of storms|i:Barometer;n:Measuring and mixing › Scales',
   'Forecast board|post the weather for the town|i:Forecast board;a:towns plan around your forecast'],
  'Wind':[
   'Wind vane|which way the wind blows|i:Wind vane',
   'Sea and land breezes|morning and evening winds on the coast|a:the best hours to sail and fly',
   'Gusts aloft|wind at height|a:safer flying and climbing',
   'Storm tracks|where storms come from and go|a:two days\' warning of storms'],
  'Cold and seasons':[
   'Frost hollows|where frost settles first|a:frost warnings',
   'Ice reading|safe and unsafe ice by colour and sound|a:walk on ice safely;m:frozen lakes in winter',
   'Season signs|first and last frost from plants and birds|a:know the safe planting days',
   'Almanac|the year written down|i:Almanac'],
  'Water':[
   'Rain gauge|measure rain|i:Rain gauge;a:know when crops need water',
   'River rise|floods before they come|a:flood warnings',
   'Tides|high and low water by the moon|i:Tide table;a:know the tides']},
 'Reading animals':{
  'Tracking':[
   'Tracks|see prints|a:animal trails show on the ground',
   'Signs|scat, browse, rubs, feathers|a:know what lives here',
   'Trails|follow a trail to its end|m:animal trails on the map',
   'Dens and roosts|find homes without disturbing them|m:hidden glades and nesting cliffs'],
  'Handling':[
   'Calm|move slowly; animals stay|a:animals don\'t flee at first sight',
   'Halter and lead|lead stock|i:Halter;i:Lead rope',
   'Moods|hungry, sick, content|a:see stock moods',
   'Shearing and milking|calm hands|i:Shears;i:Milking pail;n:Edges › Whetstone'],
  'Companions':[
   'Taming|befriend a wild animal|a:a wild animal trusts you',
   'Partnership|a dog or mount that helps|a:a dog herds; a mount carries',
   'Homing pigeons|birds that carry letters|i:Pigeon loft;a:send letters to towns you\'ve visited',
   'Swarm signs|read a hive before it swarms|i:Swarm box'],
  'Water creatures':[
   'Feeding signs|diving birds and rings mean fish|a:see where fish feed',
   'Runs and spawning|when the fish come|a:know the fish seasons',
   'Shellfish beds|where clams and mussels grow|m:the tide flats']},
 'Preserving food':{
  'Drying':[
   'Sun drying|fruit, herbs and fish in the sun|a:dried food keeps a season',
   'Drying rack|dry in any weather|i:Drying rack',
   'Trail food|dried and pressed for long trips|i:Trail cake;a:energy lasts longer on journeys'],
  'Salt and smoke':[
   'Salt pans|evaporate seawater for salt|i:Salt;m:the salt pans at Good Road',
   'Salting|fish and meat keep a year|i:Salt barrel',
   'Pickling|vinegar and brine|i:Pickle crock;n:Fire and heat › Kiln',
   'Smoking|flavour and keeping|i:Smokehouse;a:smoked goods sell higher'],
  'Cold':[
   'Root cellar|roots keep through winter|i:Root cellar',
   'Ice house|anything keeps|i:Ice house;n:Edges › Ice saw',
   'Cold chain|carry food on ice to far towns|a:fresh food sells in far towns'],
  'Ferment and cure':[
   'Fermenting|kraut, cider, sourdough|i:Cider;i:Sourdough starter;n:Fire and heat › Kiln',
   'Cheese|curd, press and rind|i:Cheese press',
   'Aging|food gains value as it ages|i:Aging cellar']},
 'Measuring and mixing':{
  'Measures':[
   'Scales|exact amounts, no waste|i:Balance scale',
   'Standard measures|cups, spoons, weights|i:Measures;a:cook from a card without the minigame',
   'Assay|test the purity of ore and metal|i:Touchstone;a:see ore and gem quality'],
  'Kitchen science':[
   'Leavening|yeast and starter|a:bread and cakes',
   'Setting|pectin and gelatin|a:jams and jellies',
   'Distilling|separate by boiling|i:Still;i:Essence'],
  'Remedies':[
   'Infusions|teas from leaves and flowers|i:Herbal tea',
   'Salves|herbs in wax and fat|i:Salve',
   'Tinctures|herbs in spirit|i:Tincture;n:Measuring and mixing › Distilling',
   'Grime antidote|treat Grime sickness|i:Grime antidote;n:Grime handling › Sealed jars'],
  'Metals and reagents':[
   'Alloys|copper and tin make bronze|i:Bronze',
   'Fluxes|clean metal that joins|i:Flux',
   'Reagents|the safer Magic mixes|i:Reagent kit']},
 'Joinery and building':{
  'Joints':[
   'Pegs and joints|repair fences and doors|a:repair fences and doors',
   'Mortise and tenon|strong frames|i:Table;i:Chair;i:Bed',
   'Dovetails|drawers and chests|i:Chest;i:Dresser',
   'Cabinetry|fine furniture that sells|i:Cabinet;a:furniture sells at market'],
  'Framing':[
   'Sheds and coops|small buildings|i:Shed;i:Coop',
   'Barns|big timber frames|i:Barn',
   'Halls|build and upgrade town buildings|a:upgrade town buildings'],
  'Heights and depths':[
   'Ladders|reach up|i:Ladder;m:cliff ledges and lofts',
   'Scaffolds|work high, safely|i:Scaffold;a:repair roofs and high walls',
   'Shoring|prop up the earth|m:collapsed mine shafts reopen',
   'Bridges|span streams and gaps|i:Footbridge;m:river crossings open new map areas'],
  'Boats and wheels':[
   'Boat repair|caulk and patch|a:repair boats',
   'Rowing boat|build a small boat|i:Rowing boat;m:the rivers and lakes',
   'Wheels|spokes, felloes and hubs|i:Cart;i:Wagon wheel',
   'Hull|plank a ship\'s hull|i:Sloop;m:the coast by ship;n:Knots and rope › Rigging']},
 'Mending and stitching':{
  'Sewing':[
   'Patch|repair clothes and nets|a:repair clothes',
   'Seams|make simple clothes|i:Shirt;i:Apron',
   'Quilting|layered, warm|i:Quilt;i:Padded coat;a:stay warm at Coldspot',
   'Tailoring|clothes others want|a:fitted clothes sell well'],
  'Sails and nets':[
   'Net mending|mend torn nets|a:repair nets',
   'Sailcloth|heavy canvas seams|a:repair sails',
   'Sailmaking|cut and sew a sail|i:Sail'],
  'Leather':[
   'Tack|harness and saddles|i:Harness;i:Saddle',
   'Boots|waterproof boots|i:Boots;m:marsh and mud without slowing',
   'Packs|bags and satchels|i:Satchel;a:more bag slots'],
  'Wounds':[
   'Bandaging|stop bleeding|i:Bandage',
   'Stitches|close a wound|i:Suture kit;a:wounds heal faster',
   'Splints|set a break|i:Splint;n:Joinery and building › Pegs and joints']},
 'Growing':{
  'Soil':[
   'Soil reading|see what a tile needs|a:see soil needs',
   'Compost|kitchen and garden waste to soil|i:Compost bin',
   'Green manure|clover and beans feed the soil|a:fields recover faster',
   'Clean soil|plants that pull Grime from soil|n:Grime handling › Cleansing plants'],
  'Water':[
   'Watering can|waters three tiles|i:Watering can',
   'Rain barrel|catch the roof\'s rain|i:Rain barrel',
   'Irrigation ditch|water a field by channel|a:fields beside a ditch water themselves',
   'Sprinkler|water by itself each morning|i:Sprinkler;n:Measuring and mixing › Standard measures'],
  'Plants':[
   'Pruning|shrubs fruit more|a:prune for more fruit',
   'Staking and trellis|climbers off the ground|i:Trellis;i:Stakes',
   'Grafting|two fruits on one tree|a:graft a branch onto a tree',
   'Cold frame|grow out of season|i:Cold frame;n:Fire and heat › Glassblowing'],
  'Seed':[
   'Seed saving|keep seed from your best plants|i:Seed packet',
   'Selection|better quality each year|a:seed quality rises',
   'Crossing|new varieties|a:breed new plant varieties',
   'Seed bank|keep every variety safe|i:Seed bank;a:the codex keeps seed']},
 'Rhythm and performance':{
  'Work songs':[
   'Work song|tasks tire you less in a group|a:group tasks cost less energy',
   'Shanties|row and haul in time|a:rowing and hauling are faster',
   'Call and response|lead a crew|a:a crew follows your timing',
   'Dance|lead the steps|a:dances at festivals and weddings'],
  'Music':[
   'Tune|play for tips|i:Whistle;a:play at the tavern',
   'Instrument making|fiddles and drums|i:Fiddle;i:Drum;n:Joinery and building › Mortise and tenon',
   'Ballads|a town\'s mood rises after a show|a:raise a town\'s mood',
   'Festival|lead a town festival|a:start a festival'],
  'Stories':[
   'Tales|remember the old stories|a:the codex records lore',
   'Crier|spread news and notices|a:post quests on the board',
   'Legends|old songs tell where things are hidden|m:places only legends mention']},
 'Bargaining and reading people':{
  'Trade':[
   'Haggle|better prices|a:better prices',
   'Appraisal|know what things are worth|a:see item values',
   'Contracts|standing orders with shops|a:shops buy your goods each week',
   'Trade routes|open a route between towns|m:trade routes between towns'],
  'People':[
   'Tells|see when someone hides something|a:see hidden motives',
   'Favours|gifts count for more|a:gifts count double',
   'Mediation|settle disputes|a:end quarrels between neighbours'],
  'Market':[
   'Stall|sell at the market|i:Market stall;m:a stall under the Capital\'s arcade',
   'Shopkeeping|sell while you\'re away|a:your stall sells without you',
   'Guild|a voice in the city|m:the guild halls inside the Capital\'s inner wall'],
  'Letters':[
   'Letters|write to people far away|i:Paper;i:Writing kit',
   'Couriers|send goods by courier|a:send goods to other towns',
   'Network|friends in every town|a:hear news from every town']},
 'Grime handling':{
  'Protection':[
   'Gloves|touch Grime without harm|i:Grime gloves',
   'Mask and apron|breathe and work near it|i:Grime mask',
   'Sealed jars|carry Grime safely|i:Sealed jar',
   'Grime suit|walk where Grime is thick|i:Grime suit;m:the blighted lands'],
  'Reading Grime':[
   'Grime blooms|the glowing flowers warn where it is|a:see Grime in the ground',
   'Tracing|see where Grime is spreading|a:Grime spread shows on the map',
   'Source finding|follow it to the leak|m:the sources of the Grime'],
  'Containment':[
   'Ditching|turn Grime water away from homes|a:dig Grime ditches',
   'Settling ponds|let it settle out|i:Settling pond',
   'Capping|seal a leak|a:stop a Grime source'],
  'Cleansing':[
   'Cleansing plants|willows and sunflowers draw it from the soil|a:plant cleansing beds',
   'Fungal mats|mushrooms that break it down|i:Spawn mat',
   'Restoring|Grime ground back to meadow|a:turn Grime ground back to soil']}};

function trParse(line){const [s,does,tags='']=line.split('|');const t={s,does,i:[],m:[],a:[],n:[]};tags.split(';').map(x=>x.trim()).filter(Boolean).forEach(x=>{const k=x[0],v=x.slice(2).trim();if(t[k])t[k].push(v)});return t}
const TR={};Object.entries(TREES).forEach(([tech,br])=>{TR[tech]={};Object.entries(br).forEach(([b,ls])=>TR[tech][b]=ls.map(trParse))});
let trsel='Navigation',trview='tree';
function trItems(){const out=[];Object.entries(TR).forEach(([tech,br])=>Object.entries(br).forEach(([b,sk])=>sk.forEach((x,k)=>{x.i.forEach(it=>out.push({it,tech,b,s:x.s,tier:k+1}))})));return out.sort((a,b)=>a.it.localeCompare(b.it))}
function trMaps(){const out=[];Object.entries(TR).forEach(([tech,br])=>Object.entries(br).forEach(([b,sk])=>sk.forEach((x,k)=>{x.m.forEach(m=>out.push({m,tech,b,s:x.s,tier:k+1}))})));return out}
function trChip(k,v){const c={i:'#c08a2a',m:'#2f6a9a',a:'#4a8a3a',n:'#6a5aa8'}[k],l={i:'item',m:'map',a:'can',n:'needs'}[k];return `<span class="trchip" style="border-color:${c};color:${c}"><b>${l}</b> ${v}</span>`}
function trdraw(){const el=$('trBody');if(!el)return;
 $('trTech').innerHTML=Object.keys(TR).map(t=>`<option${t==trsel?' selected':''}>${t}</option>`).join('');
 if(trview=='items'){const its=trItems(),q=($('trQ').value||'').toLowerCase();
  el.innerHTML=trcheckhtml()+`<p class="note">${its.length} items unlocked by ${Object.values(TR).reduce((n,br)=>n+Object.values(br).flat().length,0)} skills. Each item has one skill that first unlocks it.</p><table><tr><th>Item</th><th>Unlocked by</th><th>Tier</th><th>Professions using the technique</th></tr>`+its.filter(x=>!q||(x.it+x.tech+x.s).toLowerCase().includes(q)).map(x=>`<tr><td><b>${x.it}</b></td><td>${x.tech} › ${x.b} › ${x.s}</td><td>${x.tier}</td><td>${(SK.techniques[x.tech]?[...SK.techniques[x.tech][0],...SK.techniques[x.tech][1]]:[]).join(', ')}</td></tr>`).join('')+'</table>';return}
 if(trview=='map'){const ms=trMaps();el.innerHTML=`<p class="note">${ms.length} map areas and routes that skills open. These are how the world map grows besides walking.</p><table><tr><th>Opens</th><th>Skill</th></tr>`+ms.map(x=>`<tr><td><b>${x.m}</b></td><td>${x.tech} › ${x.b} › ${x.s} (tier ${x.tier})</td></tr>`).join('')+'</table>';return}
 const br=TR[trsel],n=Object.values(br).flat().length,v=SK.techniques[trsel];
 el.innerHTML=`<p class="note">${Object.keys(br).length} branches, ${n} skills; ten points per technique, so a player picks branches. Used by ${v?[...v[0],...v[1]].join(', '):''}. Trains ${v?v[2].join(', '):''}.</p><div class="trcols">`+Object.entries(br).map(([b,sk])=>`<div class="trcol"><h4>${b}</h4>`+sk.map((x,k)=>`<div class="trnode"><div class="trtier">${k+1}</div><b>${x.s}</b><div class="note">${x.does}</div>${['i','m','a','n'].map(t=>x[t].map(v=>trChip(t,v)).join('')).join('')}</div>`+(k<sk.length-1?'<div class="trarrow">↓</div>':'')).join('')+'</div>').join('')+'</div>'}
function trchecks(){const its=trItems(),seen={},dup=[];its.forEach(x=>{if(seen[x.it])dup.push(x.it);seen[x.it]=1});
 const names={};Object.entries(TR).forEach(([t,br])=>Object.entries(br).forEach(([b,sk])=>sk.forEach(x=>names[t+' › '+x.s]=1)));
 const bad=[];Object.entries(TR).forEach(([t,br])=>Object.values(br).flat().forEach(x=>x.n.forEach(n=>{if(!names[n])bad.push(`${t} › ${x.s} needs "${n}"`)})));
 return {dup,bad,items:its.length}}
function trcheckhtml(){const c=trchecks();return c.dup.length+c.bad.length?`<p class="warn">Checks: ${[...c.dup.map(d=>d+' is unlocked twice'),...c.bad].join('; ')}</p>`:'<p class="note">Checks: every item has one unlocking skill, and every "needs" names a real skill.</p>'}
function trinit(){if(!$('trBody'))return;
 $('trTech').onchange=()=>{trsel=$('trTech').value;trview='tree';trdraw()};
 document.querySelectorAll('#trViews button').forEach(b=>b.onclick=()=>{trview=b.dataset.v;document.querySelectorAll('#trViews button').forEach(x=>x.classList.toggle('on',x==b));trdraw()});
 $('trQ').oninput=trdraw;trdraw()}
