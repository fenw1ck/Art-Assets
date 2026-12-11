/* Relationship maps: skill trees (Balance-RPG docs/skills.md). Three layers: abilities (what a body and
   mind can do), techniques (shared nodes), professions (24 in 9 families). A profession's tree calls on
   techniques; techniques train abilities; so investments carry over between professions.
   Links marked "doc" come from skills.md; links marked "proposed" fill gaps (new professions, and which
   abilities each technique trains) and wait for the owner. Edits are kept in this browser. */
const SK_SEED={
 families:[['Land',['Farmer','Rancher','Beekeeper','Forager']],['Forest',['Lumberjack','Arborist']],['Water',['Fisher','Sailor']],['Air',['Pilot']],['Earth',['Miner','Mason','Cutter']],['Making',['Blacksmith','Jeweler','Carpenter','Weaver','Tinker']],['Care',['Healer','Chef','Bard']],['Knowledge and trade',['Researcher','Merchant']],['Guardians',['Warden','Remediator']]],
 abilities:['Timing','Steadiness','Dexterity','Precision','Reaction','Balance','Endurance','Strength','Perception','Spatial sense','Memory','Reasoning','Communication'],
 // technique: [professions from skills.md (old names mapped to the agreed 24), proposed additions, abilities it trains (proposed)]
 techniques:{
  'Knots and rope':[['Sailor','Fisher','Arborist','Lumberjack','Rancher','Miner','Healer','Carpenter','Cutter'],['Weaver','Pilot'],['Dexterity','Memory','Strength','Balance']],
  'Edges':[['Lumberjack','Chef','Blacksmith','Carpenter','Cutter','Farmer','Healer','Jeweler'],['Warden','Forager'],['Precision','Steadiness']],
  'Fire and heat':[['Blacksmith','Chef','Jeweler','Tinker','Beekeeper','Cutter','Researcher'],['Remediator'],['Timing','Endurance']],
  'Weather reading':[['Farmer','Sailor','Fisher','Pilot','Beekeeper','Cutter','Rancher'],['Forager'],['Perception','Reasoning']],
  'Navigation':[['Sailor','Pilot','Miner','Researcher'],['Warden','Forager'],['Spatial sense','Memory']],
  'Reading animals':[['Rancher','Beekeeper','Fisher','Pilot','Healer'],['Forager','Warden'],['Perception','Reaction']],
  'Preserving food':[['Chef','Merchant','Fisher','Cutter','Farmer','Beekeeper'],['Forager'],['Memory','Reasoning']],
  'Measuring and mixing':[['Chef','Healer','Researcher','Tinker','Blacksmith','Jeweler','Farmer'],['Remediator','Mason'],['Precision','Reasoning']],
  'Joinery and building':[['Carpenter','Lumberjack','Tinker','Miner','Sailor'],['Mason'],['Spatial sense','Precision','Strength','Balance']],
  'Mending and stitching':[['Sailor','Healer','Rancher','Tinker','Bard'],['Weaver'],['Dexterity','Steadiness']],
  'Growing':[['Farmer','Arborist','Beekeeper','Healer'],['Forager','Remediator'],['Perception','Endurance']],
  'Rhythm and performance':[['Bard','Sailor','Blacksmith','Chef'],[],['Timing','Communication']],
  'Bargaining and reading people':[['Merchant','Bard','Sailor','Healer','Researcher'],[],['Communication','Perception','Reaction']],
  'Grime handling':[[],['Remediator','Researcher','Warden','Miner'],['Steadiness','Reasoning','Endurance','Strength']]}};
let SK=(()=>{try{const v=JSON.parse(localStorage.getItem('rm-skills-2')||'null');if(v&&v.techniques)return v}catch(e){}return JSON.parse(JSON.stringify(SK_SEED))})();
const sksave=()=>{try{localStorage.setItem('rm-skills-2',JSON.stringify(SK))}catch(e){}};
let sksel=null,skfam='all';
/* LADDERS: the first five-step ladders (10 Dec 2026), now superseded by the branch trees in
   relationship-maps-trees.js. Kept for reference.
   Where the points go (proposal, 10 Dec 2026). Using a technique earns its experience; each level gives a
   point to spend on that technique's ladder, in order. Abilities rise with use too, and each rank gives a
   point for one of its perks. Professions are what you do; the points live in techniques and abilities. */
const LADDERS={
 'Knots and rope':['Square and bowline: tie up boats and bundles','Hitches: haul logs and crates (Strength)','Climbing rope: climb trees and shafts (Balance)','Block and tackle: lift twice your weight','Splicing: make rope that never fails'],
 'Edges':['Whetstone: tools keep their edge longer','Honing: one fewer swing to fell a tree','Filleting: more from each fish and harvest','Fine edge: carve and prune without damage','Master edge: tools never dull below half'],
 'Fire and heat':['Kindling: fires light first time','Banked fire: fires last the night','Forge heat: work iron','Kiln: fire pottery and glass','White heat: work starmetal'],
 'Weather reading':['Clouds: tomorrow\'s weather in the morning','Wind: best days to sail and fly','Frost: warnings before a cold night','Storms: two days\' warning','Seasons: the year\'s first and last frost'],
 'Navigation':['Compass: the map shows north and your heading','Landmarks: open the next map section of each road','Sextant: your position at sea; open the sea routes','Star charts: travel by night; open the far coasts','Lighthouses: open the lighthouse routes'],
 'Reading animals':['Tracks: see animal trails','Calm: animals don\'t flee at first sight','Moods: know when stock are hungry or sick','Taming: befriend a wild animal (Forager)','Partnership: a mount or dog that helps'],
 'Preserving food':['Drying: dried food keeps a season','Salting: fish and meat keep a year','Smoking: better prices for smoked goods','Ice house: anything keeps (Coldspot ice)','Cellar: food gains value as it ages'],
 'Measuring and mixing':['Scales: exact amounts, no waste','Recipes: cook from a card without the minigame','Remedies: mix basic medicines','Alloys: bronze and better metals','Reagents: the safer-Magic mixes (Remediator)'],
 'Joinery and building':['Pegs and joints: repair fences and doors','Framing: build sheds and coops','Shoring: open collapsed mine shafts','Roofs and scaffolds: work at height (Balance)','Halls: build and upgrade town buildings'],
 'Mending and stitching':['Patch: repair clothes and nets','Sailcloth: repair sails','Stitches: treat wounds faster','Tack: make harness and saddles','Tailoring: make clothes others want'],
 'Growing':['Soil: see what a tile needs','Watering: a can that waters three tiles','Pruning: shrubs fruit more','Grafting: two fruits on one tree','Seed saving: keep seed from your best plants'],
 'Rhythm and performance':['Work song: tasks tire you less in a group','Tune: play at the tavern for tips','Cadence: forge and row with timing bonuses','Ballad: a town\'s mood rises after a show','Festival: lead a town festival'],
 'Bargaining and reading people':['Haggle: better prices','Tells: see when someone is hiding something (Reaction)','Favours: gifts count for more','Contracts: standing orders with shops','Trade routes: open a route between towns'],
 'Grime handling':['Gloves: touch Grime without harm','Sealing: carry Grime safely (Strength)','Tracing: see where Grime is spreading','Plumbing: pipe Grime away from homes','Cleansing: turn Grime ground back to soil']};
const RANKS={
 'Timing':'each rank widens the sweet spot of every timing bar',
 'Steadiness':'each rank steadies aim and tracing under strain',
 'Dexterity':'each rank speeds hand work (tying, sewing, sorting)',
 'Precision':'each rank tightens the target of aimed and measured work',
 'Reaction':'each rank gives more time to answer a surprise (a strike, a lie, a slip)',
 'Balance':'each rank: steadier on ledges, rigging and roofs; carry more without slowing on slopes',
 'Endurance':'each rank: energy lasts longer on long jobs',
 'Strength':'each rank: carry one more heavy item; one fewer swing to chop or mine',
 'Perception':'each rank: spot hidden things (forage, ores, tracks) from farther away',
 'Spatial sense':'each rank: placing and building shows more options; the minimap shows more',
 'Memory':'each rank: remember more recipes, routes and names (fewer trips to the codex)',
 'Reasoning':'each rank: one more clue in mysteries and research',
 'Communication':'each rank: conversations open up more; persuasion succeeds more often'};
const FAMCOL=['#4a8a3a','#2f6a3a','#2f6a9a','#6a8ac8','#8a6a4a','#b0643a','#b04a7a','#6a5aa8','#5a6a6a'];
function famOf(p){return SK.families.findIndex(([,ps])=>ps.includes(p))}
function skEdges(){const e=[];Object.entries(SK.techniques).forEach(([t,[doc,prop,ab]])=>{doc.forEach(p=>e.push({a:p,b:t,kind:'doc'}));prop.forEach(p=>e.push({a:p,b:t,kind:'proposed'}));ab.forEach(x=>e.push({a:t,b:x,kind:'trains'}))});return e}
function skLayout(){const pos={},W=1240,profs=SK.families.flatMap(([,ps])=>ps),techs=Object.keys(SK.techniques),abs=SK.abilities;
 profs.forEach((p,i)=>pos[p]=[30+i*(W-60)/(profs.length-1),70]);techs.forEach((t,i)=>pos[t]=[70+i*(W-140)/(techs.length-1),i%2?330:282]);abs.forEach((a,i)=>pos[a]=[60+i*(W-120)/(abs.length-1),510]);return pos}
function skdraw(){const sv=$('skMap'),pos=skLayout(),E=skEdges();
 const near=new Set();if(sksel){near.add(sksel);E.forEach(e=>{if(e.a==sksel)near.add(e.b);if(e.b==sksel)near.add(e.a)});
  // a profession lights up the abilities its techniques train; an ability, the professions behind it
  if(famOf(sksel)>=0)E.filter(e=>e.kind=='trains'&&near.has(e.a)).forEach(e=>near.add(e.b));
  if(SK.abilities.includes(sksel))E.filter(e=>e.kind!='trains'&&near.has(e.b)).forEach(e=>near.add(e.a))}
 const famOn=p=>skfam=='all'||famOf(p)==+skfam;
 let h=`<text x="16" y="28" font-size="14" font-weight="700" fill="#5b6663">PROFESSIONS (24, in 9 families)</text><text x="16" y="258" font-size="14" font-weight="700" fill="#5b6663">TECHNIQUES (shared)</text><text x="16" y="468" font-size="14" font-weight="700" fill="#5b6663">ABILITIES (everyone has them; they rise with use)</text>`;
 // family bands over the professions
 let i0=0;SK.families.forEach(([f,ps],k)=>{const a=pos[ps[0]][0]-22,b=pos[ps[ps.length-1]][0]+22;h+=`<rect x="${a}" y="36" width="${b-a}" height="16" rx="8" fill="${FAMCOL[k]}" opacity=".18"/><text x="${(a+b)/2}" y="48" font-size="11" text-anchor="middle" fill="${FAMCOL[k]}" font-weight="700">${f}</text>`});
 E.forEach(e=>{const[x1,y1]=pos[e.a],[x2,y2]=pos[e.b];const on=!sksel||(near.has(e.a)&&near.has(e.b)&&(e.a==sksel||e.b==sksel||e.kind=='trains'||SK.abilities.includes(sksel)));
  const shown=e.kind=='trains'||famOn(e.a);if(!shown)return;
  const col=e.kind=='trains'?'#8a7aa8':FAMCOL[famOf(e.a)];h+=`<path d="M${x1},${y1+14} C${x1},${(y1+y2)/2} ${x2},${(y1+y2)/2} ${x2},${y2-14}" fill="none" stroke="${col}" stroke-width="${on&&sksel?2.4:1}" opacity="${on?(sksel?.9:.32):.05}" ${e.kind=='proposed'?'stroke-dasharray="5 4"':''}/>`});
 const node=(n,x,y,col,w)=>{const dim=sksel&&!near.has(n),sel=n==sksel;return `<g class="node${sel?' sel':''}" data-n="${n}" style="cursor:pointer" opacity="${dim?.25:1}"><rect x="${x-w/2}" y="${y-14}" width="${w}" height="28" rx="10" fill="#fff" stroke="${col}" stroke-width="${sel?3:1.5}"/><text x="${x}" y="${y+4.5}" text-anchor="middle" font-size="11.5" font-weight="600" fill="${col}">${n}</text></g>`};
 SK.families.flatMap(([,ps])=>ps).forEach(p=>{if(famOn(p)){const[x,y]=pos[p];h+=`<g transform="rotate(-28 ${x} ${y})">${node(p,x,y,FAMCOL[famOf(p)],76)}</g>`}});
 Object.keys(SK.techniques).forEach(t=>{const[x,y]=pos[t];h+=node(t,x,y,'#1d7380',Math.max(80,t.length*6.6))});
 SK.abilities.forEach(a=>{const[x,y]=pos[a];h+=node(a,x,y,'#6a5aa8',Math.max(72,a.length*7))});
 sv.innerHTML=h;sv.querySelectorAll('.node').forEach(g=>g.onclick=()=>{sksel=sksel==g.dataset.n?null:g.dataset.n;if(typeof TR!='undefined'&&TR[sksel]){trsel=sksel;trview='tree';trdraw()}skdraw()});
 skinfo();skchecks()}
function skinfo(){const el=$('skInfo');if(!sksel){el.innerHTML='<p class="note">Choose a profession, technique or ability. A profession shows the techniques its tree calls on, the abilities they train, and which other professions share each technique: the places where an investment carries over.</p>';return}
 const T=SK.techniques;let h=`<h3 style="margin:0">${sksel}</h3>`;
 if(famOf(sksel)>=0){const ts=Object.entries(T).filter(([,v])=>v[0].includes(sksel)||v[1].includes(sksel));
  h+=`<p class="note">${SK.families[famOf(sksel)][0]} family</p><table><tr><th>Technique</th><th>Trains</th><th>Shared with</th></tr>`+ts.map(([t,v])=>`<tr><td>${t}${v[1].includes(sksel)?' <span class="warn">(proposed)</span>':''}</td><td>${v[2].join(', ')}</td><td>${[...v[0],...v[1]].filter(p=>p!=sksel).join(', ')}</td></tr>`).join('')+'</table>';
  const abs=[...new Set(ts.flatMap(([,v])=>v[2]))];h+=`<p><b>Abilities trained:</b> ${abs.join(', ')||'none yet'}</p><p class="note">A profession has no points of its own: its level is how far you have climbed the ladders of its techniques. Choose a technique to see its ladder.</p>`}
 else if(T[sksel]){const v=T[sksel];h+=`<p><b>Professions (skills.md):</b> ${v[0].join(', ')||'none'}</p><p><b>Proposed:</b> ${v[1].join(', ')||'none'}</p><p><b>Trains:</b> ${v[2].join(', ')}</p><p class="note">One technique, learned once, helps all ${v[0].length+v[1].length} of these.</p>`+(typeof TR!='undefined'&&TR[sksel]?`<h4 style="margin:6px 0 2px">Where your points go</h4><p class="note">Ten points, spent on skills in its branches (Technique trees, below):</p><ul>${Object.entries(TR[sksel]).map(([b,sk])=>`<li><b>${b}:</b> ${sk.map(x=>x.s).join(' → ')}</li>`).join('')}</ul>`:'')}
 else{const ts=Object.entries(T).filter(([,v])=>v[2].includes(sksel)).map(([t])=>t);h+=`<p><b>Trained by:</b> ${ts.join(', ')||'nothing yet'}</p><p class="note">Abilities rise slowly with use and are shared by every profession (skills.md, layer 1).</p><h4 style="margin:6px 0 2px">Where your points go</h4><p>${RANKS[sksel]||''}. Five ranks.</p>`}
 // editing: add or remove a link from the selected profession
 if(famOf(sksel)>=0)h+=`<div class="ctl"><select id="skT">${Object.keys(T).map(t=>`<option>${t}</option>`).join('')}</select><button id="skAdd">link this technique</button><button id="skRem">unlink</button></div>`;
 el.innerHTML=h;
 if($('skAdd')){$('skAdd').onclick=()=>{const t=$('skT').value,v=SK.techniques[t];if(!v[0].includes(sksel)&&!v[1].includes(sksel))v[1].push(sksel);sksave();skdraw()};
  $('skRem').onclick=()=>{const v=SK.techniques[$('skT').value];v[0]=v[0].filter(p=>p!=sksel);v[1]=v[1].filter(p=>p!=sksel);sksave();skdraw()}}}
function skchecks(){const T=SK.techniques,profs=SK.families.flatMap(([,ps])=>ps),out=[];
 profs.forEach(p=>{const n=Object.values(T).filter(v=>v[0].includes(p)).length,m=Object.values(T).filter(v=>v[1].includes(p)).length;if(n+m<2)out.push(`<span class="warn">${p}</span> calls on ${n+m} technique${n+m==1?'':'s'}: too few to overlap with others.`);else if(n==0)out.push(`${p} is new: all ${m} of its techniques are proposals.`)});
 Object.entries(T).forEach(([t,v])=>{if(v[0].length+v[1].length<2)out.push(`<span class="warn">${t}</span> is used by fewer than two professions, so it isn't shared.`);if(v[0].length==0)out.push(`${t} is new (proposed): not in skills.md yet.`)});
 SK.abilities.forEach(a=>{const n=Object.values(T).filter(v=>v[2].includes(a)).length;if(n<2)out.push(`<span class="warn">${a}</span> is trained by ${n} technique${n==1?'':'s'}: give it two or more, or remove it.`);if(n>4)out.push(`${a} is trained by ${n} techniques: it may rise too easily.`)});
 const ab=SK.abilities.map(a=>`${a} ${Object.values(T).filter(v=>v[2].includes(a)).length}`);out.push(`Techniques per ability: ${ab.join(', ')}.`);
 const share=Object.entries(T).map(([t,v])=>[t,v[0].length+v[1].length]).sort((a,b)=>b[1]-a[1]);
 $('skChecks').innerHTML=`<p><b>Most shared:</b> ${share.slice(0,4).map(([t,n])=>`${t} (${n})`).join(', ')}.</p><ul>${out.map(x=>`<li>${x}</li>`).join('')}</ul>`}
function skinit(){$('skFam').innerHTML=`<button data-f="all" class="on">all</button>`+SK.families.map(([f],k)=>`<button data-f="${k}">${f}</button>`).join('');
 $('skFam').querySelectorAll('button').forEach(b=>b.onclick=()=>{skfam=b.dataset.f;$('skFam').querySelectorAll('button').forEach(x=>x.classList.toggle('on',x==b));skdraw()});
 $('skJson').onclick=()=>{$('skText').style.display='block';$('skText').value=JSON.stringify(SK,null,1)};
 $('skReset').onclick=()=>{if(confirm('Replace your edits with the links from skills.md and the proposals?')){SK=JSON.parse(JSON.stringify(SK_SEED));sksel=null;sksave();skdraw()}};
 skdraw()}
