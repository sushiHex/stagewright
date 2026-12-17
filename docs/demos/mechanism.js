const settings=document.currentScript.dataset;
const deployedButton=document.querySelector('#deployed');
const images=JSON.parse(document.querySelector('#images').textContent);
const physicsData=JSON.parse(document.querySelector('#physics-data').textContent),physicsHud=document.querySelector('#physics');
document.querySelector('#physics-context').textContent='Gravity '+physicsData.gravity.toFixed(2)+settings.gravityUnit+' / 1 driven joint / 3 dynamic bodies';
document.querySelector('#motor-target').textContent=settings.targetLabel+' '+physicsData.target.toFixed(0)+settings.angleUnit;
function svgAttributes(id, attributes){
  const element = document.getElementById(id);
  for(const [name, value] of Object.entries(attributes)){
    element.setAttribute(name, value);
  }
}

const [anchorX, anchorY] = physicsData.motor_anchor;
svgAttributes('motor-origin', {cx: anchorX, cy: anchorY});
svgAttributes('motor-letter', {x: anchorX, y: anchorY});

const samples = physicsData.frames;
const chartX = i => 24 + i * 260 / (samples.length - 1);
const chartY = angle => 206 - angle * 70 / physicsData.target;
const tracePoints = {};
for(const key of ['on', 'off']){
  tracePoints[key] = samples.map((pose, i) => chartX(i) + ',' + chartY(pose[key]));
}

function updatePhysics(frame){
  const sample = samples[frame];
  for(const [id, key] of [['powered-trace', 'on'], ['control-trace', 'off']]){
    svgAttributes(id, {points: tracePoints[key].slice(0, frame + 1).join(' ')});
  }
  svgAttributes('powered-dot', {cx: chartX(frame), cy: chartY(sample.on)});
  svgAttributes('physics-cursor', {x1: chartX(frame), x2: chartX(frame)});
  const control = Math.abs(sample.off) < .05 ? 0 : sample.off;
  document.querySelector('#powered-value').textContent = 'Motor on ' + sample.on.toFixed(1) + settings.angleUnit;
  document.querySelector('#control-value').textContent = 'Motor off ' + control.toFixed(1) + settings.angleUnit;
  document.querySelector('#wall-speed').textContent = sample.speed_m_s.toFixed(2) + ' m/s';

  const {p: [x1, y1], q: [x2, y2]} = sample.velocity;
  const visible = Math.hypot(x2-x1, y2-y1) >= Number(settings.minArrow || 0);
  for(const id of ['velocity-case', 'velocity-line', 'velocity-origin']){
    document.getElementById(id).style.visibility = visible ? 'visible' : 'hidden';
  }
  for(const id of ['velocity-case', 'velocity-line']){
    svgAttributes(id, {x1, y1, x2, y2});
  }
  svgAttributes('velocity-origin', {cx: x1, cy: y1});
  for(const id of ['motor-case', 'motor-arc']){
    svgAttributes(id, {points: sample.arc.join(' ')});
  }
}
const image=document.querySelector('#image'),film=document.querySelector('#film');
const label=document.querySelector('#label'),reading=document.querySelector('#reading');
const play=document.querySelector('#play'),repeatButton=document.querySelector('#repeat');
const seek=document.querySelector('#seek'),status=document.querySelector('#status');
const fps=physicsData.output_fps ?? 12;
const hold=physicsData.start_hold_frames ?? 0;
let phase='build',index=0,running=false,repeat=true,timer=null;
film.loop=false;

function icon(){
  play.setAttribute('aria-label',running?'Pause sequence':'Play sequence');
  document.querySelector('#symbol').setAttribute('d',running?'M6 4H10V20H6Z M14 4H18V20H14Z':'M7 4L20 12L7 20Z');
}
function clearTimer(){clearTimeout(timer);timer=null;}
const buttons=(deployedButton ? images.slice(0,-1) : images).map((entry,i)=>{
  const button=document.createElement('button');
  button.textContent='Pass '+(i+1);
  button.title=entry.label;
  button.setAttribute('aria-label','Pass '+(i+1)+': '+entry.label);
  button.onclick=()=>showBuild(i,false);
  document.querySelector('#passes').append(button);
  return button;
});
const motionButton=document.createElement('button');
motionButton.textContent='Motion';
motionButton.setAttribute('aria-label','Inspect recorded motion');
motionButton.onclick=()=>showMotion(false,true);
if(deployedButton){
  deployedButton.onclick=()=>{showBuild(images.length-1,false);phase='deployed';activeButtons();};
  document.querySelector('#passes').append(deployedButton);
}
document.querySelector('#passes').append(motionButton);

function activeButtons(){
  buttons.forEach((button,i)=>button.setAttribute('aria-pressed',String(phase==='build'&&i===index)));
  motionButton.setAttribute('aria-pressed',String(phase==='motion'));
  if(deployedButton)deployedButton.setAttribute('aria-pressed',String(phase==='deployed'));
}
function drawBuild(){
  image.src=images[index].src;
  image.alt=deployedButton&&index===images.length-1?'Recorded result: deployed':'Pass '+(index+1)+': '+images[index].label;
  label.textContent=image.alt;
  reading.textContent='';
  reading.style.visibility='hidden';
  seek.value=0;
  seek.setAttribute('aria-valuetext','Recorded motion is not selected');
  activeButtons();
}
function scheduleBuild(){
  clearTimer();
  timer=setTimeout(()=>{
    if(phase!=='build'||!running)return;
    if(index<buttons.length-1){index++;drawBuild();scheduleBuild();}
    else showMotion(true,true);
  },650);
}
function showBuild(selected,autoplay){
  physicsHud.setAttribute('hidden','');
  clearTimer();
  running=false;
  phase='build';
  film.pause();
  index=selected;
  film.hidden=true;
  image.hidden=false;
  seek.disabled=true;
  status.textContent='';
  drawBuild();
  running=autoplay;
  icon();
  if(running)scheduleBuild();
}
function drawMotion(presentedTime){
  if(phase!=='motion')return;
  if(typeof presentedTime!=='number'&&film.requestVideoFrameCallback&&(!film.paused||film.seeking))return;
  const clock=typeof presentedTime==='number'?presentedTime:film.currentTime;
  const frame=Math.min(physicsData.frames.length-1,Math.max(0,Math.floor(clock*fps+1e-7)-hold));
  const seconds=physicsData.frames[frame].seconds;
  label.textContent=settings.motionLabel;
  reading.textContent='Source '+seconds.toFixed(2)+' s'+(settings.speedLabel || '');
  reading.style.visibility='visible';
  seek.value=frame;
  seek.setAttribute('aria-valuetext',seconds.toFixed(2)+' source seconds');
  updatePhysics(frame);
}
function startMotion(){
  if(film.ended)film.currentTime=0;
  running=true;
  status.textContent='';
  icon();
  const started=film.play();
  if(started)started.catch(()=>{
    if(phase==='motion'&&film.paused){running=false;icon();status.textContent='Use Play to start the motion.';}
  });
}
function showMotion(autoplay,rewind){
  physicsHud.removeAttribute('hidden');
  clearTimer();
  running=false;
  phase='motion';
  film.pause();
  if(rewind)film.currentTime=0;
  image.hidden=true;
  film.hidden=false;
  seek.disabled=false;
  status.textContent='';
  activeButtons();
  drawMotion();
  icon();
  if(autoplay)startMotion();
}
play.onclick=()=>{
  if(phase==='deployed'){showMotion(true,true);return;}
  if(phase==='build'){
    running=!running;icon();
    if(running)scheduleBuild();else clearTimer();
  }else if(film.paused)startMotion();
  else{film.pause();running=false;icon();}
};
repeatButton.onclick=()=>{
  repeat=!repeat;
  repeatButton.setAttribute('aria-pressed',String(repeat));
  repeatButton.setAttribute('aria-label',repeat?'Disable sequence repeat':'Enable sequence repeat');
};
seek.oninput=()=>{
  if(phase!=='motion')return;
  film.currentTime=(Number(seek.value)+hold)/fps;
  drawMotion();
};
film.addEventListener('play',()=>{
  if(phase!=='motion'){film.pause();return;}
  running=true;icon();
});
film.addEventListener('pause',()=>{
  if(phase==='motion'){running=false;icon();}
});
film.addEventListener('ended',()=>{
  running=false;
  if(repeat){showBuild(0,true);status.textContent=settings.repeatMessage || '';}
  else{drawMotion();icon();}
});
for(const event of ['timeupdate','seeked','loadedmetadata'])film.addEventListener(event,drawMotion);
film.addEventListener('error',()=>{
  if(phase==='motion'){running=false;icon();status.textContent='The motion file did not load.';}
});
function frame(now,metadata){drawMotion(metadata.mediaTime);film.requestVideoFrameCallback(frame);}
if(film.requestVideoFrameCallback)film.requestVideoFrameCallback(frame);
showBuild(0,false);
function halt(){clearTimer();film.pause();running=false;icon();}
document.addEventListener('visibilitychange',()=>{if(document.hidden)halt();});
window.addEventListener('pagehide',halt);
