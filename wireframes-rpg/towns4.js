/* RPG wireframes, section 17: owner's notes of 10 Dec 2026 (fourth pass).
   Capital = an old European city: concentric walls, a castle at the centre, tall buildings with elaborate facades
   (Prague, Budapest), squares everywhere with shops below and flats above (Salamanca), little parks and alleys,
   museum and university with a cathedral's grandeur but no cross plan and no religious iconography; dense,
   bustling, lots to see and do. Coldspot = facades carved shallowly into the ice like Al-Khazneh at Petra; entry:
   one step through the door, 5 steps right, 2 forward, 3 left, into the room. Good Road = an old fishing village,
   cheap, run-down, not built to code, heavily insulated. Crystal = A-frame houses. Acorn = root doors attached to
   the tree. Research Station = about ten domes, joined on the ground. Wagon = one step on the door, clear of the
   ground and the wheels; taller walls; a roof with depth. Bird = ladders to the cliff top, one ladder to the
   waterline, outside paths between neighbouring rooms, rooms joined inside, puffins, bonsai-shaped plants.
   Loaded after towns3.js and before the main script; uses its helpers (T3, lab, person, leafy) and the main
   script's door, win, f1 at call time. Every scene is 960 x 600. */

const R4=(a,b)=>{let x=Math.sin(a*12.9898+b*78.233)*43758.5453;return x-Math.floor(x)}; // seeded 0..1
const sortDraw=items=>items.sort((a,b)=>a.y-b.y).map(i=>i.s).join('');

/* ================= Capital ================= */
// a tall town house front: o.type 0 stepped gable, 1 baroque curved gable, 2 steep slate roof with a dormer
function cityHouse(x,y,w,h,o={}){
 const c=o.c||'#e8d8b8',side=w*.28,t=o.type??0,roof=o.roof||'#9a4a32',lit=o.lit??.6,sd=o.seed||0;
 let s=`<polygon points="${T3(x+w)},${T3(y)} ${T3(x+w+side)},${T3(y-side*.5)} ${T3(x+w+side)},${T3(y-h-side*.5)} ${T3(x+w)},${T3(y-h)}" fill="${c}"/><polygon points="${T3(x+w)},${T3(y)} ${T3(x+w+side)},${T3(y-side*.5)} ${T3(x+w+side)},${T3(y-h-side*.5)} ${T3(x+w)},${T3(y-h)}" fill="#000" opacity=".25"/>`;
 s+=`<rect x="${T3(x)}" y="${T3(y-h)}" width="${T3(w)}" height="${T3(h)}" fill="${c}"/>`;
 const top=y-h,gh=w*.75;
 if(t==0){let p=`${T3(x)},${T3(top)}`;const st=4;for(let k=0;k<st;k++){const a=x+w*k/(2*st),b=x+w-w*k/(2*st),yy=top-gh*k/st;p=`${T3(a)},${T3(yy)} `+p;}
  s+=`<path d="M${T3(x)},${T3(top)} ${Array.from({length:4},(_,k)=>`V${T3(top-gh*(k+1)/4)} H${T3(x+w*(k+1)/8)}`).join(' ')} H${T3(x+w-w*4/8)} ${Array.from({length:4},(_,k)=>`V${T3(top-gh*(4-k)/4)} H${T3(x+w-w*(3-k)/8)}`).join(' ')} V${T3(top)} Z" fill="${c}"/>`;
  s+=`<polygon points="${T3(x+w)},${T3(top)} ${T3(x+w+side)},${T3(top-side*.5)} ${T3(x+w*.5+side)},${T3(top-gh-side*.5)} ${T3(x+w*.5)},${T3(top-gh)}" fill="${roof}"/>`}
 else if(t==1){s+=`<path d="M${T3(x)},${T3(top)} Q${T3(x)},${T3(top-gh*.5)} ${T3(x+w*.25)},${T3(top-gh*.55)} Q${T3(x+w*.3)},${T3(top-gh)} ${T3(x+w*.5)},${T3(top-gh*1.05)} Q${T3(x+w*.7)},${T3(top-gh)} ${T3(x+w*.75)},${T3(top-gh*.55)} Q${T3(x+w)},${T3(top-gh*.5)} ${T3(x+w)},${T3(top)} Z" fill="${c}"/><circle cx="${T3(x+w*.5)}" cy="${T3(top-gh*.55)}" r="${T3(w*.09)}" fill="#ffd98a"/>`;
  s+=`<polygon points="${T3(x+w)},${T3(top)} ${T3(x+w+side)},${T3(top-side*.5)} ${T3(x+w*.5+side)},${T3(top-gh-side*.5)} ${T3(x+w*.5)},${T3(top-gh)}" fill="${roof}"/>`}
 else{s+=`<polygon points="${T3(x-w*.04)},${T3(top)} ${T3(x+w*1.04+side)},${T3(top-side*.5)} ${T3(x+w*.5+side)},${T3(top-gh*1.3-side*.5)} ${T3(x+w*.5)},${T3(top-gh*1.3)}" fill="${roof}"/><polygon points="${T3(x-w*.04)},${T3(top)} ${T3(x+w*1.04)},${T3(top)} ${T3(x+w*.5)},${T3(top-gh*1.3)}" fill="${roof}"/><polygon points="${T3(x-w*.04)},${T3(top)} ${T3(x+w*1.04)},${T3(top)} ${T3(x+w*.5)},${T3(top-gh*1.3)}" fill="#fff" opacity=".12"/>`;
  s+=`<rect x="${T3(x+w*.36)}" y="${T3(top-gh*.6)}" width="${T3(w*.28)}" height="${T3(gh*.36)}" fill="${c}"/><rect x="${T3(x+w*.42)}" y="${T3(top-gh*.52)}" width="${T3(w*.16)}" height="${T3(gh*.22)}" fill="${R4(sd,9)<lit?'#ffd98a':'#4a5a6a'}"/>`}
 // cornice bands and window rows with little pediments
 const fl=Math.max(2,Math.floor(h/(w*.62))),fh=h/fl;
 for(let f=1;f<fl;f++){s+=`<rect x="${T3(x-w*.03)}" y="${T3(y-f*fh-1)}" width="${T3(w*1.06)}" height="${T3(Math.max(1,w*.05))}" fill="#fff" opacity=".45"/>`;
  const nw=w>18?3:2;for(let k=0;k<nw;k++){const wx=x+w*(k+.5)/nw-w*.09,wy=y-(f+1)*fh+fh*.25;s+=`<rect x="${T3(wx)}" y="${T3(wy)}" width="${T3(w*.18)}" height="${T3(fh*.5)}" fill="${R4(sd+f,k)<lit?'#ffd98a':'#4a5a6a'}"/>`;if(w>14)s+=`<path d="M${T3(wx-w*.03)},${T3(wy-1)} L${T3(wx+w*.09)},${T3(wy-fh*.16)} L${T3(wx+w*.21)},${T3(wy-1)} Z" fill="#fff" opacity=".55"/>`}}
 // ground floor: a shop with an awning, or an arcade
 if(o.arcade)for(let k=0;k<3;k++){const ax=x+w*k/3+w*.03,aw=w/3-w*.06;s+=`<path d="M${T3(ax)},${T3(y)} V${T3(y-fh*.55)} A${T3(aw/2)},${T3(aw/2)} 0 0 1 ${T3(ax+aw)},${T3(y-fh*.55)} V${T3(y)} Z" fill="#3a2a1c"/><rect x="${T3(ax+aw*.15)}" y="${T3(y-fh*.45)}" width="${T3(aw*.7)}" height="${T3(fh*.3)}" fill="#ffc870" opacity=".8"/>`}
 else{s+=`<rect x="${T3(x+w*.1)}" y="${T3(y-fh*.7)}" width="${T3(w*.8)}" height="${T3(fh*.7)}" fill="#ffc870" opacity=".85"/><path d="M${T3(x+w*.05)},${T3(y-fh*.78)} h${T3(w*.9)} l${T3(w*.06)},${T3(fh*.2)} h${T3(-w*1.02)} Z" fill="${o.awn||'#c8503a'}"/>`}
 return s}
function cityWallSeg(cx,cy,rx,ry,a0,a1,h,col='#b8ac94'){ // one piece of a ring wall, between two angles
 const P=(a,dy=0)=>[cx+rx*Math.cos(a),cy+ry*Math.sin(a)+dy];
 const [x0,y0]=P(a0),[x1,y1]=P(a1);let s=`<polygon points="${T3(x0)},${T3(y0)} ${T3(x1)},${T3(y1)} ${T3(x1)},${T3(y1-h)} ${T3(x0)},${T3(y0-h)}" fill="${col}"/>`;
 const shade=.32*(1-Math.sin((a0+a1)/2))*.5+.05*Math.cos((a0+a1)/2);s+=`<polygon points="${T3(x0)},${T3(y0)} ${T3(x1)},${T3(y1)} ${T3(x1)},${T3(y1-h)} ${T3(x0)},${T3(y0-h)}" fill="#000" opacity="${T3(Math.max(0,shade),2)}"/>`;
 for(let k=0;k<3;k++){const t=(k+.25)/3,xx=x0+(x1-x0)*t,yy=y0+(y1-y0)*t;s+=`<rect x="${T3(xx-2)}" y="${T3(yy-h-5)}" width="${T3(Math.abs(x1-x0)/6+2)}" height="5" fill="${col}"/>`}
 s+=`<line x1="${T3(x0)}" y1="${T3(y0-h)}" x2="${T3(x1)}" y2="${T3(y1-h)}" stroke="#fff" stroke-opacity=".35"/>`;return s}
function cityTower(x,y,w,h,col='#b8ac94',roof='#5a4a5a'){return `<rect x="${T3(x-w/2)}" y="${T3(y-h)}" width="${T3(w)}" height="${T3(h)}" fill="${col}"/><rect x="${T3(x+w*.15)}" y="${T3(y-h)}" width="${T3(w*.35)}" height="${T3(h)}" fill="#000" opacity=".18"/><polygon points="${T3(x-w*.62)},${T3(y-h)} ${T3(x)},${T3(y-h-w*1.4)} ${T3(x+w*.62)},${T3(y-h)}" fill="${roof}"/><rect x="${T3(x-w*.12)}" y="${T3(y-h*.6)}" width="${T3(w*.24)}" height="${T3(h*.2)}" fill="#ffd98a"/>`}
function grandHall(x,y,w,h,o={}){ // museum / university: a cathedral's scale and lace, no cross plan, no religious signs
 const c=o.c||'#d8ccb0',sp=o.spire||'#5a7a8a';let s='';
 // long hall with buttresses and tall pointed windows
 s+=`<rect x="${x}" y="${y-h*.62}" width="${w}" height="${h*.62}" fill="${c}"/><polygon points="${x},${y-h*.62} ${x+w},${y-h*.62} ${x+w-w*.04},${y-h*.86} ${x+w*.04},${y-h*.86}" fill="${sp}"/>`;
 const nb=o.bays||7;for(let k=0;k<nb;k++){const bx=x+w*(k+.5)/nb,bw=w/nb;s+=`<path d="M${T3(bx-bw*.22)},${T3(y-h*.1)} V${T3(y-h*.44)} Q${T3(bx)},${T3(y-h*.6)} ${T3(bx+bw*.22)},${T3(y-h*.44)} V${T3(y-h*.1)} Z" fill="#ffd98a"/><line x1="${T3(bx)}" y1="${T3(y-h*.1)}" x2="${T3(bx)}" y2="${T3(y-h*.5)}" stroke="${c}" stroke-width="${T3(bw*.04)}"/>`;
  if(k)s+=`<rect x="${T3(x+w*k/nb-bw*.06)}" y="${T3(y-h*.7)}" width="${T3(bw*.12)}" height="${T3(h*.7)}" fill="${c}"/><polygon points="${T3(x+w*k/nb-bw*.06)},${T3(y-h*.7)} ${T3(x+w*k/nb)},${T3(y-h*.8)} ${T3(x+w*k/nb+bw*.06)},${T3(y-h*.7)}" fill="${c}"/>`}
 // the front: twin towers with open lace spires and a great round window (a clock face, not a rose)
 const tw=w*.14;[x-tw*.3,x+w*.22].forEach((tx,i)=>{s+=`<rect x="${T3(tx)}" y="${T3(y-h*.95)}" width="${T3(tw)}" height="${T3(h*.95)}" fill="${c}"/><rect x="${T3(tx+tw*.62)}" y="${T3(y-h*.95)}" width="${T3(tw*.38)}" height="${T3(h*.95)}" fill="#000" opacity=".12"/>`;
  for(let f=0;f<4;f++)s+=`<path d="M${T3(tx+tw*.3)},${T3(y-h*(.2+f*.2))} v${T3(-h*.1)} q${T3(tw*.2)},${T3(-h*.05)} ${T3(tw*.4)},0 v${T3(h*.1)} Z" fill="#ffd98a"/>`;
  s+=`<polygon points="${T3(tx-tw*.05)},${T3(y-h*.95)} ${T3(tx+tw*.5)},${T3(y-h*1.5)} ${T3(tx+tw*1.05)},${T3(y-h*.95)}" fill="${sp}"/>`;
  for(let f=1;f<5;f++)s+=`<line x1="${T3(tx+tw*.5-tw*.55*(1-f/5))}" y1="${T3(y-h*(.95+.11*f))}" x2="${T3(tx+tw*.5+tw*.55*(1-f/5))}" y2="${T3(y-h*(.95+.11*f))}" stroke="#ffd98a" stroke-width="${T3(Math.max(.6,tw*.05))}" opacity=".7"/>`;
  s+=`<circle cx="${T3(tx+tw*.5)}" cy="${T3(y-h*1.52)}" r="${T3(tw*.1)}" fill="#e6b54a"/>`});
 const gx=x+w*.12+tw*.25;s+=`<rect x="${T3(x+tw*.6)}" y="${T3(y-h*.75)}" width="${T3(w*.22-tw*.6)}" height="${T3(h*.75)}" fill="${c}"/><circle cx="${T3(gx)}" cy="${T3(y-h*.5)}" r="${T3(w*.04)}" fill="#fff6d8" stroke="${sp}" stroke-width="${T3(w*.008)}"/><line x1="${T3(gx)}" y1="${T3(y-h*.5)}" x2="${T3(gx)}" y2="${T3(y-h*.5-w*.03)}" stroke="#333" stroke-width="${T3(w*.005)}"/><path d="M${T3(gx-w*.03)},${T3(y)} V${T3(y-h*.22)} Q${T3(gx)},${T3(y-h*.34)} ${T3(gx+w*.03)},${T3(y-h*.22)} V${T3(y)} Z" fill="#3a2a1c"/>`;
 if(o.dome)s+=`<path d="M${T3(x+w*.62)},${T3(y-h*.86)} A${T3(w*.14)},${T3(w*.14)} 0 0 1 ${T3(x+w*.9)},${T3(y-h*.86)} Z" fill="#5a9a8a"/><rect x="${T3(x+w*.755)}" y="${T3(y-h*.86-w*.2)}" width="${T3(w*.01)}" height="${T3(w*.07)}" fill="#5a9a8a"/>`;
 return s}
function stall(x,y,w,c,seed=0){return `<rect x="${T3(x)}" y="${T3(y-w*.5)}" width="${T3(w)}" height="${T3(w*.5)}" fill="#8a6a44"/><path d="M${T3(x-w*.1)},${T3(y-w*.5)} L${T3(x+w*.1)},${T3(y-w*.85)} H${T3(x+w*.9)} L${T3(x+w*1.1)},${T3(y-w*.5)} Z" fill="${c}"/>`+[0,1,2].map(k=>`<path d="M${T3(x-w*.1+k*w*.4)},${T3(y-w*.5)} l${T3(w*.07)},${T3(-w*.35)} h${T3(w*.13)} l${T3(w*.07)},${T3(w*.35)} Z" fill="#f2ead2"/>`).join('')+[0,1,2,3].map(k=>`<circle cx="${T3(x+w*(.15+k*.22))}" cy="${T3(y-w*.53)}" r="${T3(w*.08)}" fill="${['#e8553e','#f2c81e','#56a447','#e87a2a','#a85ad0'][(k+seed)%5]}"/>`).join('')}
function capitalCity(){
 let s=`<defs><linearGradient id="q4sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3a6a"/><stop offset=".5" stop-color="#c87a6a"/><stop offset="1" stop-color="#f2c89a"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#q4sky)"/><path d="M0,250 Q200,200 420,236 Q640,196 960,240 L960,600 L0,600 Z" fill="#6a7a6a"/>`;
 const cx=480,rings=[[440,150,430,34],[292,100,372,40],[150,52,318,46]]; // rx, ry, cy, wall height
 // terraces: outer field, then each raised ring floor
 s+=`<ellipse cx="${cx}" cy="${rings[0][2]}" rx="${rings[0][0]+10}" ry="${rings[0][1]+8}" fill="#8a7e66"/>`;rings.forEach(([rx,ry,cy],i)=>s+=`<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="${['#a89a7e','#b4a688','#c0b294'][i]}"/>`);
 const items=[];
 // ring walls with towers and a gate at the front of each
 rings.forEach(([rx,ry,cy,h],i)=>{const n=40-i*10;for(let k=0;k<n;k++){const a0=k/n*6.283,a1=(k+1)/n*6.283,am=(a0+a1)/2;if(Math.abs(am-1.5708)<.09)continue;
   items.push({y:cy+ry*Math.sin(am)-(Math.sin(am)<0?0:0),s:cityWallSeg(cx,cy,rx,ry,a0,a1,h)});
   if(k%(5-i)==0){const tx=cx+rx*Math.cos(a0),ty=cy+ry*Math.sin(a0);items.push({y:ty+.5,s:cityTower(tx,ty,14-i*1,h+22,'#c0b49c',['#5a4a5a','#4a6a7a','#7a3a3a'][i])})}}
  const gy=cy+ry;items.push({y:gy+.6,s:`<rect x="${cx-18}" y="${gy-h-18}" width="36" height="${h+18}" fill="#c8bca4"/><path d="M${cx-9},${gy} V${gy-h*.5} A9,9 0 0 1 ${cx+9},${gy-h*.5} V${gy} Z" fill="#2a1c12"/><polygon points="${cx-22},${gy-h-18} ${cx},${gy-h-40} ${cx+22},${gy-h-18}" fill="#7a3a3a"/>`})});
 // the castle at the centre
 const kx=cx,ky=300;items.push({y:ky,s:(()=>{let c='';
  c+=`<rect x="${kx-70}" y="${ky-70}" width="140" height="70" fill="#d0c4aa"/><rect x="${kx+20}" y="${ky-70}" width="50" height="70" fill="#000" opacity=".12"/>`+Array.from({length:10},(_,k)=>`<rect x="${kx-70+k*14}" y="${ky-78}" width="8" height="8" fill="#d0c4aa"/>`).join('');
  c+=`<rect x="${kx-26}" y="${ky-170}" width="52" height="170" fill="#ddd2b8"/><rect x="${kx+6}" y="${ky-170}" width="20" height="170" fill="#000" opacity=".12"/><polygon points="${kx-32},${ky-170} ${kx},${ky-236} ${kx+32},${ky-170}" fill="#3a5a7a"/><line x1="${kx}" y1="${ky-236}" x2="${kx}" y2="${ky-262}" stroke="#333" stroke-width="2"/><path d="M${kx},${ky-262} l22,6 l-22,6 Z" fill="#c83a3a"/>`;
  [[-70,110],[70,110],[-40,140],[40,140]].forEach(([dx,h])=>c+=cityTower(kx+dx,ky,22,h,'#d6caae','#3a5a7a'));
  for(let f=0;f<5;f++)c+=`<rect x="${kx-8}" y="${ky-150+f*26}" width="7" height="12" fill="#ffd98a"/><rect x="${kx+4}" y="${ky-150+f*26}" width="7" height="12" fill="${f%2?'#ffd98a':'#4a5a6a'}"/>`;
  c+=`<path d="M${kx-14},${ky} V${ky-30} A14,14 0 0 1 ${kx+14},${ky-30} V${ky} Z" fill="#2a1c12"/>`;return c})()});
 // houses packed between the walls; the square, museum, university and parks are kept clear
 const zones=[[0,1],[1,2],[2,null]];
 zones.forEach(([o,iN],zi)=>{const [rxo,ryo,cyo]=rings[o],[rxi,ryi,cyi]=iN==null?[70,26,ky-4]:rings[iN];
  const n=[130,80,40][zi];for(let k=0;k<n;k++){const a=R4(k,zi)*6.283,t=.12+R4(k+.5,zi+3)*.72;
   if(zi==1&&Math.abs(a-1.5708)<.42)continue; // market square, middle ring front
   if(zi==0&&Math.abs(a-2.55)<.2)continue; // museum
   if(zi==0&&Math.abs(a-.62)<.2)continue; // university
   if(zi==0&&(Math.abs(a-1.5708)<.07||Math.abs(a-1.98)<.16))continue; // the high street and a park
   if(zi==1&&Math.abs(a-.3)<.12)continue; // a park
   const rx=rxo*(1-t)+rxi*t,ry=ryo*(1-t)+ryi*t,cy=cyo*(1-t)+cyi*t,x=cx+rx*Math.cos(a),y=cy+ry*Math.sin(a);
   const sc=.55+(y-260)/330,w=(12+R4(k,7)*8)*sc,h=(38+R4(k,8)*40)*sc*(1+zi*.12);
   items.push({y,s:cityHouse(x-w/2,y,w,h,{type:Math.floor(R4(k,9)*3),c:['#e8d8b8','#d8b89a','#c8d4c0','#e8c8a8','#d0c0d8','#f0e0c0'][Math.floor(R4(k,10)*6)],roof:['#9a4a32','#5a5a6a','#5a8a7a','#8a3a2a'][Math.floor(R4(k,11)*4)],seed:k+zi*200,lit:.55,awn:['#c8503a','#3f6a8a','#4a8a4a','#c89a2a'][k%4]})})}});
 // landmarks
 const P=(ri,a,t)=>{const [rxo,ryo,cyo]=rings[ri],[rxi,ryi,cyi]=rings[ri+1],rx=rxo*(1-t)+rxi*t,ry=ryo*(1-t)+ryi*t,cy=cyo*(1-t)+cyi*t;return [cx+rx*Math.cos(a),cy+ry*Math.sin(a)]};
 let [mx,my]=P(0,2.55,.45);items.push({y:my,s:grandHall(mx-70,my,140,120,{c:'#ddd0b4',spire:'#4a6a7a',bays:6})});
 [mx,my]=P(0,.62,.45);items.push({y:my,s:grandHall(mx-64,my,128,104,{c:'#e0c8a8',spire:'#7a3a3a',bays:5,dome:true})});
 // the market square: paving, stalls, a fountain, people
 const [sqx,sqy]=P(1,1.5708,.5);items.push({y:sqy-20,s:`<ellipse cx="${sqx}" cy="${sqy-8}" rx="96" ry="26" fill="#d8ccb0"/>`+[[-92,-4,'#c8503a'],[-80,-20,'#3f6a8a'],[70,-22,'#e8b040'],[80,-6,'#4a8a4a']].map(([dx,dy,c],k)=>stall(sqx+dx,sqy+dy,16,c,k)).join('')+`<circle cx="${sqx+6}" cy="${sqy-14}" r="7" fill="#9ac0d0" stroke="#a89878"/>`+Array.from({length:14},(_,k)=>`<circle cx="${T3(sqx-80+R4(k,30)*160)}" cy="${T3(sqy-22+R4(k,31)*30)}" r="2.2" fill="${['#c8503a','#3f6a8a','#f2c81e','#3a3a3a'][k%4]}"/>`).join('')});
 // parks: a few trees on a lawn
 [[0,1.98,.5],[1,.3,.5]].forEach(([ri,a,t],k)=>{const [px,py]=P(ri,a,t);items.push({y:py,s:`<ellipse cx="${T3(px)}" cy="${T3(py)}" rx="44" ry="15" fill="#6a9a4a"/>`+[-22,-6,10,24].map((dx,j)=>leafy(px+dx,py-14-j%2*4,10,k*3+j)+`<rect x="${T3(px+dx-1.5)}" y="${T3(py-8)}" width="3" height="8" fill="#5a3a20"/>`).join('')})});
 s+=sortDraw(items);
 // the high street from the outer gate to the castle
 s+=lab(380,40,'concentric walls, castle at the centre',{s:14})+lab(mxLab(P(0,2.55,.45)),P(0,2.55,.45)[1]-150,'museum',{s:12,a:'middle'})+lab(P(0,.62,.45)[0],P(0,.62,.45)[1]-145,'university',{s:12,a:'middle'})+lab(sqx,sqy+28,'market square',{s:12,a:'middle'})+lab(P(0,1.98,.5)[0],P(0,1.98,.5)[1]+26,'park',{s:11,a:'middle'});
 return s}
const mxLab=p=>p[0];
function capitalSquare(){ // street level: an arcaded square, tall ornate fronts, the museum, markets, an alley, a little park
 let s=`<defs><linearGradient id="q5sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a4a7a"/><stop offset="1" stop-color="#e8a88a"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#q5sky)"/>`;
 // the museum rises behind the far side of the square
 s+=grandHall(330,300,300,250,{c:'#e4d8bc',spire:'#4a6a7a',bays:7});
 // the far side: a continuous arcaded front (shops below, flats above), four storeys, iron balconies
 const far=(x0,x1,y,h,cols)=>{let r='';const n=Math.round((x1-x0)/56);for(let k=0;k<n;k++){const x=x0+k*(x1-x0)/n,w=(x1-x0)/n,c=cols[k%cols.length];
  r+=`<rect x="${T3(x)}" y="${y-h}" width="${T3(w)}" height="${h}" fill="${c}"/>`;
  r+=`<path d="M${T3(x+4)},${y} V${y-34} A${T3(w/2-4)},${T3(w/2-4)} 0 0 1 ${T3(x+w-4)},${y-34} V${y} Z" fill="#3a2a1c"/><rect x="${T3(x+10)}" y="${y-30}" width="${T3(w-20)}" height="22" fill="#ffc870"/><path d="M${T3(x+6)},${y-40} h${T3(w-12)} l-3,8 h${T3(-(w-18))} Z" fill="${['#c8503a','#3f6a8a','#e8b040','#4a8a4a','#a85ad0','#e87a2a'][k%6]}"/><rect x="${T3(x+7)}" y="${y-12}" width="${T3(w-14)}" height="12" fill="#8a6a44"/>`+[0,1,2,3].map(g=>`<circle cx="${T3(x+12+g*(w-24)/3)}" cy="${y-14}" r="4" fill="${['#e8553e','#f2c81e','#56a447','#e87a2a','#a85ad0'][(g+k)%5]}"/>`).join('')+`<rect x="${T3(x+8)}" y="${y-48}" width="${T3(w-16)}" height="8" fill="#f2ead2"/>`;
  for(let f=1;f<4;f++){const wy=y-58-f*36+12;r+=`<rect x="${T3(x+w*.3)}" y="${wy}" width="${T3(w*.4)}" height="24" fill="${R4(k,f)<.6?'#ffd98a':'#4a5a6a'}"/><path d="M${T3(x+w*.24)},${wy-2} L${T3(x+w*.5)},${wy-12} L${T3(x+w*.76)},${wy-2} Z" fill="#fff" opacity=".6"/>`;
   if(f<3)r+=`<rect x="${T3(x+w*.2)}" y="${wy+24}" width="${T3(w*.6)}" height="3" fill="#2a2a2a"/>`+[0,1,2,3,4,5].map(b=>`<line x1="${T3(x+w*.2+b*w*.12)}" y1="${wy+16}" x2="${T3(x+w*.2+b*w*.12)}" y2="${wy+26}" stroke="#2a2a2a"/>`).join('')+`<line x1="${T3(x+w*.2)}" y1="${wy+16}" x2="${T3(x+w*.8)}" y2="${wy+16}" stroke="#2a2a2a"/>`}
  r+=`<rect x="${T3(x)}" y="${y-h-6}" width="${T3(w)}" height="6" fill="#fff" opacity=".5"/>`+Array.from({length:4},(_,b)=>`<rect x="${T3(x+4+b*w/4)}" y="${y-h-16}" width="4" height="10" fill="${c}"/>`).join('')+`<rect x="${T3(x)}" y="${y-h-18}" width="${T3(w)}" height="3" fill="${c}"/>`}
  return r};
 s+=far(140,820,400,180,['#e8c89a','#d8b090','#e4d0a8']);
 // the side fronts recede (skewed), taller and more elaborate (Prague and Budapest)
 // the side fronts recede (skewed), taller and more elaborate (Prague and Budapest)
 s+=`<g transform="matrix(1,-1.4286,0,1,0,0)">`+cityHouse(0,600,70,360,{type:1,c:'#f0d8b8',roof:'#9a4a32',seed:3,lit:.7,arcade:true})+cityHouse(70,600,70,330,{type:0,c:'#c8d4c0',roof:'#5a5a6a',seed:9,lit:.7,arcade:true})+`</g>`;
 s+=`<g transform="matrix(1,1.4286,0,1,0,-1171.4)">`+cityHouse(820,400,70,330,{type:2,c:'#d0c0d8',roof:'#5a8a7a',seed:5,lit:.7,arcade:true})+cityHouse(890,400,70,360,{type:1,c:'#e8c8a8',roof:'#9a4a32',seed:11,lit:.7,arcade:true})+`</g>`;
 // the alley between the left fronts and the far side
 s+=`<path d="M128,400 L140,400 L140,250 L128,262 Z" fill="#2a2030"/><path d="M128,400 L140,400 L136,410 L124,410 Z" fill="#6a5a50"/><circle cx="134" cy="300" r="3" fill="#ffd98a"/>`;
 // the square: paving, market stalls, a fountain, lamps, people
 s+=`<path d="M0,600 L140,400 L820,400 L960,600 Z" fill="#cfc0a0"/>`+Array.from({length:9},(_,k)=>`<line x1="${140+k*85}" y1="400" x2="${T3(k*120)}" y2="600" stroke="#b8a888"/>`).join('')+Array.from({length:6},(_,k)=>{const y=400+(k+1)*(k+1)*6;return `<line x1="${T3(140-(y-400)*.7)}" y1="${y}" x2="${T3(820+(y-400)*.7)}" y2="${y}" stroke="#b8a888"/>`}).join('');
 s+=`<ellipse cx="480" cy="470" rx="70" ry="18" fill="#a8b8c0" stroke="#9a8a6a" stroke-width="4"/><rect x="472" y="420" width="16" height="48" fill="#c8bca4"/><ellipse cx="480" cy="420" rx="26" ry="7" fill="#c8bca4"/><path d="M480,418 q-14,-24 -26,-4 M480,418 q14,-24 26,-4" fill="none" stroke="#bfe8f0" stroke-width="3"/>`;
 [[230,560],[730,560],[150,470],[810,470]].forEach(([x,y])=>s+=`<rect x="${x-2}" y="${y-70}" width="4" height="70" fill="#2a2a2a"/><rect x="${x-7}" y="${y-84}" width="14" height="14" fill="#ffd98a" stroke="#2a2a2a" stroke-width="2"/><circle cx="${x}" cy="${y-77}" r="20" fill="#ffd98a" opacity=".2"/>`);
 for(let k=0;k<34;k++){const x=60+R4(k,40)*840,y=420+R4(k,41)*170;s+=person(T3(x),T3(y),.6+(y-400)*.0045,['#c8503a','#3f6a8a','#7a3a8a','#4a8a4a','#3a3a3a','#e8b040'][k%6])}
 // a little park in the near corner
 s+=`<path d="M820,600 L870,520 L960,520 L960,600 Z" fill="#6a9a4a"/>`+leafy(900,470,40,3)+`<rect x="896" y="500" width="8" height="40" fill="#5a3a20"/><rect x="850" y="560" width="50" height="6" fill="#7a5030"/>`;
 // the always-open board: every kind of shop is open at any hour, though no single shop is
 s+=`<g transform="translate(40,470)"><rect x="0" y="0" width="150" height="96" rx="4" fill="#2a3a3a" stroke="#7a5030" stroke-width="4"/><text x="75" y="18" font-family="Georgia,serif" font-size="12" font-weight="700" text-anchor="middle" fill="#ffd98a">OPEN NOW</text>`+['grocer: Pell &amp; Sons','baker: Night Oven','smith: Ironside','apothecary: Green Jar','tailor: Fine Thread'].map((t,k)=>`<text x="10" y="${36+k*13}" font-family="system-ui,sans-serif" font-size="10" fill="#e8f0e0">${t}</text>`).join('')+`<rect x="70" y="96" width="10" height="34" fill="#5a3a20"/></g>`;
 s+=lab(480,30,'a square: market stalls under the arcades, flats above, the museum beyond',{s:14,a:'middle'});
 return s}

/* ================= Coldspot: the great front, carved over generations ================= */
// palette: light from the upper left; the deeper the cut, the darker the ice
const ICE={lit:'#f2fafe',hi:'#e2f1fa',mid:'#c6e0f0',sh:'#98c0dc',deep:'#5f8cb6',abyss:'#2c5482'};
function iceLeaf(x,y,l,a,c=ICE.hi){return `<g transform="rotate(${T3(a)} ${T3(x)} ${T3(y)})"><path d="M${T3(x)},${T3(y)} Q${T3(x+l*.45)},${T3(y-l*.35)} ${T3(x+l)},${T3(y)} Q${T3(x+l*.45)},${T3(y+l*.35)} ${T3(x)},${T3(y)} Z" fill="${c}" stroke="${ICE.sh}" stroke-width=".7"/><line x1="${T3(x)}" y1="${T3(y)}" x2="${T3(x+l*.9)}" y2="${T3(y)}" stroke="${ICE.sh}" stroke-width=".6"/></g>`}
function leafSpray(x,y,n,l,a0,spread,seed=0){let s='';for(let k=0;k<n;k++){const a=a0-spread/2+spread*k/Math.max(1,n-1)+(R4(k,seed)-.5)*14;s+=iceLeaf(x,y,l*(.75+R4(k,seed+1)*.4),a,R4(k,seed+2)<.5?ICE.hi:ICE.lit)}return s}
function barkColumn(x,yb,yt,w,seed=0){ // a fluted shaft wound with twining bark, with a base and a capital of leaves
 let s=`<rect x="${x-w/2-6}" y="${yb-14}" width="${w+12}" height="14" fill="${ICE.mid}"/><rect x="${x-w/2-6}" y="${yb-14}" width="${(w+12)*.45}" height="14" fill="${ICE.hi}"/><path d="M${x-w/2-3},${yb-14} q${w/2+3},-10 ${w+6},0" fill="${ICE.hi}" stroke="${ICE.sh}" stroke-width=".8"/>`;
 s+=`<rect x="${x-w/2}" y="${yt}" width="${w}" height="${yb-yt-18}" fill="${ICE.mid}"/><rect x="${x-w/2}" y="${yt}" width="${w*.38}" height="${yb-yt-18}" fill="${ICE.lit}"/><rect x="${x+w*.18}" y="${yt}" width="${w*.32}" height="${yb-yt-18}" fill="${ICE.sh}"/>`;
 for(let k=1;k<6;k++)s+=`<line x1="${T3(x-w/2+w*k/6)}" y1="${yt}" x2="${T3(x-w/2+w*k/6)}" y2="${yb-18}" stroke="${ICE.sh}" stroke-width=".7" opacity=".7"/>`;
 // two bark strands spiral round the shaft, crossing; leaves bud where they cross
 const H=yb-18-yt,turns=Math.max(2,Math.round(H/70));[0,Math.PI,Math.PI*.5].forEach((ph,j)=>{const bw=[6,4.5,2.4][j];let front='',back='';for(let t=0;t<=1.0001;t+=1/80){const a=t*turns*6.283+ph+seed,xx=x+Math.sin(a)*w*.5,yy=yb-18-t*H;const seg=`${T3(xx)},${T3(yy)}`;if(Math.cos(a)>0)front+=(front?' L':'M')+seg;else{if(front){s+=`<path d="${front}" fill="none" stroke="${ICE.deep}" stroke-width="${bw+2.5}" stroke-linecap="round"/><path d="${front}" fill="none" stroke="${j==1?ICE.hi:ICE.lit}" stroke-width="${bw}" stroke-linecap="round"/>`;front=''}}}
  if(front)s+=`<path d="${front}" fill="none" stroke="${ICE.deep}" stroke-width="${bw+2.5}" stroke-linecap="round"/><path d="${front}" fill="none" stroke="${j==1?ICE.hi:ICE.lit}" stroke-width="${bw}" stroke-linecap="round"/>`});
 for(let k=1;k<turns*2;k++){const yy=yb-18-H*k/(turns*2);s+=leafSpray(x+(k%2?w*.5:-w*.5),yy,3,w*.42,k%2?-25:205,70,seed+k)+`<ellipse cx="${T3(x+(k%2?-1:1)*w*.12)}" cy="${T3(yy+8)}" rx="3" ry="2.2" fill="${ICE.deep}" opacity=".6"/>`}
 // capital: rings of leaves curling outward (an ice acanthus)
 s+=`<path d="M${x-w/2},${yt} L${x-w/2-12},${yt-30} L${x+w/2+12},${yt-30} L${x+w/2},${yt} Z" fill="${ICE.mid}"/>`+leafSpray(x-w*.2,yt-4,4,w*.55,-130,70,seed+20)+leafSpray(x+w*.2,yt-4,4,w*.55,-50,70,seed+30)+leafSpray(x,yt-14,5,w*.45,-90,140,seed+40);
 s+=`<rect x="${x-w/2-14}" y="${yt-36}" width="${w+28}" height="7" fill="${ICE.hi}" stroke="${ICE.sh}" stroke-width=".8"/>`;
 return s}
function iceCanopy(x,y,rx,ry,seed=0){ // (option, off: the owner preferred the front without canopies, 10 Dec 2026) a column's crown of ice leaves: a domed mass whose ends droop over the neighbouring arches
 let s='';const P=(u,v)=>[x+u*rx,y-v*ry*(1-u*u*.45)+u*u*ry*.75];
 // the mass behind the leaves, darker where it turns away from the light
 let top=[],bot=[];for(let k=0;k<=20;k++){const u=-1+k/10;const[a,b]=P(u,1),[c,d]=P(u,-.25);top.push(`${T3(a)},${T3(b)}`);bot.push(`${T3(c)},${T3(d)}`)}
 s+=`<polygon points="${top.join(' ')} ${bot.reverse().join(' ')}" fill="${ICE.sh}"/>`;
 const n=Math.round(rx*ry/26);for(let k=0;k<n;k++){const u=(R4(k,seed)-.5)*2,v=R4(k,seed+1)*1.15-.2,[px,py]=P(u,v),a=Math.atan2(py-(y+ry*.2),px-x)*57.3+(R4(k,seed+2)-.5)*40;
  s+=iceLeaf(px,py,8+R4(k,seed+3)*7,a,u>.35?ICE.mid:v>.6&&u<0?ICE.lit:ICE.hi)}
 return s}
function cornice(x0,x1,y,h,o={}){ // architrave, frieze with a running vine, cornice with dentils and an overhang shadow
 let s=`<rect x="${x0}" y="${y}" width="${x1-x0}" height="${h}" fill="${ICE.mid}"/><rect x="${x0}" y="${y+h*.62}" width="${x1-x0}" height="${h*.38}" fill="${ICE.hi}"/><line x1="${x0}" y1="${y+h*.62}" x2="${x1}" y2="${y+h*.62}" stroke="${ICE.sh}"/><line x1="${x0}" y1="${y+h*.8}" x2="${x1}" y2="${y+h*.8}" stroke="${ICE.sh}" stroke-width=".7"/>`;
 // the frieze: a vine scroll
 let d=`M${x0},${y+h*.4}`;for(let x=x0;x<x1;x+=28)d+=` q7,-${h*.18} 14,0 q7,${h*.18} 14,0`;s+=`<path d="${d}" fill="none" stroke="${ICE.sh}" stroke-width="2"/>`;for(let x=x0+7;x<x1;x+=14)s+=iceLeaf(x,y+h*.4+((x-x0)%28<14?-h*.1:h*.1),h*.16,(x-x0)%28<14?-60:60,ICE.lit);
 // the cornice and its dentils, with a cast shadow below the overhang
 s+=`<rect x="${x0-10}" y="${y-10}" width="${x1-x0+20}" height="10" fill="${ICE.lit}" stroke="${ICE.sh}" stroke-width=".8"/>`+Array.from({length:Math.floor((x1-x0+16)/9)},(_,k)=>`<rect x="${x0-8+k*9}" y="${y}" width="5" height="5" fill="${ICE.sh}"/>`).join('')+`<rect x="${x0}" y="${y+5}" width="${x1-x0}" height="3" fill="${ICE.deep}" opacity=".35"/>`;
 return s}
function pediment(x0,x1,yb,h,o={}){ // a triangular gable whose tympanum holds a carved tree; o.broken: 'L' or 'R' keeps only that half
 const xm=(x0+x1)/2;let s='';
 const tri=o.broken=='L'?`${x0},${yb} ${xm-20},${yb-h*(xm-20-x0)/(xm-x0)} ${xm-20},${yb}`:o.broken=='R'?`${xm+20},${yb} ${xm+20},${yb-h*(x1-xm-20)/(x1-xm)} ${x1},${yb}`:`${x0},${yb} ${xm},${yb-h} ${x1},${yb}`;
 s+=`<polygon points="${tri}" fill="${ICE.sh}"/>`;
 if(!o.broken){s+=`<path d="M${xm},${yb} Q${xm-3},${yb-h*.4} ${xm},${yb-h*.62}" fill="none" stroke="${ICE.hi}" stroke-width="6"/>`;for(let k=0;k<5;k++){const t=k/5,y=yb-h*(.15+t*.45),L=(x1-x0)*.36*(1-t);s+=`<path d="M${xm},${T3(y)} q${T3(-L*.5)},${T3(-6)} ${T3(-L)},${T3(-2)} M${xm},${T3(y)} q${T3(L*.5)},${T3(-6)} ${T3(L)},${T3(-2)}" fill="none" stroke="${ICE.hi}" stroke-width="${T3(3-t*2)}"/>`+leafSpray(xm-L,y-2,3,8,180,80,k)+leafSpray(xm+L,y-2,3,8,0,80,k+9)}}
 // raking cornices with dentils
 const edge=(ax,ay,bx,by)=>`<line x1="${T3(ax)}" y1="${T3(ay)}" x2="${T3(bx)}" y2="${T3(by)}" stroke="${ICE.lit}" stroke-width="9" stroke-linecap="square"/><line x1="${T3(ax)}" y1="${T3(ay+5)}" x2="${T3(bx)}" y2="${T3(by+5)}" stroke="${ICE.sh}" stroke-width="2" stroke-dasharray="4 4"/>`;
 if(o.broken!='R')s+=edge(x0-8,yb,o.broken=='L'?xm-20:xm,o.broken=='L'?yb-h*(xm-20-x0+8)/(xm-x0):yb-h);
 if(o.broken!='L')s+=edge(o.broken=='R'?xm+20:xm,o.broken=='R'?yb-h*(x1-xm-20+8)/(x1-xm):yb-h,x1+8,yb);
 s+=`<rect x="${o.broken=='R'?xm+20:x0-8}" y="${yb-4}" width="${o.broken?(x1-xm-20+8+(o.broken=='L'?0:8)):x1-x0+16}" height="8" fill="${ICE.lit}" stroke="${ICE.sh}" stroke-width=".7"/>`;
 return s}
function recess(x,y,w,h,depth=1,o={}){ // a deep-cut niche: arched, dark, a lit sill, a shadowed lintel; o.relief: a carved sapling inside
 const r=Math.min(w/2,h*.3),arch=`M${x},${y+h} V${y+r} A${w/2},${r} 0 0 1 ${x+w},${y+r} V${y+h} Z`;
 let s=`<path d="M${x-5},${y+h} V${y+r} A${w/2+5},${r+5} 0 0 1 ${x+w+5},${y+r} V${y+h} Z" fill="${ICE.hi}" stroke="${ICE.sh}" stroke-width=".8"/><path d="${arch}" fill="${depth>1?ICE.abyss:ICE.deep}"/><path d="M${x+w*.78},${y+h} V${y+r*.6} A${w/2},${r} 0 0 1 ${x+w},${y+r} V${y+h} Z" fill="#1a3258" opacity=".45"/><rect x="${x}" y="${y+h-4}" width="${w}" height="4" fill="${ICE.mid}"/>`;
 if(o.relief){const mx=x+w/2,b=y+h-6,t=y+r*.7;s+=`<path d="M${mx},${b} C${mx-6},${b-(b-t)*.4} ${mx+6},${b-(b-t)*.6} ${mx},${t+10}" fill="none" stroke="${ICE.sh}" stroke-width="${T3(w*.09)}"/>`;
  for(let k=0;k<4;k++){const yy=b-(b-t)*(.35+k*.17),L=w*(.34-k*.05);s+=`<path d="M${mx},${T3(yy)} q${T3(-L*.6)},-6 ${T3(-L)},-14 M${mx},${T3(yy)} q${T3(L*.6)},-6 ${T3(L)},-14" fill="none" stroke="${ICE.sh}" stroke-width="2"/>`+iceLeaf(mx-L,yy-14,w*.16,-140,ICE.mid)+iceLeaf(mx+L,yy-14,w*.16,-40,ICE.mid)}
  s+=iceLeaf(mx,t+10,w*.18,-90,ICE.mid)}
 return s}
function coldspotFacade(o={}){
 let s=`<defs><linearGradient id="k5sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9aaed8"/><stop offset="1" stop-color="#f2d8d4"/></linearGradient><linearGradient id="k5cliff" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7aaad0"/><stop offset=".5" stop-color="#a6d0ea"/><stop offset="1" stop-color="#6e9ec6"/></linearGradient></defs>`;
 const G=578,X0=96,X1=864,cx=480;
 s+=`<rect width="960" height="600" fill="url(#k5sky)"/><rect y="0" width="960" height="${G}" fill="url(#k5cliff)"/>`;
 for(let k=0;k<26;k++){const x=R4(k,90)*960;if(x>X0-30&&x<X1+30)continue;s+=`<path d="M${T3(x)},0 q${T3(R4(k,91)*12-6)},${T3(200)} ${T3(R4(k,92)*10-5)},${G}" fill="none" stroke="#fff" stroke-width="${T3(.6+R4(k,93))}" opacity=".3"/>`}
 s+=`<g transform="translate(480,${G}) scale(.9) translate(-480,${-G})">`;
 // the cut: the whole front sits back in the cliff, under a deep overhang
 s+=`<path d="M${X0-30},${G} V24 Q${cx},4 ${X1+30},24 V${G} Z" fill="${ICE.deep}"/><path d="M${X0-30},24 Q${cx},4 ${X1+30},24 L${X1+16},40 Q${cx},22 ${X0-16},40 Z" fill="${ICE.abyss}"/><path d="M${X1+30},24 V${G} L${X1+12},${G} V40 Z" fill="${ICE.abyss}" opacity=".6"/><path d="M${X0-30},24 V${G} L${X0-14},${G} V40 Z" fill="${ICE.sh}"/>`;
 // ---- lower storey: six columns, the great door, a gable with a carved tree ----
 const LB=G,LT=412,cols=[150,270,370,590,690,810];
 s+=`<rect x="${X0}" y="${LT-40}" width="${X1-X0}" height="${LB-LT+40}" fill="${ICE.mid}"/>`;
 // deep niches between the outer columns, a second, deeper cut behind the inner pair
 s+=recess(180,432,60,132,1,{relief:true})+recess(720,432,60,132,1,{relief:true})+recess(298,420,44,150,2)+recess(618,420,44,150,2);
 // carved roots spill from the door across the floor of the portico
 for(let k=0;k<8;k++){const f=k<4?-1:1,j=k%4;s+=`<path d="M${cx+f*60},${LB-30} q${f*(30+j*20)},${10+j*3} ${f*(70+j*40)},${26}" fill="none" stroke="${ICE.hi}" stroke-width="${6-j}" stroke-linecap="round"/>`}
 // the great door: stepped frames cut deeper and deeper, then the dark
 [[0,ICE.hi],[12,ICE.mid],[24,ICE.sh],[36,ICE.deep]].forEach(([i,c])=>s+=`<path d="M${404+i},${LB} V${430+i} Q${cx},${370+i} ${556-i},${430+i} V${LB} Z" fill="${c}"/>`);
 s+=`<path d="M446,${LB} V470 Q${cx},440 514,470 V${LB} Z" fill="${ICE.abyss}"/><path d="M446,${LB} V470 Q${cx},440 514,470 V${LB}" fill="none" stroke="#1a2e52" stroke-width="2"/>`;
 // bark twisting up both jambs, meeting in leaves at the arch's crown
 [[410,1],[550,-1]].forEach(([x,f])=>{let d=`M${x},${LB}`;for(let y=LB;y>440;y-=20)d+=` q${f*8},-10 0,-20`;s+=`<path d="${d}" fill="none" stroke="${ICE.lit}" stroke-width="5"/>`});
 s+=leafSpray(cx,392,9,26,-90,200,5)+leafSpray(cx,400,6,18,-90,140,7);
 cols.forEach((x,i)=>s+=barkColumn(x,LB,LT,40,i*1.3));
 s+=cornice(X0,X1,LT-74,38);
if(o.canopy) [[150,68],[270,62],[370,70],[590,70],[690,62],[810,68]].forEach(([x,r],i)=>s+=iceCanopy(x,LT-14,r,30,i*11+3));
  // ---- upper storey: a pavilion each side under half gables; the round kiosk (tholos) in the middle, its roof a crown of leaves ----
 const UB=LT-140,UT=72;
 s+=`<rect x="${X0}" y="${UB-14}" width="${X1-X0}" height="14" fill="${ICE.hi}" stroke="${ICE.sh}" stroke-width=".8"/>`;
 // deep shadowed bays between the pavilions and the tholos, with stair-cut niches in them
 s+=recess(300,UT-20,100,UB-UT+6,2)+recess(560,UT-20,100,UB-UT+6,2)+recess(326,UT+50,48,110,1,{relief:true})+recess(586,UT+50,48,110,1,{relief:true});
 [[X0,300],[660,X1]].forEach(([a,b],i)=>{s+=`<rect x="${a}" y="${UT}" width="${b-a}" height="${UB-UT-14}" fill="${ICE.mid}"/>`+recess(a+(b-a)*.32,UT+34,(b-a)*.36,UB-UT-60,1,{relief:true});
  [a+30,b-30].forEach((x,j)=>s+=barkColumn(x,UB-14,UT+34,30,i*3+j));
  s+=cornice(a,b,UT-6,30)+pediment(a,b,UT-16,52,{broken:i?'R':'L'})+(o.canopy?[a+30,b-30].map((x,j)=>iceCanopy(x,UT+44,j==(i?0:1)?70:52,24,i*7+j*3+40)).join(''):'');
  // the gable's broken end sprouts a branch that reaches toward the tholos
  const ex=i?b-104:a+104,ey=UT-40;s+=`<path d="M${ex},${ey} q${i?-30:30},-24 ${i?-80:80},-30" fill="none" stroke="${ICE.hi}" stroke-width="7" stroke-linecap="round"/>`+leafSpray(i?ex-80:ex+80,ey-30,6,18,i?160:20,120,i*9)});
 s+=pediment(230,730,LT-84,64);
 // the tholos: drum and columns wound in bark, frieze, conical roof of overlapping leaves, a seed-shaped finial
 const TX0=400,TX1=560,TB=LT-84-64;s+=`<rect x="${TX0}" y="${UT-4}" width="${TX1-TX0}" height="${TB-UT+4}" fill="${ICE.sh}"/><rect x="${TX0+10}" y="${UT+20}" width="${TX1-TX0-20}" height="${TB-UT-30}" fill="${ICE.deep}"/><rect x="${TX0-6}" y="${TB-8}" width="${TX1-TX0+12}" height="10" fill="${ICE.hi}" stroke="${ICE.sh}" stroke-width=".8"/>`;
 [TX0+16,TX0+60,TX1-60,TX1-16].forEach((x,j)=>s+=barkColumn(x,TB-6,UT+26,24,j*2+7));
 s+=cornice(TX0-10,TX1+10,UT-10,24);
if(o.canopy) [TX0+16,TX0+60,TX1-60,TX1-16].forEach((x,j)=>s+=iceCanopy(x,UT+36,j==0||j==3?36:28,18,j*5+60));
 for(let r=0;r<5;r++){const y=UT-14-r*11,hw=(TX1-TX0)/2+14-r*16;for(let k=-hw;k<=hw;k+=14)s+=`<path d="M${T3(cx+k-7)},${T3(y)} q7,-12 14,0" fill="${r%2?ICE.hi:ICE.lit}" stroke="${ICE.sh}" stroke-width=".8"/>`}
 s+=`<ellipse cx="${cx}" cy="${UT-76}" rx="10" ry="14" fill="${ICE.lit}" stroke="${ICE.sh}"/>`+leafSpray(cx,UT-86,5,12,-90,160,33);
 // great branches spread from the crown over both bays, the tree's top across the whole front
 [[1],[-1]].forEach(([f])=>{s+=`<path d="M${cx+f*30},${UT-40} C${cx+f*90},${UT-64} ${cx+f*190},${UT-30} ${cx+f*300},${UT-44}" fill="none" stroke="${ICE.deep}" stroke-width="13" stroke-linecap="round"/><path d="M${cx+f*30},${UT-40} C${cx+f*90},${UT-64} ${cx+f*190},${UT-30} ${cx+f*300},${UT-44}" fill="none" stroke="${ICE.hi}" stroke-width="9" stroke-linecap="round"/>`;
  for(let k=1;k<9;k++){const t=k/9,x=cx+f*(30+270*t),y=UT-40-24*Math.sin(t*Math.PI)-4*t;s+=leafSpray(x,y,3,14,f>0?-60:-120,110,k*3+(f>0?0:50))}});
 // vines trailing down the pavilions' outer edges
 [[X0+6,1],[X1-6,-1]].forEach(([x,f])=>{let d=`M${x},${UT-20}`;for(let y=UT-20;y<UB;y+=24)d+=` q${f*10},12 0,24`;s+=`<path d="${d}" fill="none" stroke="${ICE.hi}" stroke-width="3"/>`;for(let y=UT;y<UB;y+=24)s+=iceLeaf(x,y,12,f>0?20:160)});
 s+=`</g>`;
 // tiny people at the door, for scale
 s+=`<rect y="${G}" width="960" height="${600-G}" fill="#eef4f8"/>`+[0,1,2].map(k=>`<rect x="${380-k*12}" y="${G+k*6}" width="${200+k*24}" height="6" fill="${ICE.hi}" stroke="${ICE.sh}" stroke-width=".6"/>`).join('');
 s+=person(452,596,.42,'#3f6a8a')+person(470,597,.42,'#c8503a',{wave:1})+person(560,597,.42,'#4a8a4a');
 if(o.blast)s+=coldspotBlast(cx,T3(G-(G-(UT+40))*.9));
 return s}
function coldspotBlast(ex,ey){ // the explosion, as a layer over the finished front: ragged, roughly round; the old gateway's broken ring inside
 const pts=[];for(let k=0;k<26;k++){const a=k/26*6.283,r=86+(R4(k,80)-.5)*36+(k%2?-9:7);pts.push(`${T3(ex+r*Math.cos(a))},${T3(ey+r*Math.sin(a)*.92)}`)}
 const hole=`M${pts.join(' L')} Z`;let s=`<path d="${hole}" fill="none" stroke="#5a5068" stroke-width="22" stroke-linejoin="round" opacity=".35"/><path d="${hole}" fill="#16203a"/>`;
 for(let k=0;k<12;k++){const a=k/12*6.283+R4(k,81),r0=88,r1=112+R4(k,82)*40;s+=`<path d="M${T3(ex+r0*Math.cos(a))},${T3(ey+r0*Math.sin(a))} l${T3((r1-r0)*.5*Math.cos(a+.2))},${T3((r1-r0)*.5*Math.sin(a+.2))} l${T3((r1-r0)*.5*Math.cos(a-.15))},${T3((r1-r0)*.5*Math.sin(a-.15))}" fill="none" stroke="#3a5a7a" stroke-width="1.8"/>`}
 s+=`<path d="M${ex-74},${ey+40} L${ex+70},${ey+36} L${ex+74},${ey+46} L${ex-74},${ey+50} Z" fill="#6a8aa8"/><circle cx="${ex}" cy="${ey-4}" r="42" fill="none" stroke="#7fe0e8" stroke-width="16" opacity=".12"/>`;
 s+=[[200,320],[340,370],[20,90],[110,160]].map(([a,b])=>{const A=a/57.3,B=b/57.3,P=(t,r)=>`${T3(ex+r*Math.cos(t))},${T3(ey-4+r*Math.sin(t))}`;return `<path d="M${P(A,42)} A42,42 0 0 1 ${P(B,42)}" fill="none" stroke="#9a9ab0" stroke-width="9"/><path d="M${P(A,42)} A42,42 0 0 1 ${P(B,42)}" fill="none" stroke="#7fe0e8" stroke-width="2" opacity=".7"/>`}).join('');
 s+=[[ex-150,ey+70,20,-30],[ex+140,ey-60,16,40],[ex+160,ey+60,14,10],[ex-130,ey-80,12,-50],[ex-200,590,34,8],[ex+210,592,28,-12],[ex+80,594,22,20]].map(([x,y,w,r])=>`<rect x="${x}" y="${y}" width="${w}" height="${w*.4}" rx="3" fill="#cfe6f4" stroke="${ICE.sh}" transform="rotate(${r} ${x} ${y})"/>`).join('');
 return s}
function coldspotPlan(){ // the inside, as diagrams: ground-floor plan and a section through the front
 let s=`<rect width="960" height="600" fill="#f4f8fa"/>`;const lit='#ffd98a';
 s+=lab(40,50,'Ground floor (plan)',{s:16});const ix=40,py=70,iw=420,ph=420;
 s+=`<rect x="${ix}" y="${py}" width="${iw}" height="${ph}" fill="#cfe6f4"/><rect x="${ix+140}" y="${py+20}" width="140" height="${ph-20}" fill="#f4e4c0"/>`+lab(ix+210,py+220,'great hall',{s:14,a:'middle'});
 [[ix+20,'left stairs'],[ix+iw-120,'right stairs']].forEach(([x,t])=>{s+=`<rect x="${x}" y="${py+20}" width="100" height="120" fill="#2a3442"/>`+Array.from({length:12},(_,k)=>`<line x1="${x+4}" y1="${py+28+k*9}" x2="${x+96}" y2="${py+28+k*9}" stroke="#4a5a6a"/>`).join('')+lab(x+50,py+160,t,{s:12,a:'middle'})+lab(x+50,py+176,'(dark until lit)',{s:11,a:'middle'})});
 s+=`<path d="M${ix+140},${py+80} H${ix+120} M${ix+280},${py+80} H${ix+300}" stroke="#c8503a" stroke-width="3"/><line x1="${ix}" y1="${py+ph}" x2="${ix+iw}" y2="${py+ph}" stroke="#2a6a9a" stroke-width="6"/><rect x="${ix+175}" y="${py+ph-5}" width="70" height="10" fill="#2c5482"/>`+lab(ix+210,py+ph+24,'the carved front; the great doors',{s:12,a:'middle'});
 s+=lab(520,50,'Section (front on the left)',{s:16});const sx=520,sy=70,sw=400,fh=78;
 s+=`<rect x="${sx}" y="${sy}" width="24" height="${fh*5}" fill="#86b4d4"/>`;
 ['home','old gateway (broken ring)','shared room','home','great hall'].forEach((t,f)=>{const y=sy+f*fh;if(f==4)s+=`<rect x="${sx+24}" y="${y}" width="${sw-24}" height="${fh}" fill="#f4e4c0"/>`+lab(sx+150,y+44,t,{s:13});
  else s+=`<rect x="${sx+24}" y="${y+4}" width="230" height="${fh-8}" fill="${f==1?'#3a4458':f==2?'#e8d0f0':'#f4dca8'}"/><rect x="${sx+6}" y="${y+24}" width="18" height="26" fill="${lit}"/><rect x="${sx+258}" y="${y+4}" width="${sw-258}" height="${fh-8}" fill="#2a3442"/><line x1="${sx+264}" y1="${y+fh-8}" x2="${sx+sw-6}" y2="${y+8}" stroke="#4a5a6a" stroke-width="3"/>`+lab(sx+36,y+44,t,{s:13,c:f==1?'#fff':'#1c2422',h:f==1?'rgba(0,0,0,.4)':'rgba(255,255,255,.85)'})});
 s+=lab(sx+330,sy+fh*5+24,'stairs: dark until lit',{s:12,a:'middle'})+lab(40,560,'Windows come next: the carving gives many places for them.',{s:14});
 return s}

function coldspotPetra(){return coldspotFacade({blast:true})}
function coldspotBefore(){return coldspotFacade({})}

/* ================= Good Road: a run-down fishing village ================= */
function shackHouse(x,y,w,h,o={}){ // cheap, patched, heavily insulated; y = ground
 const sag=o.sag??10,seed=o.seed||0;let s='';
 // sod banked against the wall, walls of mismatched boards with tufts of stuffing in the gaps
 s+=`<rect x="${x}" y="${y-h}" width="${w}" height="${h}" fill="#8a8a82"/>`;
 for(let k=0;k<w/9;k++){const bx=x+k*9,c=['#7a7a72','#8a8a80','#6a6e6a','#9a8a78','#7a8a90','#a07a5a'][Math.floor(R4(k,seed)*6)];s+=`<rect x="${bx}" y="${T3(y-h+R4(k,seed+1)*4)}" width="9" height="${T3(h-R4(k,seed+1)*4)}" fill="${c}" stroke="#4a4a44" stroke-width=".5"/>`;if(R4(k,seed+2)<.25)s+=`<path d="M${bx+8},${T3(y-h*.6)} q3,-4 1,-8 q3,2 2,8" fill="#d8c8a0"/>`}
 s+=`<rect x="${x+w*.62}" y="${y-h*.66}" width="${w*.22}" height="${h*.3}" fill="#5a6a7a" stroke="#3a3a34"/><line x1="${x+w*.62}" y1="${y-h*.6}" x2="${x+w*.84}" y2="${y-h*.42}" stroke="#a07a5a" stroke-width="4"/>`;// a boarded window
 s+=seaWin(x+w*.25,y-h*.55,7,seed,'#4a4a44');// a porthole someone salvaged
 s+=`<rect x="${x+w*.4}" y="${y-h*.72}" width="${w*.16}" height="${h*.72}" fill="#5a4a3a" transform="rotate(${o.lean||2} ${x+w*.4} ${y})"/><circle cx="${x+w*.53}" cy="${y-h*.36}" r="1.8" fill="#c8a04a"/>`;// a door hung crooked
 s+=`<path d="M${x-6},${y} Q${x-2},${y-h*.4} ${x+8},${y-h*.5} L${x+8},${y} Z" fill="#6a7a4a"/>`;// sod banked against the end wall
 // the roof: very thick seaweed thatch, sagging in the middle, with rope and stone weights over it
 const rt=y-h,rh=h*.9;s+=`<path d="M${x-14},${rt+6} Q${x-16},${rt-rh*.4} ${x+w*.2},${rt-rh*.92} Q${x+w*.5},${rt-rh+sag} ${x+w*.8},${rt-rh*.92} Q${x+w+16},${rt-rh*.4} ${x+w+14},${rt+6} Q${x+w*.5},${rt+14} ${x-14},${rt+6} Z" fill="#5a5048"/>`;
 for(let k=0;k<12;k++)s+=`<path d="M${T3(x-10+k*(w+20)/12)},${rt+6} q${T3(R4(k,seed+3)*6-3)},-14 ${T3(R4(k,seed+4)*8-4)},-30" fill="none" stroke="#3e3630" stroke-width="2" opacity=".6"/>`;
 s+=`<path d="M${x-6},${rt-rh*.2} Q${x+w*.5},${rt-rh*.6+sag*.6} ${x+w+6},${rt-rh*.2}" fill="none" stroke="#c8b89a" stroke-width="1.6"/>`+[x+4,x+w-10].map(rx=>`<circle cx="${rx}" cy="${rt-rh*.12}" r="6" fill="#8a8a8a"/>`).join('');
 s+=`<rect x="${x+w*.68}" y="${rt-rh*1.05}" width="10" height="${rh*.4}" fill="#7a6a60" transform="rotate(-8 ${x+w*.68} ${rt-rh*.65})"/><rect x="${x+w*.66}" y="${rt-rh*1.1}" width="16" height="5" fill="#9a9aa0" transform="rotate(-8 ${x+w*.68} ${rt-rh*.65})"/><path d="M${x+w*.7},${rt-rh*1.14} q-10,-14 4,-26 q12,-12 -2,-26" fill="none" stroke="#bbb" stroke-width="4" opacity=".5"/>`;
 // a tin lean-to and a tarp patch
 if(o.leanTo)s+=`<polygon points="${x+w},${y-h*.7} ${x+w+50},${y-h*.4} ${x+w+50},${y} ${x+w},${y}" fill="#7a7068"/><polygon points="${x+w-2},${y-h*.74} ${x+w+56},${y-h*.42} ${x+w+56},${y-h*.36} ${x+w-2},${y-h*.66}" fill="#9aa0a4"/>`+[1,2,3,4].map(k=>`<line x1="${x+w+k*11}" y1="${T3(y-h*.7+k*11*.3*h/50/ (h/50))}" x2="${x+w+k*11}" y2="${T3(y-h*.66+k*11*.3*h/50/(h/50))}" stroke="#6a7074"/>`).join('');
 s+=`<rect x="${x+w*.1}" y="${rt-rh*.55}" width="${w*.22}" height="${rh*.22}" fill="#3a6a8a" opacity=".85" transform="rotate(-6 ${x+w*.2} ${rt-rh*.45})"/>`;
 return s}
function goodRoadScene(){
 let s=`<defs><linearGradient id="g4sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a96a0"/><stop offset="1" stop-color="#d0d4d0"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#g4sky)"/><path d="M0,300 Q200,280 420,296 L420,330 L0,330 Z" fill="#7a8478"/>`;
 s+=`<rect y="320" width="960" height="280" fill="#4a6a7a"/>`+Array.from({length:16},(_,k)=>ripple(20+k*60,350+(k%4)*40,30,'#c8d8e0',.5)).join('');
 // shingle beach sloping down to the water on the left two-thirds
 s+=`<path d="M0,380 Q300,360 640,400 L700,600 L0,600 Z" fill="#9a9488"/>`+Array.from({length:60},(_,k)=>`<ellipse cx="${T3(R4(k,60)*660)}" cy="${T3(420+R4(k,61)*180)}" rx="${T3(3+R4(k,62)*4)}" ry="${T3(2+R4(k,62)*2)}" fill="${['#b0aa9c','#7a7468','#c8c0b0'][k%3]}"/>`).join('');
 // tarred net sheds at the back
 [[40,392,40,90],[90,390,36,80]].forEach(([x,y,w,h])=>s+=`<rect x="${x}" y="${y-h}" width="${w}" height="${h}" fill="#2a2a2a"/><polygon points="${x-4},${y-h} ${x+w/2},${y-h-26} ${x+w+4},${y-h}" fill="#1a1a1a"/><rect x="${x+w*.3}" y="${y-30}" width="${w*.4}" height="30" fill="#3a3030"/>`);
 s+=shackHouse(150,440,150,90,{seed:1,sag:14,leanTo:true})+shackHouse(390,420,120,76,{seed:4,sag:8,lean:-3});
 // an upturned boat for a roof
 s+=`<rect x="250" y="490" width="110" height="40" fill="#7a7068"/><path d="M236,492 Q300,440 374,492 Z" fill="#8a4a3a" stroke="#4a2a1a" stroke-width="2"/>`+[0,1,2,3].map(k=>`<path d="M${246+k*2},${488-k*8} Q300,${452-k*4} ${364-k*2},${488-k*8}" fill="none" stroke="#5a2a1a"/>`).join('')+`<rect x="290" y="504" width="22" height="26" fill="#4a3a30"/>`;
 s+=shackHouse(40,560,140,96,{seed:7,sag:16,lean:4});
 // the pier: leaning piles, missing planks
 s+=Array.from({length:9},(_,k)=>`<rect x="${600+k*38}" y="432" width="7" height="${80+k*4}" fill="#4a3a2a" transform="rotate(${[2,-3,4,0,-5,3,-2,6,-4][k]} ${603+k*38} 432)"/>`).join('');
 s+=Array.from({length:44},(_,k)=>([7,8,15,22,23,24,31,38].includes(k)?'':`<rect x="${600+k*7.6}" y="426" width="6.6" height="8" fill="${k%5?'#8a7a64':'#6a5a48'}"/>`)).join('');
 // lobster pots, a drying rack, nets, gulls
 s+=[[520,520],[544,520],[532,500]].map(([x,y])=>`<path d="M${x-12},${y} v-16 q12,-10 24,0 v16 Z" fill="none" stroke="#5a4a3a" stroke-width="2"/><line x1="${x-12}" y1="${y-8}" x2="${x+12}" y2="${y-8}" stroke="#5a4a3a"/>`).join('');
 s+=`<line x1="310" y1="410" x2="380" y2="410" stroke="#5a4030" stroke-width="3"/>`+[316,330,344,358,372].map(x=>`<path d="M${x},410 l-4,14 l4,5 l4,-5 Z" fill="#b8a898"/>`).join('')+`<line x1="310" y1="410" x2="306" y2="450" stroke="#5a4030" stroke-width="3"/><line x1="380" y1="410" x2="384" y2="450" stroke="#5a4030" stroke-width="3"/>`;
 s+=`<path d="M300,440 q20,30 50,10 q20,-14 40,8" fill="none" stroke="#6a8a6a" stroke-width="1" opacity=".8"/>`+Array.from({length:6},(_,k)=>`<path d="M${306+k*14},440 l6,18" stroke="#6a8a6a" opacity=".6"/>`).join('');
 [[700,160],[760,190],[640,220]].forEach(([x,y])=>s+=`<path d="M${x-12},${y} q6,-8 12,0 q6,-8 12,0" fill="none" stroke="#f0f0f0" stroke-width="2.4"/>`);
 s+=person(470,540,1,'#5a6a7a')+person(820,426,.8,'#8a3a2a');
 s+=lab(20,40,'not built to code: sagging, patched, thick seaweed thatch, stuffed walls, sod on the north side',{s:13});
 return s}

/* ================= Crystal: A-frames on the flood wall ================= */
function aFrame(x,y,w,h,col,o={}){ // front-on A-frame with the roof's side slope receding; y = base
 const d=w*.3,dy=-w*.13;let s='';
 // the far roof slope (side), seen receding to the right
 s+=`<polygon points="${x+w/2},${y-h} ${x+w/2+d},${y-h+dy} ${x+w+d+6},${y+dy+2} ${x+w+6},${y+2}" fill="#3a3030"/>`;for(let k=1;k<7;k++){const t=k/7;s+=`<line x1="${T3(x+w/2+(w/2+6)*t)}" y1="${T3(y-h+(h+2)*t)}" x2="${T3(x+w/2+d+(w/2+6)*t)}" y2="${T3(y-h+dy+(h+2)*t)}" stroke="#2a2020" stroke-width="1"/>`}
 // the gable end, painted, with a big glazed triangle and a balcony
 s+=`<polygon points="${x},${y} ${x+w/2},${y-h} ${x+w},${y}" fill="${col}"/>`;
 for(let k=1;k<h/8;k++){const yy=y-k*8,half=(w/2)*(k*8)/h;s+=`<line x1="${T3(x+half)}" y1="${yy}" x2="${T3(x+w-half)}" y2="${yy}" stroke="#000" stroke-opacity=".1"/>`}
 s+=`<polygon points="${x+w*.28},${y-h*.42} ${x+w/2},${y-h*.86} ${x+w*.72},${y-h*.42}" fill="#ffd98a" stroke="#fff" stroke-width="3"/><line x1="${x+w/2}" y1="${y-h*.86}" x2="${x+w/2}" y2="${y-h*.42}" stroke="#fff" stroke-width="2"/><line x1="${x+w*.39}" y1="${y-h*.64}" x2="${x+w*.61}" y2="${y-h*.64}" stroke="#fff" stroke-width="2"/>`;
 s+=`<rect x="${x+w*.24}" y="${y-h*.42}" width="${w*.52}" height="4" fill="#fff"/>`+Array.from({length:7},(_,k)=>`<rect x="${T3(x+w*.25+k*w*.08)}" y="${y-h*.42}" width="2" height="${h*.1}" fill="#fff"/>`).join('')+`<rect x="${x+w*.24}" y="${T3(y-h*.32)}" width="${w*.52}" height="3" fill="#fff"/>`;
 s+=door(x+w*.42,y-h*.26,w*.16,h*.26,'#fff',{planks:2,frame:'#f4f0e8',step:'#bcbcb4'})+`<rect x="${T3(x+w*.44)}" y="${T3(y-h*.24)}" width="${T3(w*.12)}" height="${T3(h*.22)}" fill="${col}" opacity=".5"/>`+win(x+w*.16,y-h*.2,w*.12,h*.1,true,'#fff')+win(x+w*.72,y-h*.2,w*.12,h*.1,true,'#fff');
 // the near roof edge: thick dark slope with white trim
 s+=`<polyline points="${x-8},${y+2} ${x+w/2},${y-h-6} ${x+w+8},${y+2}" fill="none" stroke="#3a3030" stroke-width="10" stroke-linejoin="miter"/><polyline points="${x-8},${y+2} ${x+w/2},${y-h-6} ${x+w+8},${y+2}" fill="none" stroke="#fff" stroke-width="2.5"/>`;
 s+=`<rect x="${x+w/2+d*.5}" y="${y-h*.7+dy*.5}" width="7" height="22" fill="#5a4a4a"/>`;// chimney on the far slope
 return s}
function crystalScene(){
 let s=`<defs><linearGradient id="y4sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7ab4e0"/><stop offset="1" stop-color="#e4f0f4"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#y4sky)"/>`;
 s+=`<path d="M0,330 L120,140 L210,250 L330,90 L470,260 L600,120 L760,280 L860,170 L960,240 L960,360 L0,360 Z" fill="#6a7a8a"/>`+[[120,140],[330,90],[600,120],[860,170]].map(([x,y])=>`<polygon points="${x-30},${y+44} ${x},${y} ${x+34},${y+50} ${x+14},${y+40} ${x},${y+52}" fill="#fff"/>`).join('');
 s+=`<rect y="350" width="960" height="250" fill="#3f7aa0"/>`;
 // the stone flood wall (quay) and the row of A-frames on it
 s+=`<rect y="430" width="960" height="70" fill="#8c8c84"/>`+Array.from({length:4},(_,r)=>Array.from({length:17},(_,k)=>`<rect x="${k*60-(r%2)*30}" y="${430+r*17.5}" width="58" height="16" fill="none" stroke="#6c6c64"/>`).join('')).join('')+`<rect y="424" width="960" height="8" fill="#a8a8a0"/>`;
 ['#d9473a','#f2c81e','#2f6fae','#3f9a5a','#e87a2a','#d9473a'].forEach((col,k)=>s+=aFrame(30+k*155,424,120,180+(k%2)*24,col,{}));
 s+=`<rect y="500" width="960" height="100" fill="#2f5d78"/>`+Array.from({length:12},(_,k)=>ripple(30+k*80,530+(k%3)*20,30)).join('');
 // a moored boat and a ladder down the wall
 s+=`<path d="M380,522 Q440,546 500,522 L490,512 L390,512 Z" fill="#f2ead2" stroke="#5a4a3a"/><line x1="440" y1="512" x2="440" y2="470" stroke="#5a4a3a" stroke-width="2"/>`+ladder(700,432,512,12,'#5a4a3a');
 s+=person(160,424,.9,'#2f6fae')+person(640,424,.9,'#d9473a',{wave:1});
 return s}

/* ================= Acorn: root doors on the tree ================= */
function acornScene(){ // card units (240 x 150), scaled 4x. The platform rings the trunk; the stair rises through a hatch in it
 const PY=46,PRX=64,PRY=14,dA=2.2*6.283/40,a0=1.2,dy=(132-PY)/40;
 const low=acornStair(120,132,PY+dy*5,22,40,2.2*35/40,35,a0); // the 35 steps below the platform
 const top=acornStair(120,PY+dy*5,PY,22,40,2.2*5/40,5,a0+35*dA); // the last 5, coming up through the hatch
 const E=(a,r=1,dy0=0)=>[T3(120+PRX*r*Math.cos(a)),T3(PY+dy0+PRY*r*Math.sin(a))];
 let s=`<rect width="240" height="150" fill="#cfe2ea"/><rect x="0" y="136" width="240" height="14" fill="#4a5a30"/><ellipse cx="120" cy="14" rx="118" ry="24" fill="#2f5a26"/><ellipse cx="78" cy="8" rx="62" ry="15" fill="#3f6a2e"/><ellipse cx="168" cy="10" rx="64" ry="16" fill="#4a7a34"/>`+low.back;
 // the buttress roots with doors against the trunk
 const root=(f)=>{const X=v=>T3(120+f*v);return `<path d="M${X(20)},70 Q${X(26)},110 ${X(50)},124 Q${X(76)},136 ${X(110)},142 L${X(112)},146 L${X(20)},146 Z" fill="#5a3420"/><path d="M${X(22)},80 Q${X(30)},114 ${X(56)},128 Q${X(80)},138 ${X(108)},143" fill="none" stroke="#7a4a2a" stroke-width="1.5"/>`+[0,1,2].map(k=>`<path d="M${X(24+k*4)},${92+k*12} Q${X(40+k*10)},${124+k*4} ${X(70+k*12)},${140}" fill="none" stroke="#2e1a0c" stroke-width=".7" opacity=".55"/>`).join('')};
 s+=root(-1)+root(1)+`<path d="M98,142 Q90,146 62,148 L62,150 L178,150 L178,148 Q150,146 142,140 Z" fill="#7a4a2a"/>`;
 s+=`<rect x="98" y="${PY}" width="44" height="${144-PY}" fill="url(#t2Bark)"/>`+[104,111,118,127,134].map((x,i)=>`<path d="M${x},${PY+2} Q${x+(i%2?3:-3)},90 ${x},140" fill="none" stroke="#2e1a0c" stroke-width=".9" opacity=".55"/>`).join('');
 [[-1],[1]].forEach(([f])=>{const dx=120+f*44-8;s+=`<path d="M${dx-3},143 V128 A11,11 0 0 1 ${dx+19},128 V143 Z" fill="#2a160c"/>`+door(dx,124,16,19,'#8a5a30',{arch:true,win:'#ffd98a',planks:3,nostep:true})+`<rect x="${dx-3}" y="143" width="22" height="2" fill="#7a6a50"/><circle cx="${120+f*34}" cy="112" r="3.2" fill="#ffd98a" stroke="#3a2010" stroke-width="1"/><line x1="${dx+(f>0?20:-4)}" y1="122" x2="${dx+(f>0?20:-4)}" y2="128" stroke="#333"/><circle cx="${dx+(f>0?20:-4)}" cy="130" r="2" fill="#ffc060"/>`});
 s+=low.front;
 // the platform: rim (thickness), deck boards, joists underneath, the trunk through its middle
 s+=`<path d="M${E(0).join(',')} A${PRX},${PRY} 0 0 1 ${E(Math.PI).join(',')} L${E(Math.PI,1,4).join(',')} A${PRX},${PRY} 0 0 0 ${E(0,1,4).join(',')} Z" fill="#6a4428"/><ellipse cx="120" cy="${PY}" rx="${PRX}" ry="${PRY}" fill="#b88a52"/>`;
 for(let k=-5;k<=5;k++){const x=120+k*11,h=PRY*Math.sqrt(Math.max(0,1-((x-120)/PRX)**2));s+=`<line x1="${x}" y1="${T3(PY-h)}" x2="${x}" y2="${T3(PY+h)}" stroke="#9a6e3e" stroke-width=".6"/>`}
 for(let k=0;k<6;k++){const a=Math.PI*(k+.5)/6,[x,y]=E(a,1,4);s+=`<line x1="${x}" y1="${y}" x2="${T3(120+(x-120)*.4)}" y2="${T3(y+14)}" stroke="#4a3018" stroke-width="1.6"/>`}// brackets under the rim to the trunk
 // the hatch where the stair arrives (front left), and the railing on the back half of the rim
 const ha=(a0+35*dA)%(2*Math.PI);s+=`<path d="M${E(ha-.32,.3).join(',')} L${E(ha-.32,.66).join(',')} L${E(ha+.22,.66).join(',')} L${E(ha+.22,.3).join(',')} Z" fill="#2e1e10"/>`;
 const rail=(a1,a2)=>{let p=[],posts='';for(let a=a1;a<=a2+1e-6;a+=(a2-a1)/Math.max(2,Math.round((a2-a1)/.26))){const[x,y]=E(a);p.push(`${x},${T3(+y-9)}`);posts+=`<line x1="${x}" y1="${y}" x2="${x}" y2="${T3(+y-9)}" stroke="#4a3018" stroke-width="1.1"/>`}return posts+`<polyline points="${p.join(' ')}" fill="none" stroke="#5a3a1c" stroke-width="1.6"/><polyline points="${p.join(' ')}" fill="none" stroke="#d8a86a" stroke-width=".6"/>`};
 s+=rail(Math.PI,2*Math.PI);
 s+=top.back+top.front;
 // the trunk carries on up through the deck into the canopy
 s+=`<rect x="98" y="0" width="44" height="${PY}" fill="url(#t2Bark)"/><ellipse cx="120" cy="${PY}" rx="22" ry="5" fill="#3a2414" opacity=".5"/>`+[104,111,118,127,134].map((x,i)=>`<path d="M${x},0 Q${x+(i%2?2:-2)},20 ${x},${PY}" fill="none" stroke="#2e1a0c" stroke-width=".9" opacity=".55"/>`).join('');
 s+=`<ellipse cx="120" cy="2" rx="80" ry="10" fill="#3f6a2e"/>`;
 // the canopy houses stand on the deck, left and right of the trunk
 [[62,'#8a5a3a'],[146,'#7a4a30']].forEach(([x,wc])=>{const y=PY+4;s+=`<rect x="${x}" y="${y-26}" width="32" height="26" fill="${wc}"/><rect x="${x+25}" y="${y-26}" width="7" height="26" fill="#000" opacity=".18"/><path d="M${x-4},${y-24} Q${x+16},${y-42} ${x+36},${y-24} Z" fill="#4a7a34"/>`+door(x+4,y-19,10,19,'#5a3018',{arch:true,win:'#ffd98a',planks:2,nostep:true})+`<circle cx="${x+24}" cy="${y-15}" r="3.4" fill="#ffd98a" stroke="#3a2010" stroke-width="1"/>`});
 // front railing, with a gap where the stair comes up through the hatch; the stair's handrail turns into it
 s+=rail(0,ha-.42)+rail(ha+.3,Math.PI);
 return `<g transform="scale(4)">${s}</g>`}

/* ================= Research Station: ten domes joined on the ground ================= */
function domesScene(){
 let s=`<defs><linearGradient id="d4sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9ab8d8"/><stop offset="1" stop-color="#eef2f6"/></linearGradient><radialGradient id="d4dome" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ffffff"/><stop offset=".6" stop-color="#dde6ec"/><stop offset="1" stop-color="#a8b8c4"/></radialGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#d4sky)"/><path d="M0,250 Q300,220 600,240 Q800,226 960,244 L960,600 L0,600 Z" fill="#f4f8fa"/><path d="M0,250 Q120,200 220,236 Q340,190 460,240" fill="#c8d4e0"/>`;
 const G=(gx,gz)=>[gx+gz*.35,250+gz*.62]; // ground plane to screen
 const D=[[200,60,52],[380,40,40],[560,70,58],[760,50,44],[120,220,44],[330,200,70],[560,230,50],[760,210,60],[240,380,46],[520,390,54]]; // gx, gz, radius
 const L=[[0,1],[1,2],[2,3],[0,4],[1,5],[4,5],[5,6],[2,6],[6,7],[3,7],[5,8],[6,9],[8,9]];
 const items=[];
 L.forEach(([a,b])=>{const[p,q]=[G(D[a][0],D[a][1]),G(D[b][0],D[b][1])];items.push({y:Math.min(p[1],q[1])-1,s:`<line x1="${T3(p[0])}" y1="${T3(p[1])}" x2="${T3(q[0])}" y2="${T3(q[1])}" stroke="#a8b4bc" stroke-width="22" stroke-linecap="round"/><line x1="${T3(p[0])}" y1="${T3(p[1]-4)}" x2="${T3(q[0])}" y2="${T3(q[1]-4)}" stroke="#e8eef2" stroke-width="13" stroke-linecap="round"/><line x1="${T3(p[0])}" y1="${T3(p[1]-8)}" x2="${T3(q[0])}" y2="${T3(q[1]-8)}" stroke="#fff" stroke-width="3" stroke-linecap="round"/>`+[.3,.5,.7].map(t=>`<circle cx="${T3(p[0]+(q[0]-p[0])*t)}" cy="${T3(p[1]+(q[1]-p[1])*t-3)}" r="2.6" fill="#7ad0e0"/>`).join('')})});
 D.forEach(([gx,gz,r],k)=>{const[x,y]=G(gx,gz);let d=`<ellipse cx="${T3(x)}" cy="${T3(y+2)}" rx="${r+6}" ry="${T3(r*.22)}" fill="#000" opacity=".1"/><path d="M${T3(x-r)},${T3(y)} A${r},${r} 0 0 1 ${T3(x+r)},${T3(y)} A${r},${T3(r*.25)} 0 0 1 ${T3(x-r)},${T3(y)} Z" fill="url(#d4dome)" stroke="#8a9aa4"/>`;
  for(let j=1;j<4;j++){const yy=y-r*j/4,hw=r*Math.sqrt(1-(j/4)**2);d+=`<path d="M${T3(x-hw)},${T3(yy)} A${T3(hw)},${T3(hw*.25)} 0 0 0 ${T3(x+hw)},${T3(yy)}" fill="none" stroke="#9aaab4" stroke-width=".9"/>`}
  for(let j=-3;j<=3;j++)d+=`<path d="M${T3(x+r*j/3.4)},${T3(y+r*.24*Math.sqrt(1-(j/3.4)**2))} Q${T3(x+r*j/5)},${T3(y-r*.8)} ${T3(x)},${T3(y-r)}" fill="none" stroke="#9aaab4" stroke-width=".9"/>`;
  d+=`<rect x="${T3(x-8)}" y="${T3(y-20)}" width="16" height="20" rx="3" fill="#c8d4da" stroke="#7a8a92"/><rect x="${T3(x-6)}" y="${T3(y-18)}" width="5.5" height="18" fill="#7fb8c8"/><rect x="${T3(x+.5)}" y="${T3(y-18)}" width="5.5" height="18" fill="#7fb8c8"/><circle cx="${T3(x)}" cy="${T3(y-24)}" r="2" fill="#5ae07a"/>`;
  if(k==5)d+=`<line x1="${x}" y1="${y-r}" x2="${x}" y2="${y-r-50}" stroke="#6a7a82" stroke-width="2"/><path d="M${x-14},${y-r-40} Q${x},${y-r-26} ${x+14},${y-r-40}" fill="none" stroke="#6a7a82" stroke-width="2"/><circle cx="${x}" cy="${y-r-52}" r="3" fill="#e84a3a"/>`;
  items.push({y,s:d})});
 // solar panels and a snowcat
 items.push({y:330,s:[0,1,2].map(k=>`<polygon points="${820+k*34},330 ${850+k*34},330 ${858+k*34},312 ${828+k*34},312" fill="#2a4a7a" stroke="#9ab"/><line x1="${838+k*34}" y1="330" x2="${838+k*34}" y2="340" stroke="#7a8a92"/>`).join('')});
 items.push({y:520,s:`<rect x="640" y="496" width="70" height="22" rx="4" fill="#e8553e"/><rect x="664" y="482" width="34" height="16" rx="3" fill="#e8553e"/><rect x="668" y="485" width="26" height="9" fill="#7fb8c8"/><rect x="636" y="514" width="80" height="12" rx="6" fill="#3a3a3a"/>`});
 s+=sortDraw(items);
 s+=lab(20,40,'ten domes; every corridor runs on the ground',{s:13});
 return s}

/* ================= Your wagon ================= */
function wagonScene(){
 let s=`<defs><linearGradient id="w4roof" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4e8c8"/><stop offset="1" stop-color="#c8b488"/></linearGradient></defs><rect width="960" height="600" fill="#cfe2ea"/><rect y="500" width="960" height="100" fill="#8aa060"/><ellipse cx="480" cy="512" rx="300" ry="12" fill="#000" opacity=".16"/>`;
 const c='#b8402e',X0=210,X1=700,FL=400,WT=226,dx=70,dy=-34; // body from X0 to X1, floor, wall top, depth offset
 // the roof: a half-barrel running the length; its cross-section arch is drawn at both ends and on the ribs
 const R=92,arch=(x,y)=>{let p=[];for(let k=0;k<=16;k++){const th=Math.PI*k/16,t=.5-.5*Math.cos(th);p.push([x+dx*t,y+dy*t-R*Math.sin(th)])}return p};
 const back=arch(X0-10,WT+4),front=arch(X1+10,WT+4);
 // far eave line, roof skin (between the back arch and the front arch), ribs
 const pts=a=>a.map(p=>p.map(T3).join(',')).join(' ');
 s+=`<polygon points="${pts(back)}" fill="#d8c8a0" stroke="#7a5c3a" stroke-width="2"/><polygon points="${pts(back.slice(0,9))} ${pts(front.slice(0,9).reverse())}" fill="url(#w4roof)" stroke="#7a5c3a" stroke-width="2"/><polygon points="${pts(front)}" fill="#e8d8b0" stroke="#7a5c3a" stroke-width="2"/>`;
 // the roof's lower edge falls into shadow, its crown catches the light
 s+=`<polygon points="${back.slice(0,4).map(p=>p.map(T3).join(',')).join(' ')} ${front.slice(0,4).reverse().map(p=>p.map(T3).join(',')).join(' ')}" fill="#7a5c3a" opacity=".22"/>`;
 s+=`<polygon points="${back.slice(7,10).map(p=>p.map(T3).join(',')).join(' ')} ${front.slice(7,10).reverse().map(p=>p.map(T3).join(',')).join(' ')}" fill="#fff" opacity=".35"/>`;
 for(let k=1;k<7;k++){const x=X0-10+(X1-X0+20)*k/7;s+=`<polyline points="${arch(x,WT+4).slice(0,9).map(p=>p.map(T3).join(',')).join(' ')}" fill="none" stroke="#a8946a" stroke-width="2"/>`}
 // the far-side wheels, behind the body, shaded; each pair is joined by an axle
 const wheelF=(x,y,r)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="#2e2010" stroke-width="10"/><circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="#8a6a2a" stroke-width="5"/>`+Array.from({length:12},(_,k)=>`<line x1="${x}" y1="${y}" x2="${T3(x+(r-4)*Math.cos(k*.5236))}" y2="${T3(y+(r-4)*Math.sin(k*.5236))}" stroke="#6a5020" stroke-width="4"/>`).join('')+`<circle cx="${x}" cy="${y}" r="13" fill="#4a1a12"/>`;
 s+=wheelF(300+dx,438+dy,72)+wheelF(612+dx,438+dy,72)+[300,612].map(x=>`<line x1="${x}" y1="438" x2="${x+dx}" y2="${438+dy}" stroke="#3a2a1a" stroke-width="9"/>`).join('');
 // the body: side wall (now taller, rising into the roof's space) and the front end wall
 s+=`<polygon points="${X1},${FL} ${X1+dx},${FL+dy} ${X1+dx},${WT+dy} ${X1},${WT}" fill="${c}"/><polygon points="${X1},${FL} ${X1+dx},${FL+dy} ${X1+dx},${WT+dy} ${X1},${WT}" fill="#000" opacity=".22"/>`+`<g transform="matrix(1,${T3(dy/dx,3)},0,1,0,${T3(-dy/dx*X1,1)})">${win(X1+22,WT+40,26,34,true)}<rect x="${X1+19}" y="${WT+76}" width="32" height="6" fill="#8a5a3a"/></g>`+`<polygon points="${X1},${WT} ${X1+dx},${WT+dy} ${X1+dx},${WT+dy+8} ${X1},${WT+8}" fill="#e6b54a"/>`;
 s+=`<rect x="${X0}" y="${WT}" width="${X1-X0}" height="${FL-WT}" fill="${c}"/><rect x="${X0}" y="${WT}" width="${X1-X0}" height="10" fill="#e6b54a"/><rect x="${X0}" y="${FL-12}" width="${X1-X0}" height="12" fill="#7a2a1e"/>`;
 for(let k=1;k<12;k++)s+=`<line x1="${X0+k*(X1-X0)/12}" y1="${WT+10}" x2="${X0+k*(X1-X0)/12}" y2="${FL-12}" stroke="#000" stroke-opacity=".1"/>`;
 // the front of the roof overhangs the end wall: its arch edge, drawn last so it reads in front
 s+=`<polyline points="${front.map(p=>p.map(T3).join(',')).join(' ')}" fill="none" stroke="#7a5c3a" stroke-width="5"/><polyline points="${front.map(p=>p.map(T3).join(',')).join(' ')}" fill="none" stroke="#e6b54a" stroke-width="1.6"/>`;
 // painted scrolls, windows with shutters
 s+=`<path d="M${X0+24},${WT+60} q30,-24 60,0 q-30,24 -60,0" fill="#e6b54a" opacity=".85"/><path d="M${X1-120},${WT+60} q30,-24 60,0 q-30,24 -60,0" fill="#e6b54a" opacity=".85"/>`;
 [[X0+110,WT+40],[X1-150,WT+40]].forEach(([x,y])=>s+=`<rect x="${x-14}" y="${y}" width="12" height="60" fill="#3f6a4a"/><rect x="${x+50}" y="${y}" width="12" height="60" fill="#3f6a4a"/>`+win(x,y,48,60,true)+`<rect x="${x-4}" y="${y+62}" width="56" height="10" fill="#8a5a3a"/>`+[0,1,2,3].map(k=>`<circle cx="${x+6+k*12}" cy="${y+58}" r="6" fill="${['#e8553e','#f2c81e','#56a447','#e87ab0'][k]}"/>`).join(''));
 // the door, between the wheels, and its one step: hung from the sill on two irons, clear of the ground
 const DX=432,DW=58;s+=door(DX,FL-150,DW,138,'#8a3024',{arch:true,win:'#ffd98a',planks:3,nostep:true});
 s+=`<rect x="${DX-6}" y="${FL-12}" width="${DW+12}" height="6" fill="#5a3a22"/><line x1="${DX+4}" y1="${FL-6}" x2="${DX+4}" y2="${FL+34}" stroke="#3a3a3a" stroke-width="4"/><line x1="${DX+DW-4}" y1="${FL-6}" x2="${DX+DW-4}" y2="${FL+34}" stroke="#3a3a3a" stroke-width="4"/><rect x="${DX-4}" y="${FL+32}" width="${DW+8}" height="9" fill="#7a5c3a" stroke="#4a3018"/>`;
 // undercarriage, axles, wheels (rear big, front smaller), shafts
 s+=`<rect x="${X0+20}" y="${FL}" width="${X1-X0-40}" height="12" fill="#4a3018"/>`;
 const wheel=(x,y,r)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="#5a3a1a" stroke-width="10"/><circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="#e6b54a" stroke-width="5"/>`+Array.from({length:12},(_,k)=>`<line x1="${x}" y1="${y}" x2="${T3(x+(r-4)*Math.cos(k*.5236))}" y2="${T3(y+(r-4)*Math.sin(k*.5236))}" stroke="#c8902a" stroke-width="4"/>`).join('')+`<circle cx="${x}" cy="${y}" r="13" fill="#7a2a1e"/><circle cx="${x}" cy="${y}" r="5" fill="#e6b54a"/>`;
 s+=wheel(300,438,72)+wheel(612,438,72);
 // the front carriage: a crossbar under the end wall, and the two shafts pinned to it
 s+=`<polygon points="${X1-40},${FL+6} ${X1+dx-10},${FL+6+dy} ${X1+dx-10},${FL+16+dy} ${X1-40},${FL+16}" fill="#4a3018"/>`;
 s+=`<line x1="${X1+dx-24}" y1="${FL+12+dy}" x2="${X1+dx+150}" y2="${FL+56+dy}" stroke="#6a4c2a" stroke-width="7" stroke-linecap="round"/><circle cx="${X1+dx-22}" cy="${FL+12+dy}" r="4" fill="#3a3a3a"/>`;
 s+=`<line x1="${X1-26}" y1="${FL+12}" x2="${X1+150}" y2="${FL+56}" stroke="#7a5c3a" stroke-width="8" stroke-linecap="round"/><circle cx="${X1-24}" cy="${FL+12}" r="4.5" fill="#3a3a3a"/>`;
 // chimney through the roof, pots and a lantern
 s+=`<rect x="${X1-80}" y="${WT-110}" width="14" height="70" fill="#333"/><rect x="${X1-84}" y="${WT-116}" width="22" height="8" fill="#555"/><path d="M${X1-73},${WT-120} q-14,-18 4,-32 q14,-14 0,-30" fill="none" stroke="#bbb" stroke-width="5" opacity=".6"/>`;
 s+=`<line x1="${X0-6}" y1="${WT+30}" x2="${X0-6}" y2="${WT+70}" stroke="#555" stroke-width="2"/><path d="M${X0-26},${WT+70} h40 l-6,18 h-28 Z" fill="#6a6a6a"/><circle cx="${X0+4}" cy="${WT+110}" r="12" fill="#888"/><circle cx="${X0+16}" cy="${WT+136}" r="10" fill="#aaa"/>`;
 s+=lab(480,570,'one step, hung on irons: clear of the ground and the wheels',{s:13,a:'middle'});
 return s}

/* ================= Bird: the cliff ================= */
function puffin(x,y,s=1,f=1){const X=v=>T3(x+f*v*s),Y=v=>T3(y+v*s);return `<ellipse cx="${X(0)}" cy="${Y(-7)}" rx="${T3(4.5*s)}" ry="${T3(7*s)}" fill="#1a1a1a"/><ellipse cx="${X(1.2)}" cy="${Y(-6)}" rx="${T3(2.8*s)}" ry="${T3(5*s)}" fill="#f4f4f0"/><circle cx="${X(.5)}" cy="${Y(-15)}" r="${T3(3.6*s)}" fill="#1a1a1a"/><circle cx="${X(1.4)}" cy="${Y(-15.3)}" r="${T3(2.3*s)}" fill="#f4f4f0"/><path d="M${X(3.5)},${Y(-16.5)} l${T3(f*4*s)},${T3(1.6*s)} l${T3(-f*4*s)},${T3(1.8*s)} Z" fill="#e8702a"/><line x1="${X(-1)}" y1="${Y(0)}" x2="${X(-1.5)}" y2="${Y(1.5)}" stroke="#e8702a" stroke-width="${T3(1.4*s)}"/><line x1="${X(1)}" y1="${Y(0)}" x2="${X(1.5)}" y2="${Y(1.5)}" stroke="#e8702a" stroke-width="${T3(1.4*s)}"/>`}
function bonsai(x,y,s=1,f=1){ // a wind-bent little pine growing out of a crack: twisted trunk, flat cloud pads
 const X=v=>T3(x+f*v*s),Y=v=>T3(y+v*s);
 return `<path d="M${X(0)},${Y(0)} C${X(10)},${Y(-6)} ${X(2)},${Y(-18)} ${X(16)},${Y(-22)} S${X(30)},${Y(-20)} ${X(36)},${Y(-34)}" fill="none" stroke="#5a3a24" stroke-width="${T3(4*s)}" stroke-linecap="round"/><path d="M${X(16)},${Y(-22)} Q${X(8)},${Y(-30)} ${X(2)},${Y(-30)}" fill="none" stroke="#5a3a24" stroke-width="${T3(2.4*s)}"/>`+
  [[38,-37,14,5],[24,-27,10,4],[2,-32,9,4],[30,-46,9,4]].map(([a,b,rx,ry],k)=>`<ellipse cx="${X(a)}" cy="${Y(b)}" rx="${T3(rx*s)}" ry="${T3(ry*s)}" fill="${k%2?'#3f6a3a':'#4f7a42'}"/><ellipse cx="${X(a)}" cy="${Y(b-1.5)}" rx="${T3(rx*s*.7)}" ry="${T3(ry*s*.5)}" fill="#6a9a5a"/>`).join('')}
function birdScene(){
 let s=`<defs><linearGradient id="b4sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8ac0e0"/><stop offset="1" stop-color="#e8f0f0"/></linearGradient><linearGradient id="b4rock" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#c88a5a"/><stop offset="1" stop-color="#a06a44"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#b4sky)"/><rect y="500" width="960" height="100" fill="#3f7a9a"/>`+Array.from({length:12},(_,k)=>ripple(30+k*80,530+(k%3)*18,30)).join('');
 // the cliff, its grassy top, strata
 s+=`<path d="M80,600 L90,520 L70,400 L96,260 L80,140 L110,96 L860,90 L890,150 L870,300 L900,420 L880,520 L890,600 Z" fill="url(#b4rock)"/>`;
 for(let k=0;k<9;k++)s+=`<path d="M${80+k%2*10},${130+k*46} Q480,${120+k*48} ${880-k%2*10},${140+k*46}" fill="none" stroke="#8a5a3a" stroke-width="1.2" opacity=".5"/>`;
 s+=`<path d="M104,98 Q480,70 866,92 L862,104 Q480,86 110,110 Z" fill="#7a9a4a"/>`;
 // rooms at three levels; outside paths join neighbours; dashed lines are the passages inside
 const rooms=[[180,220],[340,210],[520,216],[690,224],[250,330],[430,320],[610,334],[330,440],[540,450]];
 const inside=[[0,4],[1,5],[2,5],[3,6],[4,7],[5,7],[5,8],[6,8]];
 inside.forEach(([a,b])=>{const[p,q]=[rooms[a],rooms[b]];s+=`<line x1="${p[0]+16}" y1="${p[1]-14}" x2="${q[0]+16}" y2="${q[1]-14}" stroke="#4a2a14" stroke-width="2" stroke-dasharray="6 5" opacity=".55"/>`});
 const paths=[[0,1],[1,2],[2,3],[4,5],[5,6],[7,8]];
 paths.forEach(([a,b])=>{const[p,q]=[rooms[a],rooms[b]];s+=`<path d="M${p[0]+34},${p[1]+4} Q${(p[0]+q[0])/2+16},${(p[1]+q[1])/2+12} ${q[0]-2},${q[1]+4}" fill="none" stroke="#8a5a3a" stroke-width="9"/><path d="M${p[0]+34},${p[1]+4} Q${(p[0]+q[0])/2+16},${(p[1]+q[1])/2+12} ${q[0]-2},${q[1]+4}" fill="none" stroke="#d8a878" stroke-width="5"/><path d="M${p[0]+34},${p[1]-14} Q${(p[0]+q[0])/2+16},${(p[1]+q[1])/2-6} ${q[0]-2},${q[1]-14}" fill="none" stroke="#6a4a2a" stroke-width="1.4"/>`;
  for(let k=1;k<6;k++){const t=k/6,x=(1-t)*(1-t)*(p[0]+34)+2*t*(1-t)*((p[0]+q[0])/2+16)+t*t*(q[0]-2),y=(1-t)*(1-t)*(p[1]+4)+2*t*(1-t)*((p[1]+q[1])/2+12)+t*t*(q[1]+4);s+=`<line x1="${T3(x)}" y1="${T3(y)}" x2="${T3(x)}" y2="${T3(y-18)}" stroke="#6a4a2a" stroke-width="1.4"/>`}});
 rooms.forEach(([x,y],i)=>{s+=`<path d="M${x-4},${y+4} V${y-22} A20,20 0 0 1 ${x+36},${y-22} V${y+4} Z" fill="#5a3420"/>`+(i%3==1?`<path d="M${x+1},${y+4} V${y-21} A15,15 0 0 1 ${x+31},${y-21} V${y+4} Z" fill="#2a160c"/><path d="M${x+1},${y-21} A15,15 0 0 1 ${x+31},${y-21} L${x+28},${y-10} Q${x+16},${y-18} ${x+4},${y-10} Z" fill="#d8a040"/>`:door(x+4,y-28,24,32,'#7a4a2a',{arch:true,planks:3,nostep:true}))+`<rect x="${x-10}" y="${y+4}" width="52" height="6" fill="#8a5a3a"/>`});
 // ladders up to the cliff top (from the top row), and one only down to the waterline
 [[196,100,196],[536,96,196],[706,96,204]].forEach(([x,y1,y2])=>s+=ladder(x+20,y1,y2,14,'#5a3a20'));
 s+=ladder(552,460,512,14,'#5a3a20')+`<rect x="520" y="506" width="80" height="8" fill="#8a6a44"/>`+[526,560,592].map(x=>`<rect x="${x}" y="514" width="5" height="20" fill="#5a4030"/>`).join('')+`<path d="M600,520 Q640,536 680,520 L672,512 L606,512 Z" fill="#c87a4a"/>`;
 // puffins on the ledges and the cliff top, burrows in the turf; bonsai pines in the cracks
 [[150,170],[118,350],[300,268],[470,180],[640,280],[820,330],[760,170],[240,420],[460,410],[700,440],[840,470],[160,520]].forEach(([x,y],k)=>{s+=`<path d="M${x-22},${y} L${x+24},${y} L${x+16},${y+7} L${x-14},${y+8} Z" fill="#9a643e"/><path d="M${x-22},${y} L${x+24},${y}" stroke="#d8a878" stroke-width="2"/>`;const n=1+k%3;for(let j=0;j<n;j++)s+=puffin(x-12+j*12,y,.9,(k+j)%2?1:-1);if(k%2)s+=`<ellipse cx="${x+30}" cy="${y-6}" rx="6" ry="4" fill="#3a2214"/>`});
  [[100,270,1,1],[860,250,1.1,-1],[460,270,.8,1],[760,400,1,-1],[120,470,.9,1],[300,380,.7,-1]].forEach(([x,y,sc,f])=>s+=bonsai(x,y,sc,f));
 s+=lab(560,40,'ladders to the top; one to the water',{s:13})+lab(560,58,'outside paths join neighbours; dashed = inside',{s:13})+lab(560,76,'puffins and pines dress the face',{s:13});
 return s}

/* the town cards (section 14) show these scenes, scaled down without labels, and the owner's notes */
/* ================= Bud's farm: Good Road's farms (owner, 10 Dec 2026) =================
   A hybrid: the farm buildings' shapes (from the game's first farm art: a gabled farmhouse with real
   windows, a gambrel barn with braced doors and a hay door) built in Good Road's way: salvaged,
   mismatched, patched boards with stuffing in the gaps, sod banked on the north end, the farmhouse
   under Good Road's thick seaweed thatch held by rope and stones, the barn's red boards faded and
   patched with grey salvage and its roof patched with tin and a tarp. Driftwood fences hung with net
   floats, an upturned boat as the root cellar's roof, beehives, apple trees, the kitchen bed and fields. */
function patchedWall(x,y,w,h,pal,seed){let s='';for(let k=0;k<w/10;k++){const bx=x+k*10,c=pal[Math.floor(R4(k,seed)*pal.length)];
 s+=`<rect x="${T3(bx)}" y="${T3(y-h+R4(k,seed+1)*3)}" width="10" height="${T3(h-R4(k,seed+1)*3)}" fill="${c}" stroke="#4a4038" stroke-width=".5"/>`;
 if(R4(k,seed+2)<.18)s+=`<path d="M${bx+9},${T3(y-h*.55)} q3,-4 1,-8 q3,2 2,8" fill="#d8c8a0"/>`}return s}
function farmWin(x,y,w,h){return `<rect x="${x-4}" y="${y}" width="5" height="${h}" fill="#5a7a5a"/><rect x="${x+w-1}" y="${y}" width="5" height="${h}" fill="#5a7a5a"/>`+
 `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#e8c878" stroke="#efe6d2" stroke-width="3"/><line x1="${x+w/2}" y1="${y}" x2="${x+w/2}" y2="${y+h}" stroke="#efe6d2" stroke-width="2"/><line x1="${x}" y1="${y+h/2}" x2="${x+w}" y2="${y+h/2}" stroke="#efe6d2" stroke-width="2"/>`}
function budsFarmScene(){
 let s=`<defs><linearGradient id="g4fsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9aa8b0"/><stop offset="1" stop-color="#dfe2da"/></linearGradient></defs>`;
 s+=`<rect width="960" height="600" fill="url(#g4fsky)"/><path d="M0,292 Q240,270 520,290 T960,282 L960,320 L0,320 Z" fill="#7a8478"/><rect y="300" width="960" height="22" fill="#4a6a7a"/>`;
 s+=`<rect y="318" width="960" height="282" fill="#6f8a52"/>`;
 // fields: worked rows running back
 s+=`<path d="M560,330 L960,330 L960,420 L620,420 Z" fill="#6a4e32"/>`+Array.from({length:8},(_,k)=>`<line x1="${T3(570+k*8)}" y1="${330+k*11}" x2="960" y2="${330+k*11}" stroke="#4a3422" stroke-width="2"/>`).join('');
 // the barn: a gambrel, faded red boards patched with grey salvage
 const bx=520,by=470,bw=250,bh=120;
 s+=patchedWall(bx,by,bw,bh,['#8a3a2a','#9a4632','#7a3426','#8a3a2a','#a0503a','#93402e','#7a7a72','#9a8a78'],11);
 const gb=`${bx-10},${by-bh} ${bx+38},${by-bh-70} ${bx+bw/2},${by-bh-104} ${bx+bw-38},${by-bh-70} ${bx+bw+10},${by-bh}`;
 s+=`<polygon points="${gb}" fill="#5a5450" stroke="#2e2a28" stroke-width="3"/>`;
 s+=[[bx+30,by-bh-56,46,30,'#9aa0a4'],[bx+150,by-bh-90,40,26,'#a8a0a0'],[bx+180,by-bh-40,50,26,'#8a7064']].map(([x,y,w,h,c])=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}" transform="rotate(-6 ${x} ${y})"/>`+Array.from({length:4},(_,k)=>`<line x1="${x+k*w/4+4}" y1="${y}" x2="${x+k*w/4+4}" y2="${y+h}" stroke="#6a7074" transform="rotate(-6 ${x} ${y})"/>`).join('')).join('');// tin patches
 s+=`<rect x="${bx+60}" y="${by-bh-80}" width="40" height="28" fill="#3a6a8a" opacity=".9" transform="rotate(8 ${bx+60} ${by-bh-80})"/>`;// a tarp
 s+=`<rect x="${bx+bw/2-24}" y="${by-bh-56}" width="48" height="44" fill="#5a2a20" stroke="#efe6d2" stroke-width="3"/><path d="M${bx+bw/2-20},${by-bh-14} q20,-14 40,0 Z" fill="#d8b860"/>`;// the hay door, hay showing
 s+=`<rect x="${bx+bw/2-56}" y="${by-96}" width="112" height="96" fill="#6e2c20" stroke="#efe6d2" stroke-width="3"/><line x1="${bx+bw/2}" y1="${by-96}" x2="${bx+bw/2}" y2="${by}" stroke="#efe6d2" stroke-width="3"/>`+
  [[bx+bw/2-56,bx+bw/2],[bx+bw/2,bx+bw/2+56]].map(([a,b])=>`<line x1="${a}" y1="${by-96}" x2="${b}" y2="${by}" stroke="#efe6d2" stroke-width="3"/><line x1="${a}" y1="${by}" x2="${b}" y2="${by-96}" stroke="#efe6d2" stroke-width="3"/>`).join('');
 s+=`<path d="M${bx+bw+8},${by} Q${bx+bw+4},${by-bh*.45} ${bx+bw-6},${by-bh*.5} L${bx+bw-6},${by} Z" fill="#6a7a4a"/>`;// sod on the north end
 // the farmhouse: the farm's gable and real windows, in Good Road's boards and seaweed thatch
 const hx=150,hy=490,hw=240,hh=130;
 s+=patchedWall(hx,hy,hw,hh,['#c9b48a','#b8a47c','#a8946c','#9a8a78','#8a8a80','#cfc0a0','#7a8a90'],5);
 s+=farmWin(hx+26,hy-hh+34,44,50)+farmWin(hx+hw-70,hy-hh+34,44,50);
 s+=seaWin(hx+hw/2+46,hy-hh+50,9,3,'#4a4a44');// one salvaged porthole
 s+=`<rect x="${hx+hw/2-22}" y="${hy-84}" width="44" height="84" fill="#5a4a3a" transform="rotate(1.5 ${hx+hw/2} ${hy})"/><circle cx="${hx+hw/2+14}" cy="${hy-42}" r="2.5" fill="#c8a04a"/>`;
 // the porch: driftwood posts under a plank roof
 s+=`<rect x="${hx+40}" y="${hy-96}" width="${hw-80}" height="8" fill="#8a7a64"/>`+[hx+44,hx+hw/2-34,hx+hw/2+30,hx+hw-48].map((x,k)=>`<path d="M${x},${hy} q${k%2?3:-3},-48 0,-88" stroke="#a89a82" stroke-width="6" fill="none"/>`).join('');
 s+=`<path d="M${hx-8},${hy} Q${hx-4},${hy-hh*.4} ${hx+10},${hy-hh*.5} L${hx+10},${hy} Z" fill="#6a7a4a"/>`;
 // the roof: Good Road's thick seaweed thatch, steep and big, sagging a little, rope and stones
 const rt=hy-hh,rh=150,sag=12;
 s+=`<path d="M${hx-22},${rt+8} Q${hx-20},${rt-rh*.45} ${hx+hw*.25},${rt-rh*.95} Q${hx+hw*.5},${rt-rh+sag} ${hx+hw*.75},${rt-rh*.95} Q${hx+hw+20},${rt-rh*.45} ${hx+hw+22},${rt+8} Q${hx+hw*.5},${rt+18} ${hx-22},${rt+8} Z" fill="#5a5048"/>`;
 for(let k=0;k<16;k++)s+=`<path d="M${T3(hx-16+k*(hw+32)/16)},${rt+8} q${T3(R4(k,21)*6-3)},-16 ${T3(R4(k,22)*8-4)},-36" fill="none" stroke="#3e3630" stroke-width="2" opacity=".6"/>`;
 s+=`<path d="M${hx-8},${rt-rh*.2} Q${hx+hw*.5},${rt-rh*.62+sag*.6} ${hx+hw+8},${rt-rh*.2}" fill="none" stroke="#c8b89a" stroke-width="2"/>`+[hx+4,hx+hw-12].map(rx=>`<circle cx="${rx}" cy="${rt-rh*.12}" r="7" fill="#8a8a8a"/>`).join('');
 s+=`<rect x="${hx+hw*.62}" y="${rt-rh*1.05}" width="16" height="${rh*.42}" fill="#8c877c"/><rect x="${hx+hw*.6}" y="${rt-rh*1.08}" width="22" height="6" fill="#9a9aa0"/><path d="M${hx+hw*.66},${rt-rh*1.12} q-10,-14 4,-26 q12,-12 -2,-26" fill="none" stroke="#bbb" stroke-width="4" opacity=".5"/>`;
 // the root cellar under an upturned boat, sod at its ends
 s+=`<path d="M40,560 Q90,512 140,560 Z" fill="#8a4a3a" stroke="#4a2a1a" stroke-width="2"/><rect x="80" y="540" width="20" height="20" fill="#3a3030"/><path d="M34,562 q6,-14 14,-10 L48,562 Z M132,562 q6,-14 14,-6 L146,562 Z" fill="#6a7a4a"/>`;
 // driftwood fence with net floats
 s+=Array.from({length:10},(_,k)=>`<path d="M${420+k*14},${592} q${k%2?2:-2},-18 0,-34" stroke="#b0a48c" stroke-width="5" fill="none"/>`).join('')+`<line x1="414" y1="568" x2="560" y2="566" stroke="#b0a48c" stroke-width="4"/>`+[440,480,520].map(x=>`<circle cx="${x}" cy="572" r="5" fill="${x==480?'#d9534f':'#e8e0c8'}"/>`).join('');
 // beehives, one patched; apple trees; the kitchen bed; a rain barrel; the chopping block
 s+=[[800,520],[836,524],[872,520]].map(([x,y],k)=>`<rect x="${x}" y="${y-36}" width="26" height="36" fill="${k==1?'#d8d4c8':'#f0ece0'}" stroke="#9a968a"/><rect x="${x-3}" y="${y-40}" width="32" height="6" fill="#8a8a86"/>`+(k==1?`<rect x="${x+4}" y="${y-30}" width="12" height="10" fill="#9a8a78"/>`:'')).join('');
 s+=[[440,400],[880,380]].map(([x,y])=>`<rect x="${x-4}" y="${y}" width="8" height="40" fill="#5a4030"/>`+[[0,-20,34],[-26,-4,24],[26,-4,24],[0,6,26]].map(([dx,dy,r])=>`<circle cx="${x+dx}" cy="${y+dy}" r="${r}" fill="#5e8a3e"/>`).join('')+Array.from({length:7},(_,k)=>`<circle cx="${T3(x-24+R4(k,x)*48)}" cy="${T3(y-30+R4(k,y)*40)}" r="3.5" fill="#c43a2a"/>`).join('')).join('');
 s+=`<rect x="190" y="520" width="190" height="34" fill="#5a4030"/>`+Array.from({length:14},(_,k)=>`<circle cx="${200+k*13}" cy="${526+(k%2)*10}" r="5" fill="${['#e8c13a','#8f6fd8','#f2d03a','#6a6ad0'][k%4]}"/>`).join('');
 s+=`<rect x="404" y="480" width="22" height="30" rx="4" fill="#6a5034"/><ellipse cx="415" cy="480" rx="11" ry="3" fill="#3a5a6a"/>`;
 s+=`<rect x="460" y="500" width="26" height="16" fill="#8a6a46"/><line x1="472" y1="500" x2="486" y2="476" stroke="#7a5a3a" stroke-width="3"/><path d="M482,476 l10,-2 l-2,8 Z" fill="#8a8a90"/>`;
 s+=person(700,560,.9,'#6a7a4a')+person(300,580,.9,'#c8503a');
 s+=`<text x="20" y="34" font-size="15" font-family="system-ui" fill="#2a2620">Good Road's farms: farm shapes, Good Road's salvage, patches and seaweed thatch</text>`;
 return s}

const T4S={farm:budsFarmScene,capital:capitalCity,coldspot:coldspotPetra,goodroad:goodRoadScene,crystal:crystalScene,acorn:acornScene,domes:domesScene,wagon:wagonScene,cliff:birdScene};
Object.entries(T4S).forEach(([k,f])=>TD3[k]=()=>`<svg x="0" y="0" width="240" height="150" viewBox="0 0 960 600">${f().replace(/<text[^>]*>[^<]*<\/text>/g,'').replace(/<line [^>]*opacity=".7"\/><circle [^>]*r="2"[^>]*\/>/g,'')}</svg>`);
Object.assign(TOWNS3,{
 capital:{style:'an old European city: concentric walls climbing to a castle; tall houses with elaborate gables packed tight; squares everywhere with market stalls under the arcades and flats above; a museum and a university as grand as cathedrals (no cross plan, no religious signs); little parks and alleys. Every kind of shop is open at any hour, though no single shop is',mat:'limestone, plaster in many colours, slate and copper roofs',set:true},
 coldspot:{style:'one colossal front carved into the ice over generations, like Al-Khazneh at Petra: columns and gables wound with a tree of life (twining bark, leaf capitals, roots at the great doors, a crown of leaves), darker where cut deeper; windows still to place; a ragged round blast hole two thirds up the middle, where the old gateway (a broken ring to repair for fast travel) stood; stairs at the back of the hall, dark until lit, behind the homes and shared rooms along the face',mat:'glacial ice, carved',set:true},
 goodroad:{style:'an old fishing village, cheap, run-down and not built to code, but very well insulated: sagging seaweed-thatch roofs, patched boards, stuffed walls, sod banked on the north side; net sheds and a broken pier',mat:'salvaged boards, seaweed thatch, sod, tin',set:true},
 crystal:{style:'bright Norwegian colours on A-frame houses in a row along a stone flood wall: steep roofs to the ground, glazed gable ends, white trim',mat:'painted wood, shingle roofs, stone',set:true},
 acorn:{style:'redwood-sized trees with spiral staircases rising through a hatch onto a railed platform that rings the trunk, with the canopy houses standing on it; homes in the great buttress roots below, their doors against the trunk',mat:'living wood, round doors',set:true},
 domes:{style:'about ten geodesic domes of different sizes, joined by corridors on the ground',mat:'white panels, glass',set:true},
 wagon:{style:'a bow-top wagon that travels with you: tall painted walls, a curved roof with ribs, one step hung from the door (clear of the ground and the wheels), a chimney pipe, pots hanging off the back',mat:'painted wood, canvas',set:true},
 cliff:{style:'rooms cut into a sea cliff: ladders to the top, only one down to the waterline; paths along the outside join neighbouring rooms and the rooms join up inside; puffins on little ledges and wind-bent pines in the cracks dress the face',mat:'sandstone',set:true}});
