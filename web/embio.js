'use strict';
function cameraRun(){
 st={m:'movie'};
 page(`${back}
 <div class="between"><h1>Automatic EMBIO</h1><span class="pill">One report · Five steps</span></div>
 <div class="cols"><section class="box"><span class="tag">1 · Choose a recording</span>
 <h2>Analyse the same field over time</h2>
 <p>Use consecutive images from a fixed camera or one constant-rate video. Keep lighting, zoom and frame spacing constant.</p>
 <form id="form">
 ${field(0,'Numbered frames or video','.png,.bmp,.jpg,.jpeg,.tif,.tiff,.mp4,.mov,.avi',true)}
 <p id="order" class="small"></p>
 <div id="rate">${num('fps','Recorded frames per second',.01,1000,1,'any')}
 <p class="small">1 fps is the EMBIO preset. Change it for a different acquisition rate.</p></div>
 <div id="cropInfo" class="hint">The middle 70% of each dimension is analysed. For 640 × 480 PNGs, only grayscale crops are uploaded.</div>
 <label class="field">What should I measure?<select id="target28"><option value="bright">Bright gaps · standard analysis</option><option value="both">Dark regions + bright gaps</option></select></label>
 <p class="small">Choose both for a separate cyan mask, counts, area and diameter of dark patterns. Only the bright gaps contribute to the aggregation scores.</p>
 <div id="bgControl"><label class="tick"><input id="cleanup" type="checkbox" checked>Remove suspected background from bright gaps</label><p class="small">Checks the mask against the original field. Turn off to keep the initial mask and still see QC warnings. Faint gaps can be trimmed.</p></div>${scalePanel()}
 <p class="small">3–200 consecutive frames · 32 MiB after preparation · 8 MiB per image · at least 96 × 96 pixels after cropping. Video limit is 16 million decoded pixels. Dense regions need native 640 × 480 frames. Upload de-identified material only.</p>
 <button id="submit" class="primary">Run combined analysis ${arrow}</button></form>
 <div id="status" role="status"></div></section>
 <section class="box"><span class="tag">Try it first</span><h2>Try a recording</h2>
 <button class="sample" id="tryDense"><img class="thumb" src="Samples/Dense.png" alt=""><span>Try dense regions<span class="small">10 frames · 640 × 480 · Uses the selected motion units</span></span>${arrow}</button>
 <button class="sample" id="tryAuto" ><img class="thumb" src="Samples/EMBIO.png" alt=""><span>Try the smaller recording<span class="small">12 frames · Pixel units only · Gap and motion demo</span></span>${arrow}</button>
 <div class="info"><strong>Preprocessing</strong><p>Correct uneven illumination and column offsets on a fixed centre crop.</p></div>
 <div class="info"><strong>Gaps</strong><p>Map bright regions and measure their area, number and size. Inspect the orange outlines.</p></div>
 <div class="info"><strong>Field texture</strong><p>Measure how local contrast and spatial patterns change, even when individual cells are unresolved.</p></div>
 <div class="info"><strong>PIV motion</strong><p>Compare consecutive frames in 48 px windows. Rejected estimates stay blank.</p></div>
 <div class="info"><strong>Persistent regions</strong><p>For 640 × 480 recordings, split dark structures and check which reappear after motion correction. Compare the centres yourself.</p></div>
 <p class="small">Automatic masks are unreviewed. These measurements do not establish cell counts or adhesion.</p>
 <button class="link" data-task="movie">Open individual RBCA tools →</button></section></div>`);
 const getCalibration=initScale();
 const video=f=>/\.(mp4|mov|avi)$/i.test(f.name);
 const describe=()=>{
   const all=list(0),clip=all.some(video);
   $('#fps').disabled=clip;$('#rate').hidden=clip;
   $('#order').textContent=clip?'Timing comes from the video.':all.length?all.length+' frames · '+all[0].name+' → '+all.at(-1).name:'';
 };
 $('#f0').onchange=describe;
 async function execute(practice,denseDemo=false){
  const token=seq,form=$('#form'),demo=$('#tryAuto');
  form.inert=true;demo.disabled=true;$('#tryDense').disabled=true;
  try{
   const settings=practice&&!denseDemo?{calMode:'pixels'}:getCalibration(practice);
   let files=list(0);
   if(practice){
    const res=await fetch(denseDemo?'Samples/Dense.mp4':'Samples/EMBIO.mp4');
    if(!res.ok)throw Error('Sample unavailable. Try the downloadable ZIP.');
    files=[new File([await res.blob()],denseDemo?'Dense.mp4':'EMBIO.mp4')];
   }
   const clip=files.some(video);
   if(clip&&files.length!==1)throw Error('Use just one clip.');
   if(!clip){
    if(files.length<3||files.length>200)throw Error('Use 3–200 frames.');
    const parts=files.map(x=>x.name.match(/^(.*?)(\d+)(\D*)$/));
    if(parts.some((p,i)=>!p||p[1]!==parts[0][1]||p[3]!==parts[0][3]||+p[2]!==+parts[0][2]+i))throw Error('Use consecutive numbered files from one recording. Check for skipped or repeated frame numbers.');
   }
   let compact=false;
   if(!clip&&files.every(f=>/\.png$/i.test(f.name))){
     const h=new DataView(await files[0].slice(0,32).arrayBuffer());
     compact=h.byteLength>=26&&h.getUint32(16)===640&&h.getUint32(20)===480&&h.getUint8(24)===8&&[0,2].includes(h.getUint8(25));
     if(compact)files=await packCrops(files,token);
   }
   if(token!==seq)return;
   if(files.reduce((n,f)=>n+f.size,0)>33554432)throw Error('Choose a shorter recording under 32 MiB after preparation.');
   st={m:'movie',files,cfg:{studio:true,input:clip?'video':'images',method:'embio',darkRegions:$('#target28').value==='both',cleanup:$('#cleanup').checked,crop:70,compact,practice,fps:clip?null:$('#fps').value,...settings}};
   await run();
  }catch(e){if(token===seq)error(e.message)}
  finally{form.inert=false;demo.disabled=false;if($('#tryDense'))$('#tryDense').disabled=false}
 }
 $('#form').onsubmit=ev=>{ev.preventDefault();execute(false)};
 $('#tryDense').onclick=()=>execute(true,true);
 $('#tryAuto').onclick=()=>execute(true);
}
function embioSummary(d){
 const n=d.rows.length;
 return `<div class="box block"><div class="between"><span class="tag">Recording overview</span><span class="pill">Automatic · inspect masks</span></div>
 <div class="autoSummary">${[d.meta.darkRegions?d.meta.dark_index:0,1,2].map(j=>`<div><div class="small">Median ${d.cols[j][0].toLowerCase()}</div><div class="big">${fmt(d.summary[j][2])} <small>${d.summary[j][0]?d.cols[j][1]:''}</small></div><div class="small">${d.summary[j][0]} of ${j===2?n-1:n} ${j===2?'pairs':'frames'}</div></div>`).join('')}</div>
 <div class="${d.meta.calibration==='provisional'?'warning':'hint'}">${esc(d.meta.scale_note)}${d.meta.x_um_px?' · Median '+d.cols[15][0].toLowerCase()+' '+fmt(d.summary[15][2])+' µm/s':''}</div>
 <p>${d.meta.dense?'<strong>'+d.meta.eligible_regions+' of '+n+' frames with persistent regions</strong> · Median '+fmt(d.summary[d.meta.dense_index][2])+' per frame. Counts describe image regions, not individual cells.':'Use native 640 × 480 recordings for dense-region measurements.'}</p>
 ${d.meta.near_limit?'<p class="warning">'+d.meta.near_limit+' motion pairs near the search limit. Inspect the arrows.</p>':''}
 <p class="small">${d.meta.darkRegions?'Dark regions are shown in cyan. Single-frame detections may differ from matched persistent regions. ':''}Each measure has its own quality check. Orange points in the diagnostic charts are excluded from QC summaries.</p>
 <p class="small">${esc(d.notes.find(t=>t.includes('gap scores,'))||'')}</p><a class="primary" download="EMBIO-report.pdf" href="data:application/pdf;base64,${d.downloads.pdf}">Combined PDF ↓</a></div>`
}
function med(a){if(!a.length)return null;const t=a.slice().sort((x,y)=>x-y),k=t.length>>1;return t.length%2?t[k]:(t[k-1]+t[k])/2}
function scales(spans){
 if(spans.length!==4)throw Error('Mark two horizontal spans and two vertical spans.')
 const r=spans.map(([x,y,u,v,d],i)=>{
  let w=Math.abs(u-x),h=Math.abs(v-y);if(i>1)[w,h]=[h,w]
  if(![x,y,u,v,d].every(Number.isFinite)||d<=0||Math.min(x,y,u,v)<0||Math.max(x,u)>640||Math.max(y,v)>480||w<100||h>0.02*w)throw Error('Use an axis-aligned span of at least 100 pixels with a positive length.')
  if(i%2&&Math.hypot(x-spans[i-1][0],y-spans[i-1][1])+Math.hypot(u-spans[i-1][2],v-spans[i-1][3])<10)throw Error('Use a different span for the second measurement.')
  return d/w
 })
 const avg=(a,b)=>(a+b)/2
 const x=avg(r[0],r[1]),y=avg(r[2],r[3])
 const spread=Math.max(Math.abs(r[0]-r[1])/x,Math.abs(r[2]-r[3])/y)
 if(spread>.05)throw Error('Repeated measurements differ by over 5%. Recheck the grid and the stated distances.')
 return {x,y,spread}
}
function scaled(pair,s){return pair&&s?med(pair.map(([dx,dy])=>Math.hypot(dx*s.x,dy*s.y)/10000)):null}
function compare(ref,points){
 const edges=[]
 ref.forEach(([x,y],i)=>points.forEach(([u,v],j)=>{let r=Math.hypot(x-u,y-v);if(r<=4)edges.push([r,i,j])}))
 let a=new Set,b=new Set
 for(let [d,i,j] of edges.sort((a,b)=>a[0]-b[0]))if(!a.has(i)&&!b.has(j)){a.add(i);b.add(j)}
 return a.size
}

function scalePanel(){return `
 <label class="field">Motion units
 <select id="calMode">
 <option value="pixels">Pixels per second · default</option>
 <option value="provisional">Provisional X · 3.35 µm/px</option>
 <option value="axes">Measured X and Y scales</option>
 <option value="grid">Measure a ruler image</option></select></label>
 <div id="provisional" class="warning" hidden>Horizontal estimate only. Assumes a 2,000 µm channel spans 597 pixels. Actual width is unverified. Use only with matching 640 × 480 optics. No vertical scale or physical speed is inferred.</div>
 <div id="axes" hidden><div class="row">${num('scale','X (µm/px)',.000001,10000,'','any',false)}${num('scaleY','Y (µm/px)',.000001,10000,'','any',false)}</div>
 <p class="small">Use readings from the same optics and pixel grid. Enter the same value twice only for a verified isotropic scale.</p></div>
 <div id="grid" hidden>
 <p class="small">Use a 640 × 480 ruler image at the same sample plane, zoom, focus and camera settings. The ruler stays in your browser. Two different spans per axis are required.</p>
 <label class="drop">Ruler image<input id="rulerFile" type="file" accept=".png,.jpg,.jpeg,.bmp"></label>
 <button type="button" class="link" id="gridDemo">Use practice grid · synthetic clip only</button>
 ${num('dist','Known distance across the selected ticks (µm)',.000001,1000000,'','any',false)}
 <canvas id="gridimg" width="640" height="480" hidden aria-label="Select two ruler ticks"></canvas>
 <p id="gridNote" role="status" class="hint">Load a ruler or use the practice grid.</p><div id="readings" class="small"></div>
 <div class="actions"><button type="button" class="link" id="undoSpan">Undo span</button><button type="button" class="link" id="clearGrid">Clear ruler</button></div>
 <p class="small">Click both ends of a horizontal span, then repeat at a different location. Do the same vertically. Use at least 100 pixels. You can load a rotated ruler after the first two spans. Repeat differences above 5% stop conversion.</p></div>
 <label class="tick" id="verification" hidden><input type="checkbox" id="verified">I checked that the scale matches these images.</label>`}
function initScale(){
 let refs=[],first=null,grid=null,fileIndex=0,synthetic=false
 const el=id=>document.getElementById(id)
 function render(msg){
  const c=el('gridimg').getContext('2d');c.clearRect(0,0,640,480)
  el('gridimg').hidden=!grid
  if(grid)c.drawImage(grid,0,0)
  c.lineWidth=3;c.strokeStyle='#ff623a'
  for(let [x,y,u,v,d,k] of refs)if(k===fileIndex){c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.stroke()}
  if(first){c.fillStyle='#ff4d00';c.fillRect(first[0]-4,first[1]-4,8,8)}
  el('readings').textContent=refs.map(([x,y,u,v,d],i)=>(i<2?'X':'Y')+(1+i%2)+' = '+fmt(d/Math.abs(i<2?u-x:v-y))+' µm/px').join('   ·   ')
  el('gridNote').textContent=msg||(!grid?'Load a ruler or use the practice grid.':refs.length===4?'Check scale readings.':(synthetic?'Practice · 4 squares = 100 µm. ':'')+(refs.length<2?'Horizontal':'Vertical')+' span '+(1+refs.length%2)+' · select '+(first?'end':'start'))
 }
 const checked=()=>scales(refs.map(s=>s.slice(0,5)))
 function load(file,practice){
  if(refs.length!==2||practice!==synthetic)refs=[]
  first=null;grid=null;synthetic=practice;el('verified').checked=false
  const id=++fileIndex,url=practice?'Samples/Practice-grid.png':URL.createObjectURL(file)
  const release=()=>{if(!practice)URL.revokeObjectURL(url)}
  const canvas=el('gridimg'),im=new Image()
  render('Loading ruler…')
  im.onload=()=>{release();if(id!==fileIndex||!canvas.isConnected)return
   if(im.naturalWidth!==640||im.naturalHeight!==480)return render('Choose an original 640 × 480 ruler image.')
   grid=im;if(practice)el('dist').value=100;render()}
  im.onerror=()=>{release();if(id===fileIndex&&canvas.isConnected)render('Could not read the ruler image.')}
  im.src=url
 }
 el('gridDemo').onclick=()=>{el('rulerFile').value='';load(null,true)}
 el('rulerFile').onchange=()=>{const f=el('rulerFile').files[0];if(f)load(f,false)}
 el('gridimg').onclick=e=>{
  if(!grid||refs.length>=4)return
  const d=+el('dist').value
  if(!(d>0&&d<=1000000))return render('Enter the known span in µm first.')
  let p=loc26(e,el('gridimg'))
  if(!first){first=p;render();return}
  let [u,v]=first,[x,y]=p,dx=Math.abs(u-x),dy=Math.abs(v-y);if(refs.length>=2)[dx,dy]=[dy,dx]
  first=null
  if(dx<100||dy>.02*dx)return render('Try again. Use at least 100 px and stay parallel to the requested axis.')
  if(refs.length<2?u>x:v>y)[x,y,u,v]=[u,v,x,y]
  refs.push([u,v,x,y,d,fileIndex]);el('verified').checked=false;render()
  if(refs.length===4)try{const s=checked();render('X '+fmt(s.x)+' · Y '+fmt(s.y)+' µm/px. Repeat spread '+fmt(100*s.spread)+'%.')}catch(e){render(e.message)}
 }
 el('undoSpan').onclick=()=>{if(first)first=null;else refs.pop();el('verified').checked=false;render()}
 el('clearGrid').onclick=()=>{grid=null;fileIndex++;refs=[];first=null;el('rulerFile').value='';el('verified').checked=false;render()}
 el('calMode').onchange=()=>{
  const mode=el('calMode').value
  for(const name of ['grid','axes','provisional'])el(name).hidden=mode!==name
  for(const name of ['scale','scaleY'])el(name).disabled=mode!=='axes'
  el('dist').disabled=mode!=='grid';el('verification').hidden=!['axes','grid'].includes(mode);el('verified').checked=false
 }
 el('calMode').onchange()
 for(const n of ['scale','scaleY'])el(n).oninput=()=>{el('verified').checked=false}
 return practice=>{
  const calMode=el('calMode').value
  if(calMode==='grid'){
   if(!practice&&synthetic)throw Error('The practice ruler is for synthetic clips only. Load your own ruler.')
   checked()
  }
  if(['grid','axes'].includes(calMode)&&!practice&&!el('verified').checked)throw Error('Confirm the reference matches this recording.')
  if(calMode==='axes'&&!(+el('scale').value>0&&+el('scaleY').value>0))throw Error('Enter both measured scales.')
  return {calMode,...(calMode==='grid'?{spans:refs.map(a=>a.slice(0,5))}:calMode==='axes'?{scale:el('scale').value,scaleY:el('scaleY').value}:{})}
 }
}
function loc26(e,c){const r=c.getBoundingClientRect();return [(e.clientX-r.left)*c.width/r.width,(e.clientY-r.top)*c.height/r.height]}
function regionPanel(r){
 const a=r.dense;if(!a)return ''
 return `<section class="box block"><div class="between"><h2>Persistent dark regions</h2><span class="pill">${a.qc}</span></div>
 <div class="cols"><div><p class="big">${fmt(a.count)} <small>regions</small></p><p>Median area · ${fmt(a.area)} px²</p>
 <p class="small">${a.support} of ${a.detected} detections matched nearby. The shifted control gave ${a.control} matches. ${a.count==null?'Amber marks show withheld candidates.':'Cyan rings show matched centres.'}</p>
 <p>These are visible patterns. Several cells may overlap or one structure may split into multiple regions.</p>
 <button class="secondary" id="startCheck">Check centres manually</button></div>
 <div><button id="toggleCentres" class="link">Show marked field</button><img id="markedField" alt="Persistent region centres" hidden src="${a.preview}"></div></div></section>`
}
function review26(){
 stop()
 const a=st.d.rows[st.i].dense,frame=st.i+1
 const dialog=document.createElement('dialog');dialog.id='check26'
 dialog.innerHTML='<div class="between"><h2>Frame '+frame+' · Centre check</h2><button class="secondary" id="exitCheck">Close ×</button></div><p>Click clear dark centres in this 112 × 112 pixel patch, then compare. This check stays separate from automatic results.</p><canvas width="448" height="448" aria-label="Mark visible centres"></canvas><div class="actions"><button id="undoMark" class="secondary">Undo</button><button id="compareMark" class="primary">Compare centres</button><button id="saveMark" class="link" hidden>Save check CSV ↓</button></div><p id="matched" role="status"></p>'
 root.append(dialog)
 const can=dialog.querySelector('canvas'),ctx=can.getContext('2d'),im=new Image(),points=[]
 let reveal=false
 function paint(){
  if(!im.naturalWidth)return
  ctx.drawImage(im,0,0,448,448)
  function dots(arr,col,r){ctx.lineWidth=2;ctx.strokeStyle=col;for(let [x,y] of arr){ctx.beginPath();ctx.arc((x+.5)*4,(y+.5)*4,r,0,Math.PI*2);ctx.stroke()}}
  dots(points,'#ffb842',5);if(reveal)dots(a.xy,'#18fff1',8)
  $('#matched').textContent=points.length+' orange marks'+(reveal?' · '+a.xy.length+' cyan proposals · '+compare(points,a.xy)+' matched within 4 px':'')
 }
 im.onload=paint;im.src=a.patch
 can.onclick=ev=>{if(!reveal&&im.naturalWidth){points.push(loc26(ev,can).map(x=>Math.max(0,Math.min(111,Math.floor(x/4)))));paint()}}
 $('#undoMark').onclick=()=>{points.pop();paint()}
 $('#compareMark').onclick=()=>{reveal=true;$('#undoMark').hidden=true;$('#compareMark').hidden=true;$('#saveMark').hidden=false;paint()}
 $('#saveMark').onclick=()=>{
  let link=document.createElement('a')
  link.download='EMBIO-centres-'+frame+'.csv'
  const line=[st.d.demo?'Practice':'Research',st.d.meta.sha256[0],frame,a.qc,points.length,a.xy.length,compare(points,a.xy),points.map(([x,y])=>(x+168)+' '+(y+112)).join(' | ')]
  link.href='data:text/csv;charset=utf-8,'+encodeURIComponent('use,first_input_sha256,frame,qc,manual_count,candidates,matches_4px,manual_crop_xy\r\n'+line.join(','))
  link.click()
 }
 $('#exitCheck').onclick=()=>dialog.close();dialog.onclose=()=>dialog.remove()
 dialog.showModal()
}
document.addEventListener('click',ev=>{
 if(ev.target.id==='startCheck')review26()
 if(ev.target.id==='toggleCentres'){const im=$('#markedField');im.hidden=!im.hidden;ev.target.textContent=im.hidden?'Show marked field':'Hide marked field'}
})


function darkPanel28(r,d){
 const labels=['Shading corrected','Dark regions · cyan'];
 return `<section class="box block"><div class="between"><h2>Dark regions · single frame</h2><span class="pill">${esc(r.darkQC)}</span></div>
 <div class="cols">${r.darkPics.map((img,i)=>`<div class="pane"><strong>${labels[i]}</strong><button class="zoom" data-zoom="dark${i}" aria-label="Enlarge ${labels[i]}"><img alt="${labels[i]}" src="${img}"></button></div>`).join('')}</div>
 <div class="metrics">${d.cols.slice(d.meta.dark_index,d.meta.dark_index+4).map(([name,u],i)=>`<div><div class="small">${name}</div><strong>${fmt(r.v[d.meta.dark_index+i])} ${u}</strong></div>`).join('')}</div>
 <p class="small">Single-frame patterns after local shading correction. Complete regions of 26–360 pixels are included. Low contrast withholds the measurement. Persistent regions must also match another frame.</p></section>`
}
