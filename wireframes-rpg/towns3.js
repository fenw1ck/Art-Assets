/* RPG wireframes, section 16: five towns, third pass (9 Dec 2026).
   Owner's brief: Tidal = a real ocean-worthy ship, then that ship on stilts; Cotyledon = full hanging gardens,
   silhouette unlike a basic home; Basket = houses far apart with wraparound porches, rocking chairs, gabled
   windows and arches between the posts, plus an old-west store street (no prairie-dog holes); Ruby = homes in a
   blown-out volcanic cone, lava tubes as optional slides between levels, stalactites and stalagmites, the mine
   mouth at the bottom, a hidden tube deeper into the mines found later; Coldspot = carved into the glacier,
   destroyed inside the blast radius, intact homes outside it with dogleg entrances and light reflected deep
   into the ice.
   Loaded before the page's main script; it only defines things. Uses f1, door, win, seaWin from that script
   at call time. Every scene is 960 x 600; the town cards show the same scene scaled down. */

let T3id=0; // unique ids for clip paths and gradients (a scene is drawn twice: card and big)
const T3=(a,d=1)=>Math.round(a*10**d)/10**d;
// a label with a light halo, for the cutaway scenes
const lab=(x,y,t,o={})=>`<text x="${x}" y="${y}" font-family="system-ui,sans-serif" font-size="${o.s||13}" font-weight="600" text-anchor="${o.a||'start'}" fill="${o.c||'#1c2422'}" stroke="${o.h||'rgba(255,255,255,.85)'}" stroke-width="3.2" paint-order="stroke" stroke-linejoin="round">${t}</text>`;
const leader=(x1,y1,x2,y2,c='#1c2422')=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c}" stroke-width="1" opacity=".7"/><circle cx="${x2}" cy="${y2}" r="2" fill="${c}"/>`;
const ripple=(x,y,w=20,c='#e8fbff',op=.6)=>`<path d="M${x},${y} q${w/4},-3 ${w/2},0 q${w/4},3 ${w/2},0" fill="none" stroke="${c}" stroke-width="1.6" opacity="${op}"/>`;
function person(x,y,s=1,c='#7a3a2a',o={}){ // a small standing figure (feet at x,y)
 const h=26*s;let p=`<circle cx="${x}" cy="${T3(y-h)}" r="${T3(3.6*s)}" fill="#d9a77a"/><path d="M${T3(x-4*s)},${T3(y-h+5*s)} h${T3(8*s)} l${T3(1.5*s)},${T3(12*s)} h${T3(-11*s)} Z" fill="${c}"/>`;
 p+=`<line x1="${T3(x-2*s)}" y1="${T3(y-h+17*s)}" x2="${T3(x-2.5*s)}" y2="${y}" stroke="#3a2a20" stroke-width="${T3(2*s)}"/><line x1="${T3(x+2*s)}" y1="${T3(y-h+17*s)}" x2="${T3(x+2.5*s)}" y2="${y}" stroke="#3a2a20" stroke-width="${T3(2*s)}"/>`;
 if(o.wave)p+=`<line x1="${T3(x+4*s)}" y1="${T3(y-h+7*s)}" x2="${T3(x+9*s)}" y2="${T3(y-h-3*s)}" stroke="${c}" stroke-width="${T3(2*s)}"/>`;
 return p}

/* ================= the ship (reusable) =================
   Local frame: length 400 (stern -200, bow +200), keel bottom y = 0, up is negative.
   ship(o) returns markup in local units; place it with <g transform="translate(x,y) scale(s)">.
   o.col hull paint, o.band wale colour, o.afloat: waterline at y=-34 with the sea over the lower hull,
   o.home: the Tidal version (deck house, laundry, plants, lit windows), o.sails: 'furled' | 'set'. */
const sheer=x=>-100-0.00062*x*x-(x>0?0.00012*x*x:0);
function ship(o={}){
 const id='sh'+(++T3id),col=o.col||'#3d5a6e',band=o.band||'#c8a04a',home=!!o.home;
 let top=[];for(let x=-196;x<=204;x+=12)top.push([x,sheer(x)]);top.push([206,sheer(206)]);
 const hull=`M${top.map(([x,y])=>`${x},${T3(y)}`).join(' L')} Q196,-48 150,-4 Q146,0 138,0 L-138,0 Q-170,0 -182,-40 L-188,-62 L-196,${T3(sheer(-196))} Z`;
 let s=`<defs><clipPath id="${id}"><path d="${hull}"/></clipPath><linearGradient id="${id}g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".18"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".28"/></linearGradient></defs>`;
 // masts and rigging behind the hull's far side are drawn first
 const masts=[[-40,470],[95,410]]; // x, height above keel
 masts.forEach(([mx,mh])=>{const d=sheer(mx),t=-mh;
  s+=`<rect x="${mx-4.5}" y="${t}" width="9" height="${T3(d-t)}" fill="#8a6038"/><rect x="${mx-4.5}" y="${t}" width="3" height="${T3(d-t)}" fill="#b08050"/>`;
  // fighting top and a lookout platform
  s+=`<rect x="${mx-20}" y="${t+38}" width="40" height="6" fill="#5a3a20"/><rect x="${mx-3}" y="${t-30}" width="6" height="32" fill="#8a6038"/>`;
  // yards with sails
  [[t+70,120],[t+170,150],[t+270,170]].forEach(([yy,w],i)=>{
   if(o.sails=='set'){s+=`<path d="M${mx-w/2},${yy} Q${mx},${yy-6} ${mx+w/2},${yy} Q${mx+w/2+14},${yy+50+i*6} ${mx+w/2-6},${yy+92+i*4} Q${mx},${yy+100+i*4} ${mx-w/2+6},${yy+92+i*4} Q${mx-w/2+14},${yy+50+i*6} ${mx-w/2},${yy} Z" fill="#f2ead2" stroke="#b8a87a"/><path d="M${mx+w*.2},${yy+4} Q${mx+w*.3},${yy+50} ${mx+w*.2},${yy+92}" fill="none" stroke="#d8ccaa" stroke-width="2"/>`}
   s+=`<line x1="${mx-w/2}" y1="${yy}" x2="${mx+w/2}" y2="${yy}" stroke="#5a3a20" stroke-width="5" stroke-linecap="round"/>`;
   if(o.sails!='set')s+=`<path d="M${mx-w/2+6},${yy+2} Q${mx},${yy+14} ${mx+w/2-6},${yy+2} Q${mx},${yy+6} ${mx-w/2+6},${yy+2} Z" fill="#efe4c4" stroke="#b8a87a"/>`;});
  // shrouds and ratlines (the climbable ladders of rope)
  [-1,1].forEach(sd=>{const bx=mx+sd*30,by=d+2;s+=`<line x1="${bx}" y1="${T3(by)}" x2="${mx}" y2="${t+40}" stroke="#3a2a1a" stroke-width="1.3"/><line x1="${bx+sd*8}" y1="${T3(by)}" x2="${mx}" y2="${t+40}" stroke="#3a2a1a" stroke-width="1.3"/>`;
   for(let k=1;k<12;k++){const f=k/12,y=by+(t+40-by)*f;s+=`<line x1="${T3(bx+(mx-bx)*f)}" y1="${T3(y)}" x2="${T3(bx+sd*8+(mx-bx-sd*8)*f)}" y2="${T3(y)}" stroke="#3a2a1a" stroke-width=".8"/>`}});
  // pennant
  s+=`<path d="M${mx+3},${t-28} L${mx+46},${t-22} L${mx+3},${t-16} Z" fill="${band}"/>`;
 });
 // stays: bowsprit to foremast, foremast to mainmast, mainmast to stern
 s+=`<line x1="285" y1="-176" x2="95" y2="-372" stroke="#3a2a1a" stroke-width="1.4"/><line x1="255" y1="-160" x2="95" y2="-310" stroke="#3a2a1a" stroke-width="1.2"/><line x1="95" y1="-372" x2="-40" y2="-432" stroke="#3a2a1a" stroke-width="1.2"/><line x1="-40" y1="-432" x2="-196" y2="-150" stroke="#3a2a1a" stroke-width="1.2"/>`;
 // bowsprit and jib boom
 s+=`<path d="M180,${T3(sheer(180)-4)} L292,-178 L296,-172 L190,${T3(sheer(190)+4)} Z" fill="#7a5030"/>`;
 if(o.sails=='set')s+=`<path d="M285,-176 L120,-340 L150,-150 Z" fill="#f2ead2" stroke="#b8a87a"/>`;
 // the stern castle (quarterdeck cabin) and forecastle sit above the sheer
 s+=`<path d="M-200,${T3(sheer(-200)-34)} L-112,${T3(sheer(-112)-30)} L-112,${T3(sheer(-112))} L-200,${T3(sheer(-200))} Z" fill="${col}"/><path d="M-200,${T3(sheer(-200)-34)} L-112,${T3(sheer(-112)-30)} L-112,${T3(sheer(-112)-26)} L-200,${T3(sheer(-200)-30)} Z" fill="${band}"/>`;
 [-186,-164,-142].forEach(x=>s+=`<rect x="${x}" y="${T3(sheer(x)-24)}" width="12" height="13" rx="2" fill="#ffd98a" stroke="#2a1a10" stroke-width="1.5"/>`);
 s+=`<path d="M150,${T3(sheer(150)-18)} L204,${T3(sheer(204)-20)} L204,${T3(sheer(204))} L150,${T3(sheer(150))} Z" fill="${col}"/>`;
 // the hull: paint, planking (strakes), wale band, copper bottom, shading
 s+=`<path d="${hull}" fill="${col}"/><g clip-path="url(#${id})">`;
 s+=`<rect x="-210" y="-34" width="430" height="40" fill="#b0643a"/><rect x="-210" y="-36" width="430" height="3" fill="#f0e6cc"/>`;// copper bottom, white boot-top
 for(let k=1;k<9;k++)s+=`<path d="M${top.map(([x,y])=>`${x},${T3(y+k*11+k*k*.35)}`).join(' L')}" fill="none" stroke="#000" stroke-opacity=".22" stroke-width=".9"/>`;
 // butt joints, staggered
 for(let k=1;k<8;k++)for(let x=-180+(k%3)*40;x<200;x+=120)s+=`<line x1="${x}" y1="${T3(sheer(x)+k*11+k*k*.35)}" x2="${x}" y2="${T3(sheer(x)+(k+1)*11+(k+1)*(k+1)*.35)}" stroke="#000" stroke-opacity=".16" stroke-width=".8"/>`;
 s+=`<path d="M${top.map(([x,y])=>`${x},${T3(y+16)}`).join(' L')}" fill="none" stroke="${band}" stroke-width="9"/>`;// wale
 s+=`<path d="M${top.map(([x,y])=>`${x},${T3(y+16)}`).join(' L')}" fill="none" stroke="#000" stroke-opacity=".3" stroke-width="1" transform="translate(0,4.5)"/>`;
 // portholes along the wale's lower edge (sea-glass on the Tidal homes)
 for(let x=-120;x<=130;x+=36)s+=home?seaWin(x,T3(sheer(x)+34),5.5,x*.07,'#2a1a10'):`<circle cx="${x}" cy="${T3(sheer(x)+34)}" r="4.5" fill="#1a2630" stroke="#c8a04a" stroke-width="1.6"/>`;
 s+=`<rect x="-210" y="-140" width="430" height="150" fill="url(#${id}g)"/></g>`;
 s+=`<path d="${hull}" fill="none" stroke="#1a1410" stroke-width="1.6"/>`;
 // keel, stem, sternpost, rudder with its hinges (gudgeons)
 s+=`<path d="M-140,0 L140,0 L140,5 L-140,5 Z" fill="#2a1c12"/><path d="M196,${T3(sheer(196))} Q200,-50 150,-2" fill="none" stroke="#2a1c12" stroke-width="5"/>`;
 s+=`<path d="M-188,-66 L-204,-62 L-200,4 L-170,4 Q-176,-20 -183,-40 Z" fill="#5a3a22" stroke="#1a1410" stroke-width="1.2"/>`+[-52,-30,-8].map(y=>`<rect x="-196" y="${y}" width="16" height="3" fill="#c8a04a"/>`).join('');
 s+=`<path d="M-196,${T3(sheer(-196)-34)} Q-214,${T3(sheer(-196)-60)} -190,${T3(sheer(-196)-58)}" fill="none" stroke="#e6b54a" stroke-width="3"/>`;// stern lantern bracket
 s+=`<circle cx="-198" cy="${T3(sheer(-196)-66)}" r="6" fill="#ffd98a" stroke="#5a3a20" stroke-width="2"/>`;
 // gunwale rail with stanchions
 s+=`<path d="M${top.filter(([x])=>x>-112&&x<150).map(([x,y])=>`${x},${T3(y-12)}`).join(' L')}" fill="none" stroke="#5a3a20" stroke-width="2.5"/>`;
 for(let x=-108;x<150;x+=14)s+=`<line x1="${x}" y1="${T3(sheer(x))}" x2="${x}" y2="${T3(sheer(x)-12)}" stroke="#5a3a20" stroke-width="1.6"/>`;
 // anchor at the bow and a figurehead
 s+=`<g transform="translate(168,${T3(sheer(168)+30)})"><line x1="0" y1="-14" x2="0" y2="14" stroke="#2a2a2a" stroke-width="3"/><path d="M-10,8 Q0,20 10,8" fill="none" stroke="#2a2a2a" stroke-width="3"/><circle cx="0" cy="-16" r="3" fill="none" stroke="#2a2a2a" stroke-width="2"/><line x1="-7" y1="-8" x2="7" y2="-8" stroke="#2a2a2a" stroke-width="2.5"/></g>`;
 s+=`<path d="M200,${T3(sheer(200)+6)} q14,-4 18,-16 q-10,0 -18,6 Z" fill="${band}" stroke="#5a3a20"/>`;
 // the Tidal home: a deck house between the masts, laundry, plants, a skiff on davits
 if(home){const dh=sheer(-20);
  s+=`<rect x="-100" y="${T3(dh-46)}" width="170" height="46" fill="#e8dcc0" stroke="#5a3a20" stroke-width="1.2"/><rect x="40" y="${T3(dh-46)}" width="30" height="46" fill="#000" opacity=".12"/>`;
  s+=`<path d="M-108,${T3(dh-44)} Q-15,${T3(dh-70)} 78,${T3(dh-44)} Z" fill="#7a5a3a" stroke="#3a2414"/>`;
  s+=door(-30,T3(dh-38),18,38,'#3f8a8a',{planks:2,nostep:true})+win(-80,T3(dh-34),20,16,true)+win(6,T3(dh-34),20,16,true);
  s+=[-88,-60,14,52].map((x,i)=>`<rect x="${x}" y="${T3(dh-16)}" width="22" height="7" fill="#8a5a3a"/>`+[0,1,2].map(j=>`<circle cx="${x+4+j*7}" cy="${T3(dh-19)}" r="4" fill="${['#e8553e','#f2c81e','#56a447','#e87ab0'][(i+j)%4]}"/>`).join('')).join('');
  // laundry line between the masts
  s+=`<path d="M-40,-200 Q28,-176 95,-196" fill="none" stroke="#e8e0d0" stroke-width="1.2"/>`+[[-22,'#e8553e'],[0,'#f2ead2'],[22,'#6aa0c8'],[48,'#f2c81e'],[70,'#7fd3c3']].map(([x,c])=>{const y=-200+((x+40)/135)*4+18*Math.sin((x+40)/135*Math.PI);return `<rect x="${x-6}" y="${T3(y)}" width="12" height="${14+(x%3)}" fill="${c}"/>`}).join('');
  // a skiff hanging on davits off the stern castle
  s+=`<path d="M-200,${T3(sheer(-200)-34)} Q-232,${T3(sheer(-200)-46)} -236,${T3(sheer(-200)-26)}" fill="none" stroke="#5a3a20" stroke-width="3"/><path d="M-250,${T3(sheer(-200)-8)} Q-236,${T3(sheer(-200)+6)} -222,${T3(sheer(-200)-8)} Z" fill="#c87a4a" stroke="#5a3a20"/><line x1="-236" y1="${T3(sheer(-200)-26)}" x2="-236" y2="${T3(sheer(-200)-8)}" stroke="#3a2a1a"/>`;
  // smoke from the galley stove
  s+=`<rect x="54" y="${T3(dh-66)}" width="7" height="22" fill="#4a4a4a"/><path d="M57,${T3(dh-70)} q-8,-12 2,-22 q10,-10 0,-22" fill="none" stroke="#ccc" stroke-width="3" opacity=".55"/>`;
 }
 return s}
const placeShip=(x,y,sc,o)=>`<g transform="translate(${x},${y}) scale(${sc})">${ship(o)}</g>`;

/* the ship, afloat: the reusable asset */
function shipScene(){
 let s=`<defs><linearGradient id="s3sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7cb8d8"/><stop offset=".7" stop-color="#cfe6ee"/><stop offset="1" stop-color="#eef2e6"/></linearGradient><linearGradient id="s3sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3f8aa8"/><stop offset="1" stop-color="#1c4a66"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#s3sky)"/><path d="M0,520 Q120,500 220,512 Q320,522 420,508 L420,520 L0,520 Z" fill="#9ab8a8" opacity=".6"/>`;
 s+=`<rect y="518" width="960" height="82" fill="url(#s3sea)"/>`;
 const X=470,Y=556,S=1.0;
 s+=placeShip(X,Y,S,{sails:'set',col:'#3d5a6e',band:'#c8a04a'});
 s+=`<rect y="${Y-34*S}" width="960" height="${600-(Y-34*S)}" fill="#1f5a78" opacity=".62"/>`;
 for(let k=0;k<14;k++)s+=ripple(30+k*70+(k%2)*20,Y-28+(k%3)*12,26);
 s+=`<path d="M${X+210*S},${Y-36} q30,-6 60,6 q-30,2 -60,-6" fill="#e8fbff" opacity=".8"/>`;// bow wave
 // labels: the parts that make it seaworthy
 s+=leader(110,140,X-40,Y-300)+lab(20,134,'Masts with shrouds and ratlines')+
  leader(780,120,X+275,Y-174)+lab(700,114,'Bowsprit and jib')+
  leader(120,440,X-188,Y-150)+lab(16,446,'Stern castle, cabin windows')+
  leader(110,500,X-196,Y-30)+lab(16,506,'Rudder on hinges')+
  leader(760,470,X+120,Y-60)+lab(690,476,'Planked hull, wale band')+
  leader(800,560,X+100,Y-12)+lab(740,580,'Copper bottom, keel',{h:'rgba(220,240,250,.85)'});
 return s}

/* Tidal: the same ship, many times, standing on stilts over the estuary */
function stilts(x,yHull,yMud,w,sc=1){ // pilings, cross-bracing and a cradle under a hull of width w (screen units)
 let s='';const n=6,dx=w/(n-1),x0=x-w/2;
 for(let k=0;k<n;k++){const px=x0+k*dx,top=yHull+(Math.abs(k-(n-1)/2)>1.6?-8*sc:0);
  s+=`<rect x="${T3(px-4*sc)}" y="${T3(top)}" width="${T3(8*sc)}" height="${T3(yMud-top)}" fill="#5a4030"/><rect x="${T3(px-4*sc)}" y="${T3(top)}" width="${T3(2.5*sc)}" height="${T3(yMud-top)}" fill="#7a5a40"/>`;
  s+=`<rect x="${T3(px-5*sc)}" y="${T3(yMud-26*sc)}" width="${T3(10*sc)}" height="${T3(26*sc)}" fill="#3a4a2a" opacity=".55"/>`;} // weed at the tide line
 for(let k=0;k<n-1;k++){const a=x0+k*dx,b=a+dx,y1=yHull+14*sc,y2=yMud-30*sc;
  s+=`<line x1="${T3(a)}" y1="${T3(y1)}" x2="${T3(b)}" y2="${T3(y2)}" stroke="#4a3424" stroke-width="${T3(3*sc)}"/><line x1="${T3(b)}" y1="${T3(y1)}" x2="${T3(a)}" y2="${T3(y2)}" stroke="#4a3424" stroke-width="${T3(3*sc)}"/>`}
 s+=`<rect x="${T3(x0-6*sc)}" y="${T3(yHull+4*sc)}" width="${T3(w+12*sc)}" height="${T3(7*sc)}" fill="#4a3424"/>`;// cradle beam
 return s}
function ladder(x,y1,y2,w=10,c='#a88a5a'){let s=`<line x1="${x}" y1="${y1}" x2="${x}" y2="${y2}" stroke="${c}" stroke-width="2"/><line x1="${x+w}" y1="${y1}" x2="${x+w}" y2="${y2}" stroke="${c}" stroke-width="2"/>`;for(let y=y1+8;y<y2;y+=10)s+=`<line x1="${x}" y1="${y}" x2="${x+w}" y2="${y}" stroke="${c}" stroke-width="1.6"/>`;return s}
function reeds(x,y,n=8,h=30,seed=0){let s='';for(let k=0;k<n;k++){const a=x+k*5+Math.sin(k*3.1+seed)*3,hh=h*(.6+.4*Math.abs(Math.sin(k*1.7+seed)));s+=`<path d="M${T3(a)},${y} Q${T3(a+3)},${T3(y-hh*.6)} ${T3(a+6*Math.sin(k+seed))},${T3(y-hh)}" fill="none" stroke="${k%2?'#7a8a3a':'#9aa848'}" stroke-width="1.8"/>`;if(k%3==0)s+=`<ellipse cx="${T3(a+6*Math.sin(k+seed))}" cy="${T3(y-hh+5)}" rx="2" ry="6" fill="#6a4a2a"/>`}return s}
function tidalScene(){
 let s=`<defs><linearGradient id="t3sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f2c89a"/><stop offset=".5" stop-color="#f6e0c0"/><stop offset="1" stop-color="#dfe8e0"/></linearGradient><linearGradient id="t3mud" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a7a5a"/><stop offset="1" stop-color="#5a4a36"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#t3sky)"/><circle cx="820" cy="120" r="40" fill="#fff2c8" opacity=".9"/>`;
 // far shore, marsh, open water channels
 s+=`<path d="M0,360 Q160,340 300,352 Q480,366 640,346 Q800,330 960,350 L960,380 L0,380 Z" fill="#9aa87a"/><rect y="378" width="960" height="222" fill="url(#t3mud)"/>`;
 s+=`<path d="M0,420 Q200,400 380,430 Q560,460 760,420 Q880,400 960,412 L960,470 Q820,460 700,490 Q520,520 360,480 Q180,448 0,470 Z" fill="#5f9ab0"/>`;
 s+=`<path d="M0,560 Q240,530 480,560 Q720,590 960,556 L960,600 L0,600 Z" fill="#5f9ab0"/>`;
 // the far ship (small), on stilts
 const far=[[150,350,.32,'#7a4a3a','#e8c87a'],[620,342,.28,'#4a6a5a','#e6b54a']];
 far.forEach(([x,y,sc,c,b])=>{s+=stilts(x,y,y+52,250*sc*1.1,sc)+placeShip(x,y,sc,{home:true,col:c,band:b})});
 // mid ship
 s+=stilts(760,392,470,330*.5,.5)+placeShip(760,392,.5,{home:true,col:'#2f6f7a',band:'#f2c81e'});
 // the near ship, the hero: on stilts, ladder to a skiff on the water, gangplank
 const X=360,Y=430,S=.82;
 s+=stilts(X,Y,560,330*S,S)+placeShip(X,Y,S,{home:true,col:'#3d5a6e',band:'#c8a04a'});
 s+=ladder(X+140*S,Y+sheer(140)*S+4,560,12);
 s+=`<path d="M${X+150*S+10},566 Q${X+150*S+40},580 ${X+150*S+80},566 L${X+150*S+74},576 Q${X+150*S+40},588 ${X+150*S+16},576 Z" fill="#c87a4a"/>`;
 // a landing between the ships: gangplank from the hero's bow, a rope bridge on to the next ship, a fish-drying rack
 const ly=344,lx0=552,lx1=632,by=Y+sheer(200)*S,sy=392+sheer(-186)*.5;
 s+=[lx0+4,lx0+30,lx0+54,lx1-8].map(x=>`<rect x="${x}" y="${ly}" width="5" height="${548-ly}" fill="#5a4030"/>`).join('')+`<line x1="${lx0+4}" y1="${ly+20}" x2="${lx1-4}" y2="${ly+90}" stroke="#4a3424" stroke-width="2.5"/><line x1="${lx1-4}" y1="${ly+20}" x2="${lx0+4}" y2="${ly+90}" stroke="#4a3424" stroke-width="2.5"/>`;
 s+=`<rect x="${lx0}" y="${ly}" width="${lx1-lx0}" height="8" fill="#8a6a44"/>`;
 s+=`<line x1="${lx0+6}" y1="${ly-18}" x2="${lx0+56}" y2="${ly-18}" stroke="#5a4030" stroke-width="2"/><line x1="${lx0+6}" y1="${ly-18}" x2="${lx0+6}" y2="${ly}" stroke="#5a4030" stroke-width="2"/><line x1="${lx0+56}" y1="${ly-18}" x2="${lx0+56}" y2="${ly}" stroke="#5a4030" stroke-width="2"/>`+[14,24,34,44].map(d=>`<path d="M${lx0+d},${ly-18} l-3,10 l3,3 l3,-3 Z" fill="#c8b0a0"/>`).join('');
 s+=`<path d="M${X+196*S},${T3(by+2)} L${lx0},${ly}" stroke="#8a6a44" stroke-width="5"/><path d="M${X+196*S},${T3(by-12)} L${lx0},${ly-14}" stroke="#a88a5a" stroke-width="1.5"/>`;
 s+=`<path d="M${lx1},${ly} Q${(lx1+668)/2},${ly+14} 668,${T3(sy)}" fill="none" stroke="#a88a5a" stroke-width="4" stroke-dasharray="3 2"/><path d="M${lx1},${ly-14} Q${(lx1+668)/2},${ly} 668,${T3(sy-14)}" fill="none" stroke="#8a6a44" stroke-width="1.5"/>`;
 s+=person(lx0+66,ly,.8,'#3f8a8a',{wave:1});
 // water around the feet, reeds, a heron
 s+=`<rect y="548" width="960" height="52" fill="#4f8aa0" opacity=".55"/>`+[[30,545],[250,545],[600,548],[880,545],[90,470],[860,470]].map(([x,y],i)=>reeds(x,y,9,34,i)).join('');
 for(let k=0;k<12;k++)s+=ripple(20+k*80,575+(k%2)*10,24);
 s+=`<g transform="translate(880,520)"><path d="M0,0 q-6,-24 4,-36 q6,-8 2,-16" fill="none" stroke="#5a6a7a" stroke-width="3"/><ellipse cx="2" cy="-8" rx="10" ry="16" fill="#9aaab8"/><path d="M4,-52 l14,2" stroke="#e8c050" stroke-width="2"/><line x1="0" y1="8" x2="-2" y2="26" stroke="#5a5a5a"/><line x1="4" y1="8" x2="6" y2="26" stroke="#5a5a5a"/></g>`;
 s+=lab(20,30,'High tide reaches the weed line on the stilts; floods pass underneath',{s:14});
 return s}

/* ================= Cotyledon: hanging gardens ================= */
function leafy(x,y,r,seed=0,cs=['#3f7a2e','#56a447','#6ab84f','#2f6a26']){ // a mound of foliage
 let s='';for(let k=0;k<7;k++){const a=k*.9+seed,d=r*.55*Math.abs(Math.sin(k*1.3+seed));s+=`<circle cx="${T3(x+Math.cos(a)*d)}" cy="${T3(y+Math.sin(a)*d*.6)}" r="${T3(r*(.45+.2*Math.abs(Math.cos(k+seed))))}" fill="${cs[k%cs.length]}"/>`}return s}
function trail(x,y,len,seed=0){ // a trailing vine hanging down a wall, with flowers
 let s=`<path d="M${x},${y} q${T3(5*Math.sin(seed))},${len*.3} ${T3(-3*Math.cos(seed))},${len*.6} t${T3(4*Math.sin(seed*2))},${len*.4}" fill="none" stroke="#3f7a2e" stroke-width="2.2"/>`;
 for(let k=1;k<9;k++){const yy=y+len*k/9,xx=x+3*Math.sin(k*1.3+seed);s+=`<ellipse cx="${T3(xx-3)}" cy="${T3(yy)}" rx="3.6" ry="2.2" fill="${k%2?'#56a447':'#3f8a3a'}" transform="rotate(-30 ${T3(xx-3)} ${T3(yy)})"/><ellipse cx="${T3(xx+3)}" cy="${T3(yy+2)}" rx="3.6" ry="2.2" fill="#4a9a3e" transform="rotate(30 ${T3(xx+3)} ${T3(yy+2)})"/>`;
  if((k+Math.round(seed))%3==0)s+=`<circle cx="${T3(xx)}" cy="${T3(yy+1)}" r="2.4" fill="${['#e8553e','#f2c81e','#e87ab0','#f0f0f0'][(k+Math.round(seed*3))%4]}"/>`}
 return s}
function windowBox(x,y,w,seed=0){ // a planter under a window, overflowing
 let s=`<rect x="${x-3}" y="${y}" width="${w+6}" height="8" fill="#8a5a3a"/><rect x="${x-3}" y="${y}" width="${w+6}" height="2" fill="#a87a4a"/>`;
 for(let k=0;k<Math.max(3,w/6);k++){const fx=x+k*6+2;s+=`<circle cx="${fx}" cy="${y-3}" r="4.2" fill="${k%2?'#56a447':'#3f8a3a'}"/>`;
  if((k+seed)%2==0)s+=`<circle cx="${fx}" cy="${y-6}" r="2.6" fill="${['#e8553e','#f2c81e','#e87ab0','#a85ad0'][(k+seed)%4]}"/>`}
 s+=trail(x+2,y+8,16+seed%3*6,seed)+trail(x+w-2,y+8,22-seed%3*4,seed+1);return s}
function cotyHouse(x,y,w,h,o={}){ // a mud-brick house with a planted roof; y = ground, returns markup
 const c=o.c||'#c2a06a',top=y-h;let s='';
 s+=`<rect x="${x}" y="${top}" width="${w}" height="${h}" fill="${c}"/><rect x="${x+w-w*.14}" y="${top}" width="${T3(w*.14)}" height="${h}" fill="#000" opacity=".12"/>`;
 for(let r=top+8;r<y;r+=9)s+=`<line x1="${x}" y1="${r}" x2="${x+w}" y2="${r}" stroke="#a07e4a" stroke-width=".5" opacity=".6"/>`;
 // roof garden: parapet, soil, raised beds, a little fruit tree, a pergola with vines
 s+=`<rect x="${x-4}" y="${top-8}" width="${w+8}" height="8" fill="#b08a56"/>`+Array.from({length:Math.ceil(w/28)},(_,k)=>leafy(x+8+k*28,top-14-6*Math.abs(Math.sin(k*1.9+x)),20+4*Math.abs(Math.cos(k+x)),x+k,k%3==1?['#3f7a2e','#56a447','#e87ab0','#2f6a26']:['#3f7a2e','#56a447','#6ab84f','#2f6a26'])).join('');
 // a green curtain spilling over the parapet
 for(let gx=x-4;gx<x+w+4;gx+=7){const L=10+14*Math.abs(Math.sin(gx*.37));s+=`<ellipse cx="${gx}" cy="${T3(top+L/2-4)}" rx="6" ry="${T3(L/2+4)}" fill="${Math.round(gx/7)%2?'#3f8a3a':'#56a447'}"/>`}
 if(o.tree)s+=`<rect x="${x+w*.62}" y="${top-50}" width="4" height="40" fill="#6a4a2a"/>`+leafy(x+w*.62+2,top-54,22,x+3)+[0,1,2,3].map(k=>`<circle cx="${T3(x+w*.62-10+k*8)}" cy="${T3(top-50+(k%2)*8)}" r="3" fill="#e87a2a"/>`).join('');
 if(o.pergola){const px=x+w*.08,pw=w*.4;s+=[0,1,2].map(k=>`<rect x="${T3(px+k*pw/2)}" y="${top-44}" width="3" height="36" fill="#7a5a3a"/>`).join('')+`<rect x="${T3(px-4)}" y="${top-46}" width="${T3(pw+10)}" height="4" fill="#7a5a3a"/>`+leafy(px+pw*.3,top-50,14,x+4,['#56a447','#3f8a3a','#7a3a8a'])+leafy(px+pw*.8,top-48,12,x+5,['#56a447','#3f8a3a','#7a3a8a'])}
 // vines cascading over the parapet down the walls
 for(let k=0;k<Math.floor(w/16);k++)s+=trail(x+6+k*16,top+8,h*(.3+.45*Math.abs(Math.sin(k*2.1+x))),k+x*.1);
 // windows with boxes, a trellised door
 (o.wins||[]).forEach(([wx,wy],i)=>{s+=win(x+wx,top+wy,16,18,i%2==0)+windowBox(x+wx,top+wy+19,16,i)});
 if(o.door!==undefined){const dx=x+o.door;s+=door(dx,y-34,20,34,'#3f6a8a',{arch:true,planks:2})+`<path d="M${dx-8},${y} V${y-36} Q${dx+10},${y-56} ${dx+28},${y-36} V${y}" fill="none" stroke="#7a5a3a" stroke-width="3"/>`+leafy(dx+10,y-50,10,dx,['#56a447','#3f8a3a','#e87ab0'])+trail(dx-8,y-38,30,dx)+trail(dx+28,y-38,28,dx+1)}
 return s}
function cotyledonScene(){
 let s=`<defs><linearGradient id="c3sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8cc4e8"/><stop offset="1" stop-color="#e8f2e4"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#c3sky)"/>`;
 // the valley: dry hills beyond, green irrigated floor, a canal
 s+=`<path d="M0,250 Q160,200 320,236 Q520,190 700,230 Q840,200 960,224 L960,330 L0,330 Z" fill="#d8c49a"/><path d="M0,300 Q480,280 960,300 L960,600 L0,600 Z" fill="#7aa852"/>`;
 for(let k=0;k<9;k++)s+=`<path d="M${k*120-40},330 L${k*120+120},600" stroke="#6a9a46" stroke-width="10" opacity=".6"/>`;// crop rows
 // the house cluster: terraces stepping up, each roof a garden, a water wheel lifting water to a cistern and an aqueduct to the roofs
 // a canal along the front and a noria (water wheel) lifting water to a cistern on the tallest roof
 s+=`<path d="M0,486 Q480,476 960,488 L960,512 Q480,500 0,510 Z" fill="#3f7896"/>`+[60,260,520,780].map(x=>ripple(x,496,30)).join('');
 const wx=820,wy=430;s+=`<circle cx="${wx}" cy="${wy}" r="62" fill="none" stroke="#7a5c3a" stroke-width="6"/>`+Array.from({length:12},(_,k)=>{const a=k*Math.PI/6;return `<line x1="${wx}" y1="${wy}" x2="${T3(wx+62*Math.cos(a))}" y2="${T3(wy+62*Math.sin(a))}" stroke="#7a5c3a" stroke-width="3"/><rect x="${T3(wx+62*Math.cos(a)-6)}" y="${T3(wy+62*Math.sin(a)-5)}" width="12" height="10" fill="#9a7a4a" stroke="#5a3a20"/>`}).join('')+`<circle cx="${wx}" cy="${wy}" r="8" fill="#5a3a20"/><rect x="${wx-70}" y="${wy-4}" width="10" height="${486-wy+4}" fill="#8a6a44"/><rect x="${wx+60}" y="${wy-4}" width="10" height="${486-wy+4}" fill="#8a6a44"/>`;
 // aqueduct from the wheel top to the tall house's cistern, with arches
 s+=`<path d="M${wx},${wy-66} L${wx},${wy-80} L436,${470-260-30} L436,${470-260-20}" fill="none" stroke="#a07e4a" stroke-width="10"/><path d="M${wx},${wy-80} L436,${470-260-30}" fill="none" stroke="#5fa8c8" stroke-width="3"/>`;
 for(let k=0;k<6;k++){const t=(k+.5)/6,x=wx+(436-wx)*t,y=wy-80+((470-260-30)-(wy-80))*t;s+=`<rect x="${T3(x-3)}" y="${T3(y+4)}" width="6" height="${T3(470-y-4)}" fill="#a07e4a"/><path d="M${T3(x-30)},${T3(y+8)} Q${T3(x-15)},${T3(y+26)} ${T3(x)},${T3(y+8)}" fill="none" stroke="#a07e4a" stroke-width="4"/>`}
 s+=cotyHouse(300,470,140,260,{wins:[[30,30],[90,30],[30,100],[90,100],[30,170],[90,170]],door:40,tree:true,c:'#caa874'});
 s+=cotyHouse(430,470,150,190,{wins:[[20,30],[90,30],[20,90],[90,90],[20,140]],door:96,pergola:true});
 s+=cotyHouse(190,470,120,150,{wins:[[18,30],[70,30],[18,90]],door:60,pergola:true,c:'#bc9a62'});
 s+=cotyHouse(570,470,180,120,{wins:[[24,30],[90,30],[150,30],[24,76],[150,76]],door:96,tree:true});
 s+=`<rect x="420" y="${470-260-46}" width="36" height="26" fill="#a07e4a"/><rect x="420" y="${470-260-46}" width="36" height="5" fill="#5fa8c8"/>`;
 // channels down the terraces (water falling garden to garden)
 s+=`<path d="M438,${470-260} L438,${470-190} M560,${470-190} L560,${470-120}" stroke="#5fa8c8" stroke-width="3" opacity=".8"/>`;
 // the basic house far off for scale of difference (silhouette only)
 s+=`<rect x="70" y="300" width="40" height="26" fill="#b89a6a"/><rect x="66" y="298" width="48" height="4" fill="#a08050"/>`+lab(56,290,'a plain house',{s:11});
 s+=person(612,486,.9,'#7a3a8a')+person(250,486,.9,'#3f6a8a');
 return s}

/* ================= Basket: porch houses far apart, and the store street ================= */
const SK=-0.5833; // the side face recedes: for each unit across, it rises 0.58
function rocker(x,y,s=1,c='#6a3a1e',flip=false){ // a rocking chair in profile, feet at y
 const f=flip?-1:1,X=v=>T3(x+f*v*s),Y=v=>T3(y+v*s);
 return `<path d="M${X(-11)},${Y(-1)} Q${X(0)},${Y(5)} ${X(12)},${Y(-2)}" fill="none" stroke="${c}" stroke-width="${T3(2*s)}"/>`+
  `<line x1="${X(-6)}" y1="${Y(1)}" x2="${X(-6)}" y2="${Y(-12)}" stroke="${c}" stroke-width="${T3(1.6*s)}"/><line x1="${X(6)}" y1="${Y(1)}" x2="${X(6)}" y2="${Y(-12)}" stroke="${c}" stroke-width="${T3(1.6*s)}"/>`+
  `<rect x="${Math.min(X(-8),X(8))}" y="${Y(-13)}" width="${T3(16*s)}" height="${T3(2.5*s)}" fill="${c}"/>`+
  `<path d="M${X(-7)},${Y(-13)} L${X(-11)},${Y(-34)}" stroke="${c}" stroke-width="${T3(2*s)}"/><path d="M${X(-2)},${Y(-13)} L${X(-6)},${Y(-33)}" stroke="${c}" stroke-width="${T3(1.2*s)}"/>`+
  `<path d="M${X(-12)},${Y(-34)} L${X(-5)},${Y(-34)}" stroke="${c}" stroke-width="${T3(2.4*s)}"/><path d="M${X(-9)},${Y(-22)} L${X(8)},${Y(-22)}" stroke="${c}" stroke-width="${T3(1.6*s)}"/>`}
function porchHouse(o={}){ // local frame: front face x 0..300, ground y 0; side face recedes 96 across, 56 up
 const W=300,H=190,D=96,wall=o.wall||'#e8dcb4',trim='#f8f4ea',sh=o.shutter||'#3f6a4a',roof=o.roof||'#5a4a44';
 let s='';
 // side wall (skewed), with two windows
 s+=`<g transform="matrix(1,${SK},0,1,${W},0)"><rect x="0" y="${-H}" width="${D}" height="${H}" fill="${wall}"/><rect x="0" y="${-H}" width="${D}" height="${H}" fill="#000" opacity=".14"/>`;
 for(let r=-H+7;r<0;r+=7)s+=`<line x1="0" y1="${r}" x2="${D}" y2="${r}" stroke="#000" stroke-opacity=".1" stroke-width=".7"/>`;
 s+=win(30,-160,18,30,false)+win(30,-90,18,34,true)+`</g>`;
 // front wall, clapboard, windows with shutters
 s+=`<rect x="0" y="${-H}" width="${W}" height="${H}" fill="${wall}"/>`;for(let r=-H+7;r<0;r+=7)s+=`<line x1="0" y1="${r}" x2="${W}" y2="${r}" stroke="#000" stroke-opacity=".1" stroke-width=".7"/>`;
 [[40,-170],[150,-170],[240,-170],[40,-92],[240,-92]].forEach(([x,y],i)=>{s+=`<rect x="${x-9}" y="${y}" width="7" height="38" fill="${sh}"/><rect x="${x+20}" y="${y}" width="7" height="38" fill="${sh}"/>`+win(x,y,18,38,i>2)+`<rect x="${x-3}" y="${y-5}" width="24" height="4" fill="${trim}"/>`});
 // roof: main gable across, right gable end on the side face, a front cross-gable with an arched gable window, two dormers
 const rh=74;
 s+=`<polygon points="-12,${-H} ${W+12},${-H} ${W+D/2},${-H-28-rh} ${-12+D/2},${-H-28-rh}" fill="${roof}"/>`;
 s+=`<polygon points="${W},${-H} ${W+D},${T3(-H+D*SK)} ${W+D/2},${-H-28-rh}" fill="${wall}"/><polygon points="${W},${-H} ${W+D},${T3(-H+D*SK)} ${W+D/2},${-H-28-rh}" fill="#000" opacity=".1"/>`;
 s+=`<g transform="matrix(1,${SK},0,1,${W},0)">`+`<path d="M${D/2-10},${-H-10} V${-H-30} a10,10 0 0 1 20,0 V${-H-10} Z" fill="#ffd98a" stroke="${trim}" stroke-width="3"/></g>`;
 s+=`<line x1="${W+12}" y1="${-H}" x2="${W+D/2}" y2="${-H-28-rh}" stroke="${trim}" stroke-width="3"/><line x1="${W+D/2}" y1="${-H-28-rh}" x2="${W+D+6}" y2="${T3(-H+D*SK+4)}" stroke="${trim}" stroke-width="3"/>`;
 // cross-gable over the left bay
 s+=`<polygon points="10,${-H} 130,${-H} 70,${-H-88}" fill="${wall}"/><polygon points="2,${-H+2} 70,${-H-96} 138,${-H+2} 130,${-H+2} 70,${-H-84} 10,${-H+2}" fill="${trim}"/>`;
 s+=`<path d="M58,${-H-14} V${-H-44} a12,12 0 0 1 24,0 V${-H-14} Z" fill="#ffd98a" stroke="${trim}" stroke-width="3"/><line x1="70" y1="${-H-56}" x2="70" y2="${-H-14}" stroke="${trim}" stroke-width="1.5"/>`;
 // fish-scale shingles in the cross-gable
 for(let r=0;r<4;r++)for(let k=0;k<6-r;k++)s+=`<path d="M${T3(26+r*10+k*16)},${-H-8-r*14} a8,6 0 0 0 16,0" fill="none" stroke="#c8b890" stroke-width="1"/>`;
 // dormers
 [[175,-H-34],[238,-H-34]].forEach(([x,y])=>{s+=`<rect x="${x}" y="${y}" width="30" height="26" fill="${wall}"/><polygon points="${x-5},${y+2} ${x+15},${y-18} ${x+35},${y+2}" fill="${roof}" stroke="${trim}" stroke-width="2"/>`+win(x+7,y+4,16,18,true)});
 s+=`<rect x="200" y="${-H-70}" width="14" height="40" fill="#8a4a3a"/><rect x="198" y="${-H-74}" width="18" height="5" fill="#6a3a2a"/>`;// chimney
 // the wraparound porch: floor, roof, turned posts, arches between them, rail, steps, rocking chairs
 const pf=-26,pr=-112,pd=34; // porch floor height, porch roof height, depth forward
 // side run of the porch (skewed), drawn first
 s+=`<g transform="matrix(1,${SK},0,1,${W},0)">`;
 s+=`<rect x="0" y="${pf}" width="${D+6}" height="8" fill="#9a8a70"/><rect x="0" y="${pr-12}" width="${D+6}" height="10" fill="${roof}"/>`;
 for(let k=0;k<3;k++){const px=10+k*42;s+=`<rect x="${px}" y="${pr}" width="5" height="${pf-pr}" fill="${trim}"/>`;if(k<2)s+=`<path d="M${px+5},${pr} Q${px+26},${pr+26} ${px+42},${pr} Z" fill="${trim}"/>`}
 s+=`<rect x="0" y="${pf-24}" width="${D+6}" height="3" fill="${trim}"/>`+Array.from({length:12},(_,k)=>`<rect x="${4+k*8}" y="${pf-22}" width="2" height="22" fill="${trim}"/>`).join('')+`</g>`;
 // front run, standing forward of the wall
 s+=`<g transform="translate(${-pd*.6},${pd*.35})">`;
 s+=`<rect x="-10" y="${pf}" width="${W+pd*.6+16}" height="10" fill="#9a8a70"/><rect x="-10" y="${pf}" width="${W+pd*.6+16}" height="3" fill="#b8a888"/>`;
 s+=`<polygon points="-16,${pr} ${W+pd*.6+12},${pr} ${W+pd*.6+12+pd*.6},${pr-pd*.35-10} ${-16+pd*.6},${pr-pd*.35-10}" fill="${roof}"/><rect x="-16" y="${pr}" width="${W+pd*.6+28}" height="6" fill="${trim}"/>`;
 const posts=[-6,58,122,186,250,W+pd*.6];
 posts.forEach((px,k)=>{s+=`<rect x="${px}" y="${pr+6}" width="6" height="${pf-pr-6}" fill="${trim}"/><rect x="${px-1.5}" y="${pf-8}" width="9" height="8" fill="${trim}"/><rect x="${px-1}" y="${pr+6}" width="8" height="5" fill="${trim}"/>`;
  if(k<posts.length-1){const nx=posts[k+1];s+=`<path d="M${px+6},${pr+6} L${nx},${pr+6} L${nx},${pr+12} Q${T3((px+6+nx)/2)},${pr+44} ${px+6},${pr+12} Z" fill="${trim}"/><path d="M${px+6},${pr+12} Q${T3((px+6+nx)/2)},${pr+44} ${nx},${pr+12}" fill="none" stroke="#c8c0a8" stroke-width="1"/>`;
   for(let b=1;b<4;b++){const bx=T3(px+6+(nx-px-6)*b/4);s+=`<circle cx="${bx}" cy="${pr+12}" r="2.2" fill="${trim}"/>`}}});
 // the rail, left of the steps and right of them
 const st0=150,st1=200;
 [[0,st0],[st1,W+pd*.6]].forEach(([a,b])=>{s+=`<rect x="${a}" y="${pf-26}" width="${b-a}" height="4" fill="${trim}"/>`;for(let x=a+5;x<b-2;x+=8)s+=`<rect x="${x}" y="${pf-22}" width="2.4" height="22" fill="${trim}"/>`});
 s+=`</g>`;
 // front door with screen and transom (between the porch posts, at the wall)
 s+=door(158,-92,28,66,'#7a2a24',{planks:2,win:'#ffd98a'})+`<rect x="154" y="-104" width="36" height="10" fill="#ffd98a" stroke="${trim}" stroke-width="2"/>`;
 // steps down from the porch
 s+=[0,1,2].map(k=>`<rect x="${T3(150-pd*.6+k*-3)}" y="${T3(pd*.35+pf+10+k*6)}" width="${50+k*6}" height="6" fill="#8a7a60" stroke="#6a5a44" stroke-width=".6"/>`).join('');
 // rocking chairs on the porch (two out front, one round the side)
 s+=rocker(40,pd*.35+pf,1.1,'#6a3a1e')+rocker(100,pd*.35+pf,1.1,'#2f4a3a',true)+rocker(250,pd*.35+pf,1.05,'#7a5a2a');
 s+=`<g transform="matrix(1,${SK},0,1,${W},0)">${rocker(60,pf,1,'#6a3a1e',true)}</g>`;
 // a hanging plant and a porch swing hint
 s+=`<line x1="70" y1="${pr+pd*.35}" x2="70" y2="${pr+pd*.35+20}" stroke="#5a4a3a"/><circle cx="70" cy="${pr+pd*.35+26}" r="8" fill="#56a447"/>`;
 return s}
function storeFront(x,y,w,h,col,sign){ // a false-front store on the boardwalk; y = boardwalk
 const fh=h+26;return `<rect x="${x}" y="${y-h}" width="${w}" height="${h}" fill="${col}"/><path d="M${x},${y-h} V${y-fh} H${x+w*.2} Q${x+w/2},${y-fh-10} ${x+w*.8},${y-fh} H${x+w} V${y-h} Z" fill="${col}"/>`+
  `<rect x="${x+4}" y="${y-fh+6}" width="${w-8}" height="12" fill="#f2ead2"/><text x="${x+w/2}" y="${y-fh+15.5}" font-family="Georgia,serif" font-size="9" font-weight="700" text-anchor="middle" fill="#3a2414">${sign}</text>`+
  `<rect x="${x-2}" y="${y-h+10}" width="${w+4}" height="5" fill="#6a4a2a"/>`+[0,1].map(k=>`<line x1="${x+4+k*(w-8)}" y1="${y-h+15}" x2="${x+4+k*(w-8)}" y2="${y}" stroke="#6a4a2a" stroke-width="2"/>`).join('')+
  win(x+8,y-h+22,w*.28,h*.36,true)+door(x+w*.55,y-h*.62,w*.24,h*.62,'#5a3a22',{planks:2,nostep:true})}
function basketScene(){
 let s=`<defs><linearGradient id="b3sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9ac8e4"/><stop offset=".75" stop-color="#f4e8c8"/><stop offset="1" stop-color="#f2d8a0"/></linearGradient><linearGradient id="b3gr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c8b070"/><stop offset="1" stop-color="#a88a48"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#b3sky)"/><path d="M0,330 Q300,318 560,326 Q780,334 960,322 L960,600 L0,600 Z" fill="url(#b3gr)"/>`;
 s+=`<path d="M0,330 Q140,300 280,322 L280,330 Z M620,326 Q760,296 920,318 L960,324 L960,330 Z" fill="#9aa8b4" opacity=".5"/>`;// far buttes
 // the distant neighbour's farmhouse (far left, on the horizon) and its windmill
 s+=`<g transform="translate(872,334) scale(.13)">${porchHouse({wall:'#e0c8c0',roof:'#4a4a52',shutter:'#7a2a2a'})}</g>`;
 s+=`<g transform="translate(936,334)"><line x1="0" y1="0" x2="0" y2="-34" stroke="#6a6a6a" stroke-width="1.4"/>${[0,1,2,3,4,5].map(k=>`<line x1="0" y1="-34" x2="${T3(9*Math.cos(k*1.047))}" y2="${T3(-34+9*Math.sin(k*1.047))}" stroke="#7a7a7a"/>`).join('')}</g>`;
 // the store street in the middle distance: false fronts on a boardwalk, hitching rail, water tower
 s+=`<g transform="translate(530,350) scale(.54)">`;
 s+=`<rect x="-20" y="0" width="560" height="8" fill="#8a6a44"/>`+[['#a0703a','GENERAL STORE'],['#7a4a3a','SALOON'],['#c8a46a','FEED &amp; SEED'],['#6a7a8a','ASSAY'],['#9a5a3a','HOTEL']].map(([c,n],k)=>storeFront(k*104,0,96,70+(k%2)*22,c,n)).join('');
 s+=`<line x1="-10" y1="18" x2="520" y2="18" stroke="#6a4a2a" stroke-width="3"/>`+[0,80,160,240,320,400,480].map(x=>`<line x1="${x}" y1="8" x2="${x}" y2="28" stroke="#6a4a2a" stroke-width="3"/>`).join('');
 s+=`<g transform="translate(560,-10)"><rect x="-26" y="-130" width="52" height="56" rx="6" fill="#8a6a44"/><polygon points="-30,-130 0,-152 30,-130" fill="#5a4a3a"/>${[-20,20].map(x=>`<line x1="${x}" y1="-74" x2="${x*1.4}" y2="10" stroke="#5a3a22" stroke-width="4"/>`).join('')}<line x1="-24" y1="-40" x2="24" y2="-40" stroke="#5a3a22" stroke-width="2"/><line x1="-26" y1="-40" x2="26" y2="-4" stroke="#5a3a22" stroke-width="1.5"/></g>`;
 s+=`</g>`+lab(560,286,'the store street',{s:12})+lab(842,300,'the neighbours',{s:12});
 // a horse at the hitching rail (silhouette)
 s+=`<g transform="translate(640,364) scale(.55)" fill="#5a3a22"><ellipse cx="0" cy="-22" rx="22" ry="10"/><path d="M18,-28 L30,-48 L38,-46 L28,-24 Z"/>${[-14,-8,10,16].map(x=>`<rect x="${x}" y="-16" width="3.5" height="20"/>`).join('')}<path d="M-22,-24 q-10,4 -8,18" stroke="#5a3a22" stroke-width="3" fill="none"/></g>`;
 // the road between them: a long dusty track, a fence line marking distance
 s+=`<path d="M380,600 Q470,470 560,400 Q610,366 660,362" fill="none" stroke="#d8c08a" stroke-width="34" opacity=".8"/>`;
 for(let k=0;k<16;k++){const t=k/15,x=500+t*400,y=590-t*250;s+=`<line x1="${T3(x)}" y1="${T3(y)}" x2="${T3(x)}" y2="${T3(y-26+t*18)}" stroke="#6a4a2a" stroke-width="${T3(3.4-t*2.4)}"/>`}
 s+=`<path d="M500,570 L900,334" stroke="#6a4a2a" stroke-width="1.4"/><path d="M500,580 L900,338" stroke="#6a4a2a" stroke-width="1.2"/>`;
 // the hero farmhouse, front left
 s+=`<g transform="translate(40,560) scale(1.02)">${porchHouse({})}</g>`;
 // prairie: tall grass tufts, wildflowers, a windmill pump by the house
 for(let k=0;k<40;k++){const x=(k*97)%960,y=540+(k*37)%60;s+=`<path d="M${x},${y} l-4,-14 M${x},${y} l0,-18 M${x},${y} l5,-13" stroke="#8a7a3a" stroke-width="1.4"/>`+(k%3==0?`<circle cx="${x+4}" cy="${y-14}" r="2.4" fill="${['#e8c050','#a85ad0','#e8553e'][k%3===0?(k/3)%3:0]}"/>`:'')}
 s+=`<g transform="translate(470,540)"><line x1="-14" y1="0" x2="0" y2="-120" stroke="#6a6a6a" stroke-width="2.4"/><line x1="14" y1="0" x2="0" y2="-120" stroke="#6a6a6a" stroke-width="2.4"/><line x1="-10" y1="-40" x2="10" y2="-40" stroke="#6a6a6a"/>${Array.from({length:14},(_,k)=>`<path d="M0,-124 L${T3(30*Math.cos(k*.449))},${T3(-124+30*Math.sin(k*.449))}" stroke="#8a8a8a" stroke-width="3"/>`).join('')}<circle cx="0" cy="-124" r="5" fill="#5a5a5a"/><path d="M4,-124 L40,-118 L40,-130 Z" fill="#9a4a3a"/><rect x="-24" y="-6" width="20" height="10" fill="#6a7a8a"/></g>`;
 s+=lab(640,500,'to the next house: a long walk',{s:12})+lab(640,516,'down the fence line',{s:12});
 return s}

/* ================= Ruby: a town in a blown-out volcanic cone ================= */
function stalac(x,y,n,len,c='#4a3a3c',seed=0){let s='';for(let k=0;k<n;k++){const xx=x+k*9+Math.sin(k*2.3+seed)*3,l=len*(.4+.6*Math.abs(Math.sin(k*1.9+seed)));s+=`<path d="M${T3(xx-3.5)},${y} L${T3(xx)},${T3(y+l)} L${T3(xx+3.5)},${y} Z" fill="${c}"/>`}return s}
function stalag(x,y,n,len,c='#5a4446',seed=0){let s='';for(let k=0;k<n;k++){const xx=x+k*11+Math.sin(k*1.7+seed)*4,l=len*(.4+.6*Math.abs(Math.sin(k*2.1+seed)));s+=`<path d="M${T3(xx-5)},${y} L${T3(xx)},${T3(y-l)} L${T3(xx+5)},${y} Z" fill="${c}"/>`}return s}
function rubyHome(x,y,w,h,seed=0){ // a granite house set into the crater wall; y = ledge
 let s=`<path d="M${x-6},${y} V${y-h-6} Q${x+w/2},${y-h-26} ${x+w+6},${y-h-6} V${y} Z" fill="#2a2024"/>`;// carved recess
 s+=`<rect x="${x}" y="${y-h}" width="${w}" height="${h}" fill="#5a5054"/>`;for(let r=y-h+8;r<y;r+=8)for(let c=x+((r/8)%2)*8;c<x+w;c+=16)s+=`<rect x="${c}" y="${r-8}" width="15" height="7.5" fill="none" stroke="#3a3034" stroke-width=".7"/>`;
 s+=door(x+w*.18,y-28,16,28,'#6a2a22',{arch:true,planks:2,step:'#6a6064'})+`<circle cx="${x+w*.18+21}" cy="${y-30}" r="4" fill="#ff5a4a"/><circle cx="${x+w*.18+21}" cy="${y-30}" r="9" fill="#ff5a4a" opacity=".25"/>`;
 if(w>44)s+=win(x+w*.62,y-h+10,14,14,true,'#2a2024');
 s+=`<rect x="${x+w-12}" y="${y-h-16}" width="7" height="16" fill="#3a3034"/><path d="M${x+w-9},${y-h-18} q-6,-10 2,-18 q8,-8 0,-16" fill="none" stroke="#c8b8b0" stroke-width="2.5" opacity=".5"/>`;
 return s}
function tube(pts,id){ // a lava tube: a dark round channel with rib rings, opening at both ends
 const d='M'+pts.map(p=>p.join(',')).join(' L');
 let s=`<path d="${d}" fill="none" stroke="#1e1416" stroke-width="30" stroke-linejoin="round" stroke-linecap="round"/><path d="${d}" fill="none" stroke="#4a2a26" stroke-width="22" stroke-linejoin="round" stroke-linecap="round"/><path d="${d}" fill="none" stroke="#8a4a3a" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" opacity=".6" transform="translate(-4,-4)"/>`;
 for(let i=0;i<pts.length-1;i++){const[a,b]=pts[i],[c,d2]=pts[i+1],L=Math.hypot(c-a,d2-b),n=Math.floor(L/22);for(let k=1;k<n;k++){const t=k/n,x=a+(c-a)*t,y=b+(d2-b)*t,ang=Math.atan2(d2-b,c-a)*57.3;s+=`<ellipse cx="${T3(x)}" cy="${T3(y)}" rx="2.5" ry="13" transform="rotate(${T3(ang)} ${T3(x)} ${T3(y)})" fill="none" stroke="#1e1416" stroke-width="1.4" opacity=".7"/>`}}
 const[e0,e1]=[pts[0],pts[pts.length-1]];s+=`<ellipse cx="${e0[0]}" cy="${e0[1]}" rx="17" ry="15" fill="#0e0a0a" stroke="#6a4a40" stroke-width="2"/><ellipse cx="${e1[0]}" cy="${e1[1]}" rx="17" ry="15" fill="#0e0a0a" stroke="#6a4a40" stroke-width="2"/>`;
 return s}
function rubyScene(){
 let s=`<defs><linearGradient id="r3sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6a8ab0"/><stop offset="1" stop-color="#e8c8b0"/></linearGradient><radialGradient id="r3glow" cx=".5" cy=".75" r=".6"><stop offset="0" stop-color="#ff7a4a" stop-opacity=".35"/><stop offset="1" stop-color="#ff7a4a" stop-opacity="0"/></radialGradient><linearGradient id="r3wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7a6066"/><stop offset="1" stop-color="#3e3034"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#r3sky)"/><path d="M640,170 L700,110 L760,150 L830,90 L900,150 L960,120 L960,200 L640,200 Z" fill="#8a96b0" opacity=".7"/>`;// distant peaks through the blown-out side
 // the far inner wall of the cone (what the ledges are cut into)
 s+=`<path d="M0,70 L40,40 L80,60 L130,30 L170,56 L230,44 L300,70 L380,60 L460,84 L540,74 L600,110 L640,190 L700,230 L760,262 L960,300 L960,600 L0,600 Z" fill="url(#r3wall)"/>`;
 // the blown-out side: a broken gap in the rim on the right, with tumbled blocks
 s+=`<path d="M600,110 L640,190 L700,230 L760,262 L960,300 L960,330 L760,292 L690,262 L620,214 L580,130 Z" fill="#2e2428"/>`+[[700,250,18],[740,268,14],[820,286,20],[880,300,12]].map(([x,y,r])=>`<polygon points="${x-r},${y} ${x-r*.3},${y-r} ${x+r},${y-r*.4} ${x+r*.6},${y+r*.3}" fill="#4a3c40"/>`).join('');
 s+=`<rect width="960" height="600" fill="url(#r3glow)"/>`;
 // strata lines on the wall
 for(let k=0;k<8;k++)s+=`<path d="M0,${120+k*40} Q480,${100+k*44} 960,${330+k*20}" fill="none" stroke="#2a2024" stroke-width="1" opacity=".35"/>`;
 // ledges (levels): curved rings round the bowl, walkway tops and overhanging lips with stalactites below
 const L=[[50,590,150,26],[110,630,232,22],[170,670,314,18]]; // x0,x1,y at the ends,sag in the middle
 const yAt=(i,x)=>{const[a,b,y,g]=L[i],m=(a+b)/2,hw=(b-a)/2;return y+g*(1-((x-m)/hw)**2)};
 L.forEach(([a,b,y,g],i)=>{let top=[],lip=[];for(let x=a;x<=b;x+=10){top.push(`${x},${T3(yAt(i,x))}`);lip.push(`${x},${T3(yAt(i,x)+14)}`)}
  s+=`<polygon points="${top.join(' ')} ${b+12},${T3(yAt(i,b)+14)} ${lip.reverse().join(' ')} ${a-10},${T3(yAt(i,a)+14)}" fill="#5a4a4e"/><polyline points="${top.join(' ')}" fill="none" stroke="#9a8a86" stroke-width="5"/>`;
  for(let x=a+4;x<b;x+=9){if(i==2&&x>396&&x<526)continue;const l=(12+i*4)*(.4+.6*Math.abs(Math.sin(x*.7+i))),yy=yAt(i,x)+14;s+=`<path d="M${T3(x-3.5)},${T3(yy)} L${x},${T3(yy+l)} L${T3(x+3.5)},${T3(yy)} Z" fill="#3a2e32"/>`}});
 // switchback ramps at the ends (the walking way down)
 s+=`<path d="M50,150 L110,232 M110,232 L170,314 M170,314 L215,430 M590,150 L630,232 M630,232 L670,314 M670,314 L705,430" stroke="#9a8a86" stroke-width="6" stroke-linecap="round" fill="none"/>`;
 // homes on each level, sitting on the curve
 [[0,80,50,44],[0,180,64,52],[0,320,48,40],[0,420,60,50],[1,150,56,46],[1,290,50,42],[1,390,64,54],[1,510,46,40],[2,210,52,44],[2,320,48,40],[2,560,56,46]].forEach(([i,x,w,h],k)=>s+=rubyHome(x,T3(yAt(i,x+w/2)),w,h,k));
 // the bunkhouse (big, on the top level, right)
 const bh=T3(yAt(0,527));s+=`<rect x="500" y="${bh-52}" width="54" height="52" fill="#6a5054"/><polygon points="494,${bh-50} 527,${bh-74} 560,${bh-50}" fill="#3a2e32"/>`+door(518,bh-28,18,28,'#6a2a22',{planks:2})+`<circle cx="545" cy="${bh-36}" r="4" fill="#ff5a4a"/>`+lab(500,bh-80,'bunkhouse',{s:11});
 // lava tubes: optional slides from a higher level to a lower one
 s+=tube([[572,148],[620,190],[626,222],[596,244]])+tube([[130,232],[96,276],[132,314],[190,322]]);
 s+=`<g transform="translate(620,196) rotate(62)">${person(0,0,.7,'#e8b040',{wave:1})}</g>`;
 s+=lab(620,180,'lava tube: an optional slide',{s:12})+lab(620,195,'to a lower level',{s:12});
 // the crater floor: stalagmites, a steam vent, the mine mouth at the very bottom of the mountain
 s+=`<path d="M200,430 Q480,412 720,430 L720,450 L200,450 Z" fill="#4a3a3e"/><path d="M200,430 Q480,412 720,430" fill="none" stroke="#9a8a86" stroke-width="4"/>`;
 s+=stalag(220,432,6,30,'#5a4648',1)+stalag(640,432,5,26,'#5a4648',2);
 s+=`<path d="M300,426 q-10,-20 4,-38 q12,-16 -2,-36" fill="none" stroke="#e8d8d0" stroke-width="5" opacity=".35"/>`;
 // mine mouth: timber portal in the back wall at floor level, rails, a cart, a headframe above
 s+=`<path d="M420,428 V372 Q460,350 500,372 V428 Z" fill="#0e0a0a"/><path d="M414,428 V368 H506 V428" fill="none" stroke="#7a5030" stroke-width="9"/><rect x="408" y="360" width="104" height="10" fill="#8a6038"/>`+`<rect x="424" y="344" width="72" height="14" fill="#f2ead2"/><text x="460" y="355" font-family="Georgia,serif" font-size="10" font-weight="700" text-anchor="middle" fill="#6a1a1a">RUBY MINE</text>`;
 s+=`<path d="M440,428 L400,450 M480,428 L520,450" stroke="#8a8a8a" stroke-width="2.5"/>`+[0,1,2,3].map(k=>`<line x1="${436-k*12}" y1="${431+k*6}" x2="${484+k*12}" y2="${431+k*6}" stroke="#6a4a2a" stroke-width="3"/>`).join('');
 s+=`<path d="M502,412 L540,412 L534,432 L508,432 Z" fill="#6a6a70" stroke="#2a2a2e"/><circle cx="512" cy="434" r="4" fill="#2a2a2e"/><circle cx="530" cy="434" r="4" fill="#2a2a2e"/>`+[0,1,2].map(k=>`<polygon points="${510+k*9},412 ${514+k*9},402 ${518+k*9},412" fill="#e0304a"/>`).join('');
 [[408,380],[512,380]].forEach(([x,y])=>s+=`<circle cx="${x}" cy="${y}" r="5" fill="#ff5a4a"/><circle cx="${x}" cy="${y}" r="13" fill="#ff5a4a" opacity=".22"/>`);
 s+=lab(330,476,'the mine mouth: already at the foot of the mountain',{s:12,c:'#fff',h:'rgba(30,20,20,.8)'});
 // the near rim of the cone frames the view on both sides
 s+=`<path d="M0,0 L0,450 L60,450 Q40,380 20,300 Q8,200 30,110 Q24,60 0,0 Z" fill="#2a2024"/><path d="M960,330 L960,450 L760,450 Q840,420 880,380 Q920,350 960,330 Z" fill="#2a2024"/>`+stalac(14,300,3,20,'#2a2024',4);
 // cutaway below the floor: the mine goes down; a hidden tube found later reaches deeper still
 s+=`<rect y="450" width="960" height="150" fill="#2a2024"/><path d="M0,450 L960,450" stroke="#1a1416" stroke-width="3"/>`;
 s+=`<path d="M460,428 L460,470 L380,500 L300,500" fill="none" stroke="#5a4044" stroke-width="18" stroke-linejoin="round"/><path d="M460,470 L560,520" fill="none" stroke="#5a4044" stroke-width="16"/>`;
 s+=`<rect x="456" y="430" width="8" height="40" fill="#7a5030" opacity=".8"/>`+lab(250,530,'the mine (worked from day one)',{s:11,c:'#e8d8d0',h:'rgba(0,0,0,.6)'});
 // hidden tube: dashed, from rubble at the floor's right edge to a deep crystal cavern
 s+=`<path d="M690,436 Q720,480 690,520 Q660,560 760,582" fill="none" stroke="#e8b040" stroke-width="20" stroke-dasharray="10 8" opacity=".55" stroke-linecap="round"/>`+[[680,428,10],[698,424,8],[712,430,9]].map(([x,y,r])=>`<circle cx="${x}" cy="${y}" r="${r}" fill="#6a5a5c"/>`).join('');
 s+=`<ellipse cx="830" cy="570" rx="110" ry="34" fill="#3a1c24"/>`+[[770,580],[800,560],[830,586],[860,562],[890,578]].map(([x,y],i)=>`<polygon points="${x},${y} ${x+6},${y-22-i%2*10} ${x+12},${y}" fill="#e0304a" opacity=".9"/><polygon points="${x+6},${y-22-i%2*10} ${x+12},${y} ${x+8},${y}" fill="#ff8aa0" opacity=".8"/>`).join('')+`<ellipse cx="830" cy="570" rx="110" ry="34" fill="#ff3a5a" opacity=".12"/>`;
 s+=lab(600,548,'found later: a lava tube from',{s:11,c:'#ffe0a0',h:'rgba(0,0,0,.6)'})+lab(600,562,'the crater floor to the deep mines',{s:11,c:'#ffe0a0',h:'rgba(0,0,0,.6)'});
 return s}

/* ================= Coldspot: carved into the glacier ================= */
function iceRoom(x,y,w,h,o={}){ // a carved room seen in cutaway: warm interior inside blue ice
 let s=`<rect x="${x-4}" y="${y-4}" width="${w+8}" height="${h+8}" rx="18" fill="#8ab8d8"/><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="14" fill="${o.dark?'#3a4a5a':'#f4dca8'}"/>`;
 if(!o.dark){s+=`<rect x="${x}" y="${y+h-10}" width="${w}" height="10" rx="4" fill="#b88a5a"/>`;// floor rugs, a table, a lamp, a bed
  s+=`<rect x="${x+w*.15}" y="${y+h-26}" width="${w*.3}" height="4" fill="#7a5030"/><rect x="${x+w*.18}" y="${y+h-22}" width="3" height="12" fill="#7a5030"/><rect x="${x+w*.42}" y="${y+h-22}" width="3" height="12" fill="#7a5030"/>`;
  s+=`<rect x="${x+w*.6}" y="${y+h-24}" width="${w*.3}" height="14" rx="3" fill="#c8503a"/><rect x="${x+w*.6}" y="${y+h-28}" width="${w*.1}" height="6" rx="2" fill="#f2ead2"/>`;
  s+=`<circle cx="${x+w*.3}" cy="${y+h-32}" r="4" fill="#ffd98a"/><circle cx="${x+w*.3}" cy="${y+h-32}" r="14" fill="#ffd98a" opacity=".3"/>`}
 else s+=`<path d="M${x+10},${y+h-8} l${w*.3},-${h*.3} l${w*.2},${h*.2} l${w*.3},-${h*.25}" fill="none" stroke="#5a6a7a" stroke-width="3"/>`;
 return s}
function beam(pts,w=6){const d='M'+pts.map(p=>p.join(',')).join(' L');return `<path d="${d}" fill="none" stroke="#fff6c8" stroke-width="${w*3}" opacity=".18" stroke-linejoin="round"/><path d="${d}" fill="none" stroke="#fff6c8" stroke-width="${w}" opacity=".85" stroke-linejoin="round"/>`+pts.slice(1,-1).map(([x,y])=>`<rect x="${x-9}" y="${y-2}" width="18" height="4" fill="#e8f6ff" stroke="#9ac" transform="rotate(45 ${x} ${y})"/>`).join('')}
function coldspotScene(){
 let s=`<defs><linearGradient id="k3sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b8c8e8"/><stop offset="1" stop-color="#f0e4e0"/></linearGradient><linearGradient id="k3ice" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d8eef8"/><stop offset=".35" stop-color="#8ac4e0"/><stop offset="1" stop-color="#2a6a9a"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#k3sky)"/><circle cx="140" cy="70" r="26" fill="#fff4d8"/>`;
 // the glacier in section: surface on top, a terminus face on the right, snowfield below
 s+=`<path d="M0,130 Q300,110 560,140 Q720,150 820,170 L834,240 L816,330 L840,420 L822,520 L0,520 Z" fill="url(#k3ice)"/>`;
 s+=`<path d="M0,520 L822,520 Q880,512 960,516 L960,600 L0,600 Z" fill="#eef4f8"/><path d="M820,170 L834,240 L816,330 L840,420 L822,520" fill="none" stroke="#5a8ab0" stroke-width="3"/>`;
 s+=`<path d="M0,128 Q300,106 560,136 Q720,146 822,168 L822,176 Q720,156 560,146 Q300,118 0,140 Z" fill="#fff"/>`;// snow cap
 for(let k=1;k<9;k++)s+=`<path d="M0,${130+k*44} Q400,${116+k*46} 820,${170+k*40}" fill="none" stroke="#fff" stroke-width="1" opacity=".3"/>`;// annual layers
 // the blast zone (left): a crater bitten into the ice, shattered rooms, scorched grey-violet Grime
 s+=`<path d="M0,128 Q120,120 250,126 L240,210 Q180,300 90,290 Q30,282 0,300 Z" fill="#c8c0d0"/><path d="M20,140 Q120,150 220,140 L210,210 Q160,270 90,268 Q40,262 20,270 Z" fill="#6a6078" opacity=".85"/>`;
 s+=[[40,200,26],[90,240,20],[150,180,30],[190,240,18],[60,150,16],[120,270,14]].map(([x,y,r],i)=>`<polygon points="${x-r},${y} ${x-r*.2},${y-r} ${x+r},${y-r*.5} ${x+r*.7},${y+r*.4} ${x-r*.4},${y+r*.5}" fill="${i%2?'#b8d4e8':'#9ab8d0'}" stroke="#5a6a8a"/>`).join('');
 s+=iceRoom(40,320,110,70,{dark:true})+`<path d="M40,320 l30,22 l-14,30 l40,18" fill="none" stroke="#2a3a4a" stroke-width="2.4"/>`+iceRoom(160,380,90,60,{dark:true});
 s+=`<path d="M240,110 Q260,300 250,520" fill="none" stroke="#c03a3a" stroke-width="2.4" stroke-dasharray="9 6"/>`+lab(140,100,'blast radius',{s:13,c:'#8a1a1a'});
 s+=lab(16,470,'inside: collapsed, empty',{s:12,c:'#2a2a3a'})+lab(16,486,'(retaken in the climax)',{s:12,c:'#2a2a3a'});
 // intact homes outside the radius: rooms deep in the ice, dogleg entrance tunnels from the face, light shafts
 const rooms=[[340,230,130,70],[520,260,120,66],[330,380,140,74],[540,410,120,66]];
 // tunnels (draw first): door on the face -> in -> turn -> turn -> room
 const tun=(pts)=>{const d='M'+pts.map(p=>p.join(',')).join(' L');return `<path d="${d}" fill="none" stroke="#8ab8d8" stroke-width="26" stroke-linejoin="round"/><path d="${d}" fill="none" stroke="#e8d0a0" stroke-width="18" stroke-linejoin="round"/>`};
 s+=tun([[826,226],[760,226],[760,190],[690,190],[690,292],[640,292]])+tun([[826,300],[740,300],[740,340],[680,340],[680,290]]);
 s+=tun([[830,450],[760,450],[760,410],[700,410],[700,445],[660,445]])+tun([[660,445],[600,445]])+tun([[540,440],[470,440]])+tun([[470,300],[520,300]])+tun([[400,300],[400,380]]);
 rooms.forEach(([x,y,w,h])=>s+=iceRoom(x,y,w,h));
 // doors on the face, with carved steps and a landing
 [[826,226],[826,300],[830,450]].forEach(([x,y])=>{s+=`<rect x="${x-4}" y="${y-18}" width="12" height="30" rx="5" fill="#3f6a8a" stroke="#1a3a5a" stroke-width="1.5"/><circle cx="${x+5}" cy="${y-2}" r="1.6" fill="#e6b54a"/><rect x="${x-2}" y="${y+12}" width="40" height="5" fill="#d8eef8" stroke="#8ab"/><circle cx="${x+14}" cy="${y-22}" r="3.5" fill="#ffd98a"/>`});
 s+=`<path d="M866,243 L880,300 M866,317 L884,450" stroke="#d8eef8" stroke-width="6"/>`;// stair cut down the face
 s+=leader(890,190,762,206,'#1a3a5a')+lab(846,176,'dogleg entrance',{s:12,a:'middle'})+lab(846,160,'(the wind can\'t follow)',{s:11,a:'middle'});
 // light shafts from the surface, bounced off polished ice mirrors deep into the rooms
 s+=`<path d="M380,125 L380,232 M600,140 L600,186 L560,226 L580,262" fill="none" stroke="#c8e4f4" stroke-width="16" opacity=".7"/>`;
 s+=beam([[380,100],[380,232]],5)+beam([[600,110],[600,186],[560,226],[580,262]],5)+beam([[460,118],[460,330],[400,370],[400,382]],4);
 s+=`<path d="M460,128 L460,330 L400,370 L400,382" fill="none" stroke="#c8e4f4" stroke-width="14" opacity=".45"/>`;
 [[380,124],[600,140],[460,128]].forEach(([x,y])=>s+=`<ellipse cx="${x}" cy="${y}" rx="14" ry="4" fill="#fff" stroke="#9ac"/>`);
 s+=lab(620,104,'light shafts: daylight bounced off',{s:12})+lab(620,120,'polished ice, deep into the homes',{s:12});
 s+=person(380,300,.9,'#3f6a8a')+person(600,476,.9,'#c8503a');
 // snowfield: a sled, a lamp post, footprints to the doors
 s+=`<path d="M870,520 l40,0 q8,0 10,-8" fill="none" stroke="#7a5030" stroke-width="3"/><rect x="874" y="510" width="36" height="6" fill="#c8503a"/>`+Array.from({length:8},(_,k)=>`<ellipse cx="${940-k*14}" cy="${560-k*5}" rx="3" ry="1.6" fill="#b8c8d8"/>`).join('');
 return s}

/* cards in section 14 (third pass) use the same scenes, scaled down */
const T3S={tidal:tidalScene,cotyledon:cotyledonScene,basket:basketScene,ruby:rubyScene,coldspot:coldspotScene};
const TD3=Object.fromEntries(Object.entries(T3S).map(([k,f])=>[k,()=>`<svg x="0" y="0" width="240" height="150" viewBox="0 0 960 600">${f().replace(/<text[^>]*>[^<]*<\/text>/g,'').replace(/<line [^>]*opacity="\.7"\/><circle [^>]*r="2"[^>]*\/>/g,'')}</svg>`]));
// the town notes for the third pass (replace the proposals in TOWNS)
const TOWNS3={
 stilts:{style:'a real ocean-going ship (keel, rudder, planked hull, two masts, rigging), lived in and raised on braced stilts over the estuary; rope bridges and gangplanks between ships, a skiff at the foot of every ladder',mat:'tarred timber, copper bottom, rope',set:true},
 cotyledon:{style:'hanging gardens: terraced mud-brick houses whose roofs are gardens (beds, fruit trees, vine pergolas), window boxes at every window, vines spilling down every wall; a water wheel lifts canal water to roof cisterns',mat:'mud brick, planted roofs',set:true},
 basket:{style:'farmhouses far apart on the prairie: steep gables, gable windows and dormers, a wraparound porch with arches between the posts and rocking chairs; the store street has false fronts, a boardwalk, hitching rails and a water tower',mat:'clapboard, shingles, boardwalk planks',set:true},
 ruby:{style:'a town inside a blown-out volcanic cone: granite homes carved into ledges on the inner walls, lava tubes as optional slides between levels, stalactites under every lip, the mine mouth at the crater floor (a head start on every other mine)',mat:'basalt, granite, iron, red lamps',set:true},
 coldspot:{style:'carved into the glacier: inside the blast radius, shattered and empty; outside it, homes deep in the ice reached by dogleg entrances, lit by daylight bounced down polished light shafts',mat:'glacial ice, timber, polished ice mirrors',set:true}};
