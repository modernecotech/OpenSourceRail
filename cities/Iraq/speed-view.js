const el = id => document.getElementById(id);
const data = JSON.parse(el('study').textContent);
const {corner, trial, stage} = data;
const {fast,slow} = corner;
const number = (value,places=0) => value.toLocaleString('en-US',{minimumFractionDigits:places,maximumFractionDigits:places});
const cash = (m,d=1) => '$'+number(m,d)+'m';
const put = (id,value) => { el(id).textContent=value; };
const node = (name,text) => {
  const element=document.createElement(name);
  if(text!==undefined) element.textContent=text;
  return element;
};
function list(id,items){
  el(id).replaceChildren(...items.map(([label,value])=>{
    const box=node('div');
    box.append(node('dt',label),node('dd',value));
    return box;
  }));
}
function shape(svg,tag,properties,label){
  const p=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for (const [key,value] of Object.entries(properties)) p.setAttribute(key,value);
  if(label!==undefined) p.textContent=label;
  svg.append(p);
}
const ink='#103045', green='#00685e', warm='#9a4616';
function label(svg,x,y,text,align='middle',size=17){
  shape(svg,'text',{x,y,'font-size':size,'font-weight':600,fill:ink,'text-anchor':align},text);
}
function bend(which){
  const leg=corner[which], bill=leg.beam_screen;
  const svg=el('map'), x=310, y=45;
  const angle=corner.turn_degrees*Math.PI/360;
  const toCorner=corner.stop_to_intersection_m-corner.track_spacing_m*Math.tan(angle)/2;
  const scale=268/(toCorner*Math.cos(angle));
  const left=x-268,right=x+268,end=y+268*Math.tan(angle);
  svg.replaceChildren();
  shape(svg,'path',{d:'M '+left+' '+end+' L '+x+' '+y+' '+right+' '+end,
        fill:'none',stroke:'#718886','stroke-dasharray':'6 5','stroke-width':1.5});
  label(svg,x,30,'Street corner');
  for (const key of [which==='fast'?'slow':'fast',which]){
    const r=scale*corner[key].radius_m, dx=r*Math.sin(angle), ty=y+dx*Math.tan(angle);
    const colour=key==='fast'?warm:green, selected=key===which;
    const path=['M',left,end,'L',x-dx,ty,'A',r,r,0,0,1,x+dx,ty,'L',right,end].join(' ');
    shape(svg,'path',{d:path,stroke:colour,'stroke-width':selected?5:2.5,
      opacity:selected?1:.7,fill:'none','stroke-linecap':'round'});
    if(selected){
      for (const cx of [x-dx,x+dx]) shape(svg,'circle',{cx,cy:ty,r:6,fill:colour,stroke:'white','stroke-width':2});
    }
    el(key).setAttribute('aria-pressed',String(selected));
  }
  for(const cx of [left,right]) shape(svg,'circle',{cx,cy:end,r:8,fill:'white',stroke:ink,'stroke-width':4});
  label(svg,left,193,'A');label(svg,right,193,'B');
  label(svg,x,166,number(leg.radius_m)+' m radius','middle',22);
  label(svg,x,192,number(leg.distance_m,1)+' m between stops');
  shape(svg,'path',{d:'M 25 215 v 8 h '+100*scale+' v -8',stroke:ink,'stroke-width':2,fill:'none'});
  label(svg,36+100*scale,228,'100 m','start',15);
  list('geometry',[
    ['Running time',number(leg.motion_s,2)+' s'],['Curved girders',bill.curved_girders],
    ['All spans', bill.bays],['Curving premium','$'+number(bill.curved_increment_usd)],
    ['Supports',bill.supports],['Section cost',cash(bill.direct_section_usd_m,3)]
  ]);
}
for(const key of ['fast','slow']){
  put(key,number(corner[key].cap_kmh,1)+' km/h');
  el(key).onclick=()=>bend(key);
}
put('setup','Two stops sit '+corner.stop_to_intersection_m+' m either side of a '+corner.turn_degrees+'° turn. The train stops at both stations. With no banking, a lower speed allows a smaller radius. Both designs use the same stations and casting yard.');
put('saving','The extra '+number(corner.delay_s,1)+' seconds bring the route '+number(corner.land_difference_m,1)+' m closer to the corner. The premium for curved girders halves. Longer straight approaches absorb part of that saving. Across the section, the bill falls by $'+number(corner.section_difference_usd_m*1e6)+' ('+number(corner.section_fraction*100,1)+'%). To halve this bill, the wider route would also have to incur at least '+cash(corner.avoidable_work_to_halve_usd_m,2)+' of work the tighter one avoids.');
const {proposed,at_design_speed:wider}=data.pieces;
put('site','On the proposed T03 route near km '+number(data.turn.vertex_chainage_m/1000,3)+', the outer arc at '+number(proposed.limit_kmh,1)+' km/h is '+number(proposed.outside_arc_m,2)+' m and fits a single span. To take the turn at '+number(wider.limit_kmh)+' km/h, it would have to extend to '+number(wider.outside_arc_m,2)+' m, requiring two spans. Check neighbouring turns and supports before claiming a saving.');
bend('slow');

const slider=el('speed'), last=trial.length-1, top=trial[last];
slider.min=0;slider.max=last;slider.step=1;
put('service','This engineering example uses '+number(data.opening.km,2)+' km of survey sections on M09 and T03 at '+data.peak+'-second intervals. The investment covers all three complete routes. Trains accelerate once per leg and slow for bends. Choose any of the '+trial.length+' tested ceilings. The concrete order stays the same.');
const grid=trial.map(row=>row.grid_gwh), low=Math.floor(Math.min(...grid)), high=Math.ceil(Math.max(...grid));
function show(index){
  const r=trial[index], svg=el('chart');
  slider.value=index;
  put('cap',r.cap_kmh+' km/h');
  slider.setAttribute('aria-valuetext',el('cap').textContent);
  for(const b of el('quick').children) b.setAttribute('aria-pressed',String(+b.value===index));
  list('operation',[
    ['M09 one way',number(r.m09_seconds/60,2)+' min'],['T03 one way',number(r.t03_seconds/60,2)+' min'],
    ['Trains with spares',r.fleet],['Charging faces',r.charging_faces],
    ['Grid each year',number(r.grid_gwh,2)+' GWh'],['Peak recovery¹',number(r.min_peak_margin_s,1)+' s']
  ]);
  put('note','¹ Shortest spare time per round trip. Battery life assumes '+r.pack_years+' years'+(r.needs_rotation?' with rotation between lines.':' per pack.')+(r.charging_screen?' Verify in summer heat.':' This trial fails the reduced charging test.'));
  const x=i=>40+i*488/last, y=value=>163-(value-low)*118/(high-low);
  svg.replaceChildren();
  label(svg,40,21,'Annual grid imports (GWh)','start',16);
  for(const v of [low,(low+high)/2,high]){
    shape(svg,'path',{d:'M40 '+y(v)+' h488',stroke:'#ccdbda'});
    label(svg,32,y(v)+5,String(v),'end',15);
  }
  for(const i of [0,Math.floor(last/3),Math.floor(last*2/3),last]){
    label(svg,x(i),189,trial[i].cap_kmh+'','middle',15);
  }
  label(svg,275,203,'km/h','middle',14);
  shape(svg,'path',{d:'M '+grid.map((v,i)=>x(i)+' '+y(v)).join(' L '),fill:'none',stroke:green,'stroke-width':2.5});
  shape(svg,'path',{d:'M'+x(index)+' 164 V'+y(grid[index]),stroke:warm,'stroke-width':2,'stroke-dasharray':'4 3'});
  grid.forEach((v,i)=>shape(svg,'circle',{cx:x(i),cy:y(v),r:i===index?7:3.5,stroke:'white',fill:i===index?warm:green}));
}
for(const cap of [...new Set([trial[0].cap_kmh,data.life,data.build,top.cap_kmh])]){
  const at=trial.findIndex(r=>r.cap_kmh===cap);
  const btn=node('button',cap+' km/h');
  btn.type='button';btn.value=at;btn.onclick=()=>show(at);el('quick').append(btn);
}
slider.oninput=()=>show(+slider.value);
show(last);
put('test','Among these trials, '+data.build+' km/h gives the lowest installed cost. At '+data.life+' km/h the '+data.years+'-year present cost is lowest at a '+number(100*data.discount)+'% real discount rate. At the '+top.cap_kmh+' km/h design ceiling, keeping all spare time at the terminals leaves as little as '+number(data.berth.free,1)+' seconds for moves needing at least '+number(data.berth.clear,1)+'. Test '+data.trialStop.M09.dwell_s+' seconds at intermediate stops and verify crossings, charging and braking before relying on the timetable.');
put('scope',number(stage.km,1)+' km, '+stage.stations+' stations and '+stage.trains+' trains. A single estimate in '+data.year+' US dollars covers the whole order. The shorter opening overlaps this network. Count those sections once.');
const works=Object.entries(stage.works_usd_m);
for(const [name,cost] of works){
  const row=node('div'), bar=node('div'), fill=node('i');
  row.className='item';bar.className='bar';
  fill.style.width=100*cost/Math.max(...works.map(v=>v[1]))+'%';
  bar.append(fill);row.append(node('span',name),bar,node('strong',cash(cost)));
  el('works').append(row);
}
put('total',cash(stage.installed_usd_m)+' installed · '+cash(stage.usd_m_per_km,2)+' per route km');
put('cash','With formation costs, finance and opening liquidity, Stage 1 needs '+cash(stage.uses_usd_m)+' through opening. Over 35 years it would spend '+cash(Object.values(stage.concession_usd_m).reduce((a,b)=>a+b,0))+' in nominal dollars on works, fees, operations, renewals, handback and interest. Loan repayments of principal are excluded to avoid counting the same purchase twice.');
el('source').append('M09 and T03 route ',node('code',data.opening.candidate),node('br'),'Evaluation ',node('code',data.opening.evaluation));
