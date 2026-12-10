/* RPG wireframes, section 18: using plants (10 Dec 2026). Five actions, each as a strip of phone
   frames (844 x 390, drawn small): forage, harvest, cut, plant, archive. Builds on section 13
   (plant families as a living layer). Uses door/win-free helpers only; loaded before the main script. */
const PU={
 forage:{title:'Forage: wild plants, take some, leave some',frames:[
  ['Walk up','A wild patch has a gold ring when the archive or a quest wants it, green when ripe. The Use button names the action.','patch','Forage'],
  ['Pick','Each tap takes one; the patch shows fewer. A wild patch always keeps half: the last ones can\'t be taken.','pick','Forage'],
  ['Into the bag','+3 blueberries flies to the bag. The first time, the codex notes the plant and where it grows.','bag',''],
  ['Comes back','The patch regrows over days. The ring is grey and its timer shows on hold: "ripe again in 4 days".','regrow','']],
  rules:'No tool. A little energy per pick. Never strips a patch (half stays), so wild food lasts; the Ecosystem stock in the economy map goes down only a little.'},
 harvest:{title:'Harvest: your own crops, a row at a time',frames:[
  ['Ripe row','Planted crops ripen together; the whole row rings green.','row','Harvest'],
  ['Sweep','Hold Use and drag along the row to harvest every ripe plant you pass.','sweep','Harvest'],
  ['Basket','The count rises in a basket by the bag: +12 peas. Spoils show their freshness.','basket',''],
  ['After','Pick-again crops (peas, beans, berries) go back a stage and fruit again; one-time crops (carrots) leave bare soil, ready to plant.','after','']],
  rules:'No tool for most; a sickle or knife speeds grain and greens. Ripe crops left too long go past (the engine\'s "past" stage) and give less.'},
 cut:{title:'Cut: chop, cut back, cut reeds',frames:[
  ['Choose','Near a tree the Use button reads Chop when an axe is in hand. Without one, it offers Gather fruit or Take a cutting.','tree','Chop'],
  ['Strokes','A timing bar: strike when the marker is in the notch. Good strokes take fewer swings (the Timing ability).','swing','Chop'],
  ['Fall','The tree falls away from you and leaves logs and a stump. Nothing falls on the player.','fall',''],
  ['Stump','The stump resprouts within a year, or dig it up to clear the tile. Reeds and hedges just regrow next season.','stump','']],
  rules:'Needs a tool (axe, saw, sickle, shears). Uses energy and tool wear. Felling by hand makes no Grime; Magic tools are faster and always make some.'},
 plant:{title:'Plant: seeds, cuttings and transplants',frames:[
  ['Choose a seed','Open the bag, choose a seed packet or cutting. The ground shows where it can go.','bagopen','Plant'],
  ['Where it fits','Green tiles fit: right soil, season and light, and room for its footprint (a tree needs its canopy clear). Red tiles say why not.','grid','Plant'],
  ['Placed','A seedling appears (the engine\'s seedling stage). Its ring is grey: growing.','seed',''],
  ['Care','Water and weed as it grows; each stage changes its look. Ready to harvest when the ring turns green.','grow','']],
  rules:'Seasons matter (sow in spring, plant trees in fall). Footprints come from each plant\'s info card. Transplanting a dug-up plant works the same way.'},
 archive:{title:'Archive: samples for the codex',frames:[
  ['A new plant','Plants you have not recorded have a gold ring and a "?" on the map\'s codex count.','patch','Take a sample'],
  ['Sample','Press a leaf, take a cutting, or for fungi a spore print. A short hold, no harm to the plant.','press','Take a sample'],
  ['Codex','The codex page fills in: the naturalist\'s plate, stages seen, seasons, where it grows. Stages fill as you see them.','codex',''],
  ['Rewards','Complete families pay out (research, seeds). The 27 species thought extinct can be reseeded into their climate zones from samples.','reward','']],
  rules:'One sample per species, plus one per stage and season seen. The archive is the side quest "collect all the plants".'}};
function puPhone(kind,label,col){ // one phone frame, 210 x 100, landscape
 const I=(x,y)=>[105+(x-y)*14,30+(x+y)*7];let s=`<rect x="0" y="0" width="210" height="100" rx="10" fill="#2a2118"/>`;
 for(let y=0;y<5;y++)for(let x=0;x<5;x++){const[a,b]=I(x,y),[c,d]=I(x+1,y),[e,g]=I(x+1,y+1),[k,l]=I(x,y+1);let f=(x+y)%2?'#56703f':'#5c7744';
  if((kind=='row'||kind=='sweep'||kind=='after'||kind=='grid'||kind=='seed'||kind=='grow')&&y==2)f='#6a4e32';
  if(kind=='grid'&&y==2)f=x<3?'#4a8a3a':'#a8463a';s+=`<polygon points="${a},${b} ${c},${d} ${e},${g} ${k},${l}" fill="${f}" stroke="rgba(255,240,200,.08)"/>`}
 const P=(x,y)=>I(x,y);const ring=(x,y,c)=>{const[a,b]=P(x,y);return `<ellipse cx="${a}" cy="${b}" rx="13" ry="6.5" fill="none" stroke="${c}" stroke-width="2"/>`};
 const bush=(x,y,n=4)=>{const[a,b]=P(x,y);return `<ellipse cx="${a}" cy="${b-7}" rx="9" ry="7" fill="#4a6e38"/>`+Array.from({length:n},(_,k)=>`<circle cx="${a-5+k*3.4}" cy="${b-9+(k%2)*4}" r="1.6" fill="#3d4fa8"/>`).join('')};
 const pea=(x,y,ripe=true)=>{const[a,b]=P(x,y);return `<line x1="${a}" y1="${b}" x2="${a}" y2="${b-18}" stroke="#7a5c3a" stroke-width="1.5"/><path d="M${a},${b} q4,-9 0,-18" stroke="#6a9a48" stroke-width="2" fill="none"/>`+(ripe?`<ellipse cx="${a+3}" cy="${b-10}" rx="1.6" ry="3.4" fill="#8ac04a"/>`:'')};
 const tree=(x,y,fallen=false)=>{const[a,b]=P(x,y);return fallen?`<line x1="${a}" y1="${b}" x2="${a+40}" y2="${b+6}" stroke="#5a4030" stroke-width="5"/><ellipse cx="${a+48}" cy="${b+4}" rx="16" ry="9" fill="#2f5a3a"/>`:`<rect x="${a-2}" y="${b-26}" width="4" height="26" fill="#5a4030"/><polygon points="${a-14},${b-14} ${a},${b-46} ${a+14},${b-14}" fill="#2f5a3a"/>`};
 const player=(x,y)=>{const[a,b]=P(x,y);return `<circle cx="${a}" cy="${b-17}" r="3.5" fill="#e6b54a"/><ellipse cx="${a}" cy="${b-8}" rx="3" ry="7" fill="#e6b54a"/>`};
 const use=t=>t?`<rect x="140" y="74" width="62" height="20" rx="10" fill="rgba(120,40,20,.8)" stroke="#c08a2a"/><text x="171" y="88" text-anchor="middle" fill="#fff3d6" font-size="9" font-weight="700">${t}</text>`:'';
 const toast=t=>`<rect x="58" y="6" width="94" height="16" rx="8" fill="rgba(0,0,0,.55)"/><text x="105" y="17" text-anchor="middle" fill="#fff3d6" font-size="8.5">${t}</text>`;
 const bagIcon=`<rect x="186" y="6" width="16" height="14" rx="3" fill="#8a5a3a"/>`;
 switch(kind){
  case 'patch':s+=bush(2,2)+bush(2.8,1.7,3)+ring(2.4,1.9,col||'#e6b54a')+player(3.6,3);break;
  case 'pick':s+=bush(2,2,2)+bush(2.8,1.7,1)+ring(2.4,1.9,'#7fd36b')+player(3,2.6)+`<circle cx="118" cy="44" r="2" fill="#3d4fa8"/><path d="M118,44 q20,-30 70,-30" stroke="#fff" stroke-dasharray="2 2" fill="none"/>`;break;
  case 'bag':s+=bush(2,2,2)+player(3,2.6)+toast(label||'+3 blueberries')+bagIcon+`<circle cx="194" cy="13" r="7" fill="none" stroke="#7fd36b"/>`;break;
  case 'basket':s+=[1,1.8].map(x=>pea(x,2.5,false)).join('')+player(3,3.4)+toast('+12 peas')+bagIcon+`<circle cx="194" cy="13" r="7" fill="none" stroke="#7fd36b"/>`;break;
  case 'regrow':s+=bush(2,2,1)+ring(2.4,1.9,'#8a8a8a')+`<rect x="60" y="74" width="90" height="16" rx="8" fill="rgba(0,0,0,.55)"/><text x="105" y="85" text-anchor="middle" fill="#cfcfcf" font-size="8">ripe again in 4 days</text>`;break;
  case 'row':s+=[1,1.8,2.6,3.4].map(x=>pea(x,2.5)+ring(x,2.5,'#7fd36b')).join('')+player(3.6,4);break;
  case 'sweep':s+=[1,1.8,2.6,3.4].map((x,i)=>pea(x,2.5,i>1)).join('')+player(2.2,3.3)+`<path d="M60,70 Q105,58 150,46" stroke="#fff3d6" stroke-width="2" fill="none" stroke-dasharray="4 3"/><polygon points="150,46 142,46 146,52" fill="#fff3d6"/>`;break;
  case 'after':s+=[1,1.8].map(x=>pea(x,2.5,false)+ring(x,2.5,'#8a8a8a')).join('')+player(3.6,4)+toast('peas fruit again in 5 days');break;
  case 'tree':s+=tree(2,2)+ring(2,2,'#7fd36b')+player(3.4,3)+`<path d="M${P(3.4,3)[0]+4},${P(3.4,3)[1]-14} l8,-8" stroke="#9a9a9a" stroke-width="2"/>`;break;
  case 'swing':s+=tree(2,2)+player(2.9,2.8)+`<rect x="40" y="76" width="90" height="10" rx="5" fill="#1a1410" stroke="#c08a2a"/><rect x="78" y="76" width="12" height="10" fill="#7fd36b" opacity=".7"/><rect x="83" y="73" width="3" height="16" fill="#fff3d6"/>`;break;
  case 'fall':s+=tree(1.6,2,true)+player(3,3.2)+[0,1,2].map(k=>`<rect x="${120+k*10}" y="${62+k*3}" width="9" height="5" rx="2" fill="#8a6a44"/>`).join('')+toast('+4 logs');break;
  case 'stump':{const[a,b]=P(2,2);s+=`<ellipse cx="${a}" cy="${b-2}" rx="5" ry="3" fill="#7a5a3a"/><path d="M${a},${b-3} q2,-8 -1,-12" stroke="#6a9a48" stroke-width="1.5" fill="none"/>`+toast('resprouts in a year');break}
  case 'bagopen':s+=player(2.5,3)+`<rect x="120" y="10" width="82" height="80" rx="6" fill="#3a2a1c" stroke="#c08a2a"/>`+[0,1,2,3,4,5].map(k=>`<rect x="${126+(k%3)*25}" y="${18+Math.floor(k/3)*26}" width="20" height="20" rx="3" fill="${k==1?'#c08a2a':'#5a4030'}"/>`).join('')+`<text x="161" y="80" text-anchor="middle" fill="#fff3d6" font-size="8">pea seed ×6</text>`;break;
  case 'grid':s+=player(3.8,4)+`<text x="40" y="92" fill="#fff3d6" font-size="8">green: fits · red: too shady</text>`;break;
  case 'seed':{s+=player(3.8,4);const[a,b]=P(1.5,2.5);s+=`<path d="M${a},${b} q2,-5 0,-8" stroke="#6a9a48" stroke-width="2" fill="none"/>`+ring(1.5,2.5,'#8a8a8a');break}
  case 'grow':s+=[1,1.8,2.6].map((x,i)=>pea(x,2.5,i==2)).join('')+player(3.8,4)+`<text x="16" y="16" fill="#7fc8e8" font-size="8">watered ✓</text>`;break;
  case 'press':s+=bush(2,2)+player(2.9,2.6)+`<circle cx="105" cy="50" r="16" fill="none" stroke="#e6b54a" stroke-width="3" stroke-dasharray="70 30"/>`;break;
  case 'codex':s=`<rect x="0" y="0" width="210" height="100" rx="10" fill="#f2ead2"/><rect x="10" y="10" width="70" height="80" fill="#fff" stroke="#c8b48a"/>`+`<ellipse cx="45" cy="58" rx="20" ry="16" fill="#4a6e38"/><line x1="45" y1="74" x2="45" y2="84" stroke="#5a4030" stroke-width="2"/>`+[0,1,2,3,4,5].map(k=>`<circle cx="${33+k*5}" cy="${54+(k%2)*8}" r="2.6" fill="#3d4fa8"/>`).join('')+`<text x="45" y="22" text-anchor="middle" font-size="7" fill="#5a4030">Vaccinium</text>`+`<text x="90" y="24" font-size="10" font-weight="700" fill="#3a2a1c">Blueberry</text><text x="90" y="38" font-size="8" fill="#5a4030">stages ● ● ● ○ ○</text><text x="90" y="50" font-size="8" fill="#5a4030">seasons ✓ summer ○ fall</text><text x="90" y="62" font-size="8" fill="#5a4030">grows: taiga edges</text><text x="90" y="78" font-size="8" fill="#2f8a4a">new entry</text>`;break;
  case 'reward':s=`<rect x="0" y="0" width="210" height="100" rx="10" fill="#f2ead2"/><text x="105" y="26" text-anchor="middle" font-size="10" font-weight="700" fill="#3a2a1c">Shrubs: 6 of 6</text>`+[0,1,2,3,4,5].map(k=>`<circle cx="${45+k*24}" cy="48" r="9" fill="#4a6e38" stroke="#c08a2a"/>`).join('')+`<text x="105" y="80" text-anchor="middle" font-size="9" fill="#2f8a4a">+ research, + rare seeds</text>`;break}
 return s+(['codex','reward'].includes(kind)?'':use(label))}
function puDraw(){let h='';Object.entries(PU).forEach(([k,a])=>{
  h+=`<h3 style="margin:10px 0 2px;font-size:16px">${a.title}</h3><svg viewBox="0 0 900 140" style="width:100%;max-width:900px">`+a.frames.map((f,i)=>`<g transform="translate(${i*225},0)">${puPhone(f[2],f[3])}<text x="0" y="116" font-size="12" font-weight="700" fill="#18211f">${i+1}. ${f[0]}</text></g>`+(i<3?`<text x="${i*225+214}" y="55" font-size="18" fill="#c08a2a">›</text>`:'')).join('')+`</svg>`+
  `<div class="row" style="gap:12px">${a.frames.map((f,i)=>`<p class="note" style="flex:1;min-width:180px;margin:0">${i+1}. ${f[1]}</p>`).join('')}</div><p style="margin:4px 0 0"><b>Rules:</b> ${a.rules}</p>`});
 return h}
