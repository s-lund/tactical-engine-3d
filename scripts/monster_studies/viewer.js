import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const $ = id=>document.getElementById(id);
const read = path=>fetch(path).then(r=>r.json());
const [catalog, notes] = await Promise.all([read('/catalog.json'),read('/notes.json')]);
const params=new URLSearchParams(location.search), animals=catalog.filter(r=>r.animal);
const focus=animals.length>0&&params.get('group')==='animals';
const list=focus?animals:catalog;
document.querySelector('nav').classList.toggle('animals',focus);
const faces = ['S','SW','W','NW','N','NE','E','SE'];
const clipNames = {idle:'Idle',walk:'Walk',attack:'Attack',attack_2:'Attack 2',defend:'Defend',hit:'Hit',down:'Fall',rise:'Rise'};
const pi = Math.PI, step = pi/4, num = n=>String(n).padStart(2,'0');
const stage=$('stage'), status=$('status'), sprite=$('sprite');
const renderer=new T.WebGLRenderer({canvas:$('gl'),antialias:true,alpha:true});
renderer.setPixelRatio(Math.min(2,devicePixelRatio));
renderer.setClearColor(0,0);
renderer.toneMapping=T.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.28;
renderer.autoClear=false;
const loader=new GLTFLoader(), camera=new T.OrthographicCamera(-1,1,1,-1,.1,100);
const scene=new T.Scene(), sky=new T.HemisphereLight(0xfff9f1,0x948780,1.14);
const key=new T.DirectionalLight(0xffecd4,2.52), rim=new T.DirectionalLight(0xd1e8ff,3.0);
const generator=new T.PMREMGenerator(renderer), room=new RoomEnvironment();
scene.environment=generator.fromScene(room,.05).texture;
room.dispose();generator.dispose();
scene.environmentIntensity=.43;
scene.add(key,rim,sky);
const clayMaterial=new T.MeshStandardMaterial({color:0xbcae9c,roughness:.74,side:T.DoubleSide});
let index=0, preferred=Number(params.get('pass'))||3, original=false;
let items=[],ticket=0,dirty=true,refit=true,playing=false,clay=false,dusk=false;
let yaw=step,pitch=.41,zoom=1,panX=0,panY=0,drag,phase=0,clip='idle',duration=1;
let imageID='',last=performance.now(),fit;
const press=(el,on)=>el.setAttribute('aria-pressed',String(on));
const invalidate=()=>{dirty=true;refit=true};
const active=()=>list[index];
const direction=()=>((Math.round(yaw/step)%8)+8)%8;
const entry=()=>list.findIndex(x=>x.kind===location.hash.slice(1));
const sizes=()=>[stage.clientWidth/3,stage.clientHeight];

function reset(){
  const k=active().kind;
  yaw=({familiar_owl:30,draconic_spirit:33,hydra:35,scavenger_dog_brindle:26,scavenger_dog_lean:25,wild_shape_black_bear:31}[k]||45)*pi/180;
  pitch=({rat_swarm:.58,otherworldly_steed:.32,giant_spider_natural:.53,giant_sea_serpent:.32,scavenger_dog_brindle:.48,scavenger_dog_lean:.39,wild_shape_black_bear:.51}[k]||.41);
  zoom=1;panX=panY=0;invalidate();
}
function choose(n){
  const k=list[(n+list.length)%list.length].kind;
  if(location.hash!=='#'+k) location.hash=k;
}
const thumbs=list.map((r,i)=>{
  const b=document.createElement('button'), slot=document.createElement('img'), s=document.createElement('span');
  b.title=r.title; b.setAttribute('aria-label',r.title);b.onclick=()=>choose(i);
  slot.alt='';slot.src=r.base+'thumb.webp';
  slot.style.cssText='width:800%;max-width:none;object-fit:fill;position:absolute;left:-100%;top:0';
  const cut=document.createElement('div');
  cut.style.cssText='position:relative;overflow:hidden;margin:auto;max-width:100%;height:min(100%, '+(5.5/r.thumb)+'vw);aspect-ratio:'+r.thumb;
  cut.append(slot);s.textContent=focus?r.title:num(i+1);b.append(cut,s);document.querySelector('nav').append(b);
  b.onmouseenter=()=>$('label').textContent=num(i+1)+'   /   '+r.title;
  b.onmouseleave=label;
  return b;
});
function label(){$('label').textContent=active().height.toFixed(2)+' m   ·   '+active().tris.toLocaleString('en-US')+' original triangles'}
const dirButtons=faces.map((face,i)=>{
  const b=document.createElement('button');b.textContent=face;
  b.onclick=()=>{yaw=i*step;invalidate()};
  document.querySelector('.directions').append(b);return b;
});

function free(m){
  m.mixer.stopAllAction();m.mixer.uncacheRoot(m.root);
  m.root.traverse(o=>{
    if(!o.isMesh)return;
    o.skeleton?.dispose();o.geometry.dispose();
    for(const t of Object.values(o.material))if(t?.isTexture){t.dispose();t.image?.close?.()}
    o.material.dispose();
  });
}

async function load(url){
  const g=await loader.loadAsync(url);
  const root=g.scene, mixer=new T.AnimationMixer(root);
  let triangles=0;
  root.traverse(o=>{
    if(!o.isMesh)return;
    o.frustumCulled=false;
    triangles+=(o.geometry.index?.count??o.geometry.attributes.position.count)/3;
  });
  return {root,mixer,triangles,actions:Object.fromEntries(g.animations.map(c=>[c.name,mixer.clipAction(c)]))};
}

function playback(enabled){
  playing=enabled;
  $('play').textContent=playing?'Ⅱ':'▶';last=performance.now();dirty=true;
}
function pose(name,p=0){
  clip=name;phase=p;duration=active().clips[name].seconds;$('move').value=name;
  $('move').title=active().clips[name].title;
  for(const m of items){
    m.mixer.stopAllAction();
    const a=m.actions[name].reset().setLoop(T.LoopOnce,1);
    a.clampWhenFinished=true;a.play();a.paused=true;
  }
  invalidate();
}

async function show(i){
  const token=++ticket;
  stage.dataset.ready='';
  status.hidden=false;status.textContent='Loading '+list[i].title+'…';
  const r=list[i],keep=items.length&&i===index;
  const pass=preferred===1?1:preferred===3&&r.animal?3:2;
  const previous=pass===3&&!original, before=previous?'pass2':'before';
  const old=items;
  const wanted=keep?clip:'idle', position=keep?phase:0, run=playing;
  playback(false);
  try{
    const pair=await Promise.all([load(r.base+before+'.glb'),load(r.base+'pass'+pass+'.glb')]);
    if(token!==ticket){pair.forEach(free);return}
    old.forEach(free);items=pair;index=i;
    if(!keep)reset();
    for(const n of [1,2,3])press($('pass'+n),pass===n);
    $('pass3').hidden=!r.animal;
    $('before').textContent=previous?'02 Finish':'Original model';
    $('swap').hidden=pass!==3;
    $('swap').textContent=previous?'Show original':'Show finish';
    $('group').hidden=!animals.length;
    $('group').textContent=focus?'View all '+catalog.length:'Animal studies ('+animals.length+')';
    $('group').href=(focus?'/':'/?group=animals')+'#'+(r.animal?r:animals[0]||r).kind;
    $('title').textContent=r.title;document.title=r.title+' · Monster studies';
    $('count').textContent=num(i+1)+'   /   '+list.length;
    $('revision').textContent=['','Revised shape','Revised model','03 New sculpt'][pass];
    ['source','export'].forEach((id,j)=>{
      const name=j?'pass'+pass:before;
      $(id).href=r.base+name+'.glb';$(id).download=r.kind+'_'+name+'.glb';
      $(id).textContent=pair[j].triangles.toLocaleString('en-US')+' tris  ·  GLB ↓';
    });
    const text=notes[r.kind];
    $('issue').textContent=text[previous?4:0];$('change').textContent=text[pass===3?5:pass];$('gap').textContent=text[pass===3?6:3];
    thumbs.forEach((b,j)=>press(b,j===i));
    $('move').replaceChildren(...Object.entries(r.clips).map(([id,c])=>{
      const option=new Option(clipNames[id]||c.title,id);option.title=c.title;return option;
    }));
    label();pose(wanted,position);playback(run);
    draw();status.hidden=true;
    if(sprite.dataset.loaded===imageID)stage.dataset.ready=r.kind;
  }catch(e){status.textContent='Could not load '+r.title+'. Check the model files.';console.error(e)}
}

// Render the actual source frame without relighting it. Only remove the black void
// for display. The PNG link always opens the untouched source, including its backdrop.
async function reference(){
  const r=active(), dir=direction();
  const match=({walk:'idle',attack_2:'attack',down:'downed',rise:'downed'})[clip]||clip;
  const name=r.poses[match]?match:'idle', url=r.poses[name][dir];
  dirButtons.forEach((b,i)=>press(b,i===dir));
  if(imageID===url)return;
  imageID=url;sprite.hidden=true;stage.dataset.ready='';
  $('png').href=url;$('png').textContent=faces[dir]+'  ·  '+name+'  ·  PNG ↗';
  const img=new Image();img.src=url;
  try{await img.decode()}catch{if(url===imageID){status.textContent='Missing sprite frame';status.hidden=false}return}
  if(url!==imageID)return;
  const c=document.createElement('canvas'), w=c.width=img.width,h=c.height=img.height;
  const ctx=c.getContext('2d',{willReadFrequently:true});ctx.drawImage(img,0,0);
  const pixels=ctx.getImageData(0,0,w,h), d=pixels.data;
  let l=w,t=h,right=0,bottom=0;
  // Flood from the four borders. Pure black fur and facial features are opaque.
  const queue=new Int32Array(w*h), dim=r.kind==='wild_shape_black_bear'?3:9;
  let head=0,end=0;
  function visit(j){
    const i=4*j;
    if(d[i+3]&&Math.max(d[i],d[i+1],d[i+2])<=dim){queue[end++]=j;d[i+3]=0}
  }
  for(let x=0;x<w;x++){visit(x);visit(w*(h-1)+x)}
  for(let y=0;y<h;y++){visit(w*y);visit(w*y+w-1)}
  while(head<end){
    const j=queue[head++];
    if(j%w)visit(j-1);
    if(j%w!==w-1)visit(j+1);
    if(j>=w)visit(j-w);
    if(j<w*(h-1))visit(j+w);
  }
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const i=4*(y*w+x),v=Math.max(d[i],d[i+1],d[i+2]);
    if(v>18){l=Math.min(l,x);right=Math.max(right,x);t=Math.min(t,y);bottom=Math.max(bottom,y)}
  }
  ctx.putImageData(pixels,0,0);
  sprite.width=right-l+7;sprite.height=bottom-t+7;
  sprite.getContext('2d').drawImage(c,3-l,3-t);
  sprite.hidden=false;sprite.dataset.loaded=url;
  stage.dataset.ready=r.kind;dirty=true;
}

function sample(m,at=phase){
  const a=m.actions[clip];
  a.time=a.getClip().duration*at;
  m.mixer.update(0);m.root.updateMatrixWorld(true);
}

// Frame both at the same pixels per metre. Sample the posed mesh, never its
// axis-aligned bind box (tails and outspread wings otherwise shrink the view).
function frame(m,right,up,budget=2300){
  let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
  const v=new T.Vector3();
  m.root.traverse(o=>{
    if(!o.isMesh)return;
    const n=o.geometry.attributes.position.count;
    for(let i=0;i<n;i+=Math.max(1,Math.floor(n/budget))){
      o.getVertexPosition(i,v).applyMatrix4(o.matrixWorld);
      const x=v.dot(right),y=v.dot(up);
      x0=Math.min(x,x0);x1=Math.max(x,x1);y0=Math.min(y,y0);y1=Math.max(y,y1);
    }
  });
  return {x:(x0+x1)/2,y:(y0+y1)/2,w:x1-x0,h:y1-y0};
}
function motionFrame(m,right,up){
  if(!playing)return frame(m,right,up);
  // Keep the framing stationary while a lunge, fall or wingbeat crosses the pane.
  const boxes=[];
  for(let i=0;i<=10;i++){
    sample(m,i/10);boxes.push(frame(m,right,up,240));
  }
  sample(m);
  const x0=Math.min(...boxes.map(b=>b.x-b.w/2)),x1=Math.max(...boxes.map(b=>b.x+b.w/2));
  const y0=Math.min(...boxes.map(b=>b.y-b.h/2)),y1=Math.max(...boxes.map(b=>b.y+b.h/2));
  return {x:(x0+x1)/2,y:(y0+y1)/2,w:x1-x0,h:y1-y0};
}
function draw(){
  if(!items.length)return;
  dirty=false;
  const [w,h]=sizes();if(!w||!h)return;
  const dir=new T.Vector3(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),Math.cos(yaw)*Math.cos(pitch));
  const right=new T.Vector3(Math.cos(yaw),0,-Math.sin(yaw)),up=dir.clone().cross(right);
  items.forEach(m=>sample(m));
  if(refit){
    const boxes=items.map(m=>motionFrame(m,right,up));
    const pad=playing?.81:.85;
    fit={boxes,scale:pad*Math.min(w/Math.max(...boxes.map(b=>b.w)),h/Math.max(...boxes.map(b=>b.h)))};
    refit=false;
    reference();
  }
  const scale=fit.scale*zoom;
  camera.left=-w/(2*scale);camera.right=-camera.left;camera.top=h/(2*scale);camera.bottom=-camera.top;
  camera.updateProjectionMatrix();
  key.position.copy(dir).multiplyScalar(.7).addScaledVector(right,-.75).addScaledVector(up,1.1);
  rim.position.copy(dir).negate().addScaledVector(right,.6).addScaledVector(up,.65);
  scene.overrideMaterial=clay?clayMaterial:null;
  renderer.clear();
  items.forEach((m,i)=>{
    const box=fit.boxes[i];
    const center=right.clone().multiplyScalar(box.x-panX/scale).addScaledVector(up,box.y+panY/scale);
    camera.position.copy(dir).multiplyScalar(28).add(center);camera.lookAt(center);
    renderer.setViewport(i*w,0,w,h);
    scene.add(m.root);renderer.render(scene,camera);scene.remove(m.root);
  });
  const imageScale=.85*zoom*Math.min(w/sprite.width,h/sprite.height);
  Object.assign(sprite.style,{left:(w*.5+panX)+'px',top:(h*.5+panY)+'px',width:sprite.width*imageScale+'px'});
  $('time').value=phase;$('seconds').textContent=(phase*duration).toFixed(2)+' s';
}
new ResizeObserver(()=>{
  const [w,h]=sizes();renderer.setSize(Math.round(2*w),h,false);invalidate();
}).observe(stage);

$('prev').onclick=()=>choose(index-1);$('next').onclick=()=>choose(index+1);
for(const n of [1,2,3])$('pass'+n).onclick=()=>{if(!$('pass'+n).hidden){preferred=n;show(index)}};
$('swap').onclick=()=>{original=!original;show(index)};
$('reset').onclick=reset;
$('light').onclick=()=>{
  dusk=!dusk;press($('light'),dusk);key.color.setHex(dusk?0xffbe86:0xffecd4);
  sky.color.setHex(dusk?0xa4bcd9:0xfff9f1);sky.intensity=dusk?.66:1.14;
  scene.environmentIntensity=dusk?.28:.43;dirty=true;
};
$('clay').onclick=()=>{clay=!clay;press($('clay'),clay);dirty=true};
$('move').onchange=e=>{
  if(!items.length)return;
  const id=e.target.value,c=active().clips[id];
  panX=panY=0;zoom=1;playback(false);
  pose(id,id==='down'?1:id==='rise'?0:(c.hit?.[0]??0)/c.seconds);
};
$('time').oninput=e=>{playback(false);phase=+e.target.value;invalidate()};
$('play').onclick=()=>{
  if(phase>=1)phase=0;
  playback(!playing);invalidate();
};
stage.onpointerdown=e=>{
  drag={x:e.clientX,y:e.clientY,yaw,pitch,panX,panY,pan:e.shiftKey||e.button===1};
  stage.setPointerCapture(e.pointerId);
};
stage.onpointermove=e=>{
  if(!drag)return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(drag.pan){panX=drag.panX+dx;panY=drag.panY+dy;dirty=true}
  else {yaw=drag.yaw-dx*.009;pitch=T.MathUtils.clamp(drag.pitch+dy*.006,-.28,1.5);invalidate()}
};
stage.onlostpointercapture=()=>drag=null;
stage.onwheel=e=>{
  e.preventDefault();
  const [w,h]=sizes(),rect=stage.getBoundingClientRect();
  const z=T.MathUtils.clamp(zoom*Math.exp(-e.deltaY*.0012),.55,7),r=z/zoom;
  panX=panX*r+((e.clientX-rect.left)%w-w/2)*(1-r);
  panY=panY*r+(e.clientY-rect.top-h/2)*(1-r);zoom=z;dirty=true;
};
addEventListener('keydown',e=>{
  if(e.ctrlKey||e.metaKey||e.altKey)return;
  if(e.target.matches('select,input')&&e.key.startsWith('Arrow'))return;
  const map={arrowleft:'prev',arrowright:'next',' ':'play',r:'reset','1':'pass1','2':'pass2','3':'pass3'};
  const k=e.key.toLowerCase();
  if(map[k]){e.preventDefault();$(map[k]).click()}
  if(k==='q'||k==='e'){yaw=(Math.round(yaw/step)+(k==='e'?1:-1))*step;invalidate()}
});
addEventListener('hashchange',()=>show(Math.max(0,entry())));
function tick(t){
  if(playing&&items.length){
    phase+=Math.min(.15,(t-last)/1000)/duration;
    if(phase>=1){
      if(['down','rise'].includes(clip)){phase=1;playback(false);invalidate()}
      else phase%=1;
    }
  }
  last=t;
  if(dirty||playing)draw();
  requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
await show(Math.max(0,entry()));
