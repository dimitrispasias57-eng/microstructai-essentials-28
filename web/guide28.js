'use strict';
function xiPanel(d){return qcChart28(d,true)+qcChart28(d,false)}
function qcChart28(d,diameter){
 if(!d.rows[0]?.background?.xi_reason)return '';
 const title=diameter?'Mean gap diameter':'Correlation length ξ';
 const k=d.cols.findIndex(c=>c[0]===title);
 if(k<0)return '';
 if(diameter&&!d.rows[0].background.diam_reason)return '';
 const pts=d.rows.map(r=>[diameter?r.background.diam_raw:r.background.xi_raw,r.v[k],diameter?r.background.diam_reason:r.background.xi_reason]);
 const max=Math.max(1,...pts.map(p=>p[0]??0)),x=i=>52+i*616/Math.max(1,pts.length-1),y=v=>140-122*v/max;
 const dots=pts.map(([v,q,why],i)=>v==null?'':`<circle cx="${x(i)}" cy="${y(v)}" r="3.6" fill="${q==null?'#bc5314':'#06766d'}"><title>Frame ${i+1} · ${fmt(v)} px · ${esc(why)}</title></circle>`).join('');
 return `<details class="box block"><summary><strong>${title} · ${pts.filter(p=>p[1]!=null).length} of ${pts.length} included</strong> · Compare measured and included</summary>
 <p>${diameter?'Each gap is converted to a circle of equal area. The mean is available even before the detected stable start. These early measurements are descriptive only.':'Horizontal distance until the gap pattern’s autocorrelation falls to 1/e (about 37%). A larger value means similarity extends farther along a row. Grayscale texture uses a different half-height measurement.'}</p>
 <p><strong style="color:#06766d">● Included</strong> · <strong style="color:#b6490a">● Diagnostic only</strong> · Blank if no value was calculated. Only accepted values feed the QC series.</p>
 <svg role="img" aria-label="${title} by frame, in pixels" viewBox="0 0 700 172" width="100%"><path d="M52 12V140H671" stroke="#92aaa9" fill="none"/><g fill="#234641" font-size="12"><text x="0" y="16">${max.toFixed(2)}</text><text x="8" y="138">0 px</text><text x="48" y="161">1</text><text x="335" y="161">Frame</text><text x="655" y="161">${pts.length}</text></g>${dots}</svg>
 <div style="max-height:245px;overflow:auto"><table><thead><tr><th>Frame</th><th>Measured (px)</th><th>Included (px)</th><th>QC detail</th></tr></thead><tbody>${pts.map(([v,q,w],i)=>`<tr><td>${i+1}</td><td>${fmt(v)}</td><td>${fmt(q)}</td><td>${esc(w)}</td></tr>`).join('')}</tbody></table></div></details>`
}
function indexGuide(cols=null){
 const source=cols?{'This report':cols}:illustrated28;
 const list=Object.entries(source).flatMap(([group,items])=>items.map(([name,u,h])=>[group,name,u,h]));
 if(!list.length)return '';
 const preferred=Math.max(0,list.findIndex(c=>c[1]==='Gap area slope'));
 return `<section class="box block"><h2>Illustrated index guide</h2><label class="field">Explore a measurement<select class="index28">${list.map(([group,name,u],i)=>`<option data-info="${esc(JSON.stringify(list[i]))}" ${i===preferred?'selected':''}>${esc(group)} · ${esc(name)} ${esc(u)}</option>`).join('')}</select></label><div class="explain28">${indexPicture(list[preferred])}</div></section>`
}
function indexPicture([group,name,u,h]){
 const matches=re=>re.test(name);
 const gap=matches(/gap|SASI|AggIndex|PTI|Slope|bins|ξ/i);
 const track=matches(/cent(re|roid)|axis$|aspect|eccentricity|elongation|circularity|solidity|perimeter|equivalent diameter/i)||/Track|Single cell/.test(group);
 let img='Particles',hint='The selected area determines which regions contribute. Check its edges and small fragments.';
 let chart='';
 if(matches(/^Dark (coverage|region count|area)|dark diameter|dark area/i)){
  img='Dense';hint='Dark patterns are defined relative to local lighting. Check their cyan boundaries and avoid treating each dark patch as one cell.'
 }else if(gap){
  img='Gaps';hint='White spaces between cells form the gap mask. A bridge can turn two separate gaps into one large region.';
  if(matches(/slope|bins|PTI/i)){
   chart=`<svg viewBox="0 0 315 112" width="100%" role="img" aria-label="Illustrative gap size histogram">${[80,58,50,37,29,25,16,11,8].map((v,i)=>`<rect x="${10+33*i}" y="${84-v}" width="27" height="${v}" fill="#198278"/>`).join('')}<text x="8" y="105" font-size="12">Smaller gaps</text><text x="213" y="105" font-size="12">Larger gaps</text></svg>`;
   hint='In this illustration a downward slope means larger sizes occur less often. The line uses occupied bins on log scales. A fit close to 1 describes alignment with the line. Always check the mask separately.'
  }else if(matches(/AggIndex/)){
   chart='<div style="display:flex;color:white;font-size:13px;text-align:center"><span style="width:50%;background:#11665f;padding:8px 0">GapScore 50%</span><span style="width:30%;background:#344e70;padding:8px 0">PTI 30%</span><span style="width:20%;background:#95501a;padding:8px 0">Field 20%</span></div>';
   hint='This score is relative to the recording. Compare trends within one run.'
  }else if(matches(/ξ/))hint='Read horizontally across a binary gap mask. ξ is the first interpolated 1/e crossing. The original calculation needs 3–97% coverage, at least 10 gaps and a usable crossing. Early and failed frames can have a measured value excluded from the summary.';
 }else if(track){
  img='Cell-X100';hint='Follow one complete cell. A long major axis relative to the minor axis means a more elongated shape. Verify the same cell in each frame. Exclude an ambiguous crossing.';
  chart='<svg viewBox="0 0 325 112" width="100%" role="img" aria-label="Cell axes and tracked centroid"><ellipse cx="93" cy="56" rx="76" ry="33" fill="#c6e8df"/><path d="M17 56H169 M93 23V89" stroke="#096d65" stroke-width="2"/><circle cx="93" cy="56" r="4" fill="#c06017"/><path d="M93 56L206 41L259 67L312 33" stroke="#bb5e1b" fill="none" stroke-dasharray="4 3"/><g fill="#234641" font-size="12"><text x="25" y="50">Major</text><text x="99" y="35">Minor</text><text x="211" y="91">Centre path</text></g></svg>'
 }else if(matches(/velocity|motion|peak|window|speed/)){img='Analysis';hint='Arrows show apparent pattern displacement between adjacent frames. Blank values break the velocity curve. Camera movement can contribute.'}
 else if(matches(/group|single|candidate/i)){img='CellField';hint='Touching silhouettes form groups. Check the split lines because a false connection changes both the count and size.'}
 else if(matches(/recall|jaccard|dice|precision/i)){img='Reference';hint='Compare the selected region with a separate reference on the same pixel grid. Missing and extra white pixels affect these scores differently.'}
 else if(matches(/scale|axis difference| SD/)){img='Grid';hint='Use a known distance in the same camera setup. The practice grid is synthetic.'}
 else if(matches(/persistent|threshold spread|support|region area|intensity|contrast|bright|dark|texture|half-correlation|clipped|variance|brightness/i)){img='Dense';hint='Look at changes in the original field. Lighting and focus can change a measurement even if the physical scene stays still.'}
 else if(matches(/tile|heterogeneity/i)){img='Dense';hint='Compare white coverage in a four-by-four grid. An uneven pattern gives a higher SHI.'}
 else if(matches(/Index|Threshold|Search score/i)){img='EMBIO';hint='Use recordings acquired under matched conditions. Check the signal and timing before interpreting a change.'}
 return `<div class="indexCard28"><figure><img alt="Practice example for ${esc(name)}" src="Samples/${img}.png"><figcaption class="small">Practice image · ${esc(img)}</figcaption></figure><div><h3>${esc(name)} ${esc(u)}</h3><p>${esc(h)}</p>${chart}<p class="small">${hint}</p></div></div>`
}
document.addEventListener('change',ev=>{
 const el=ev.target;
 if(el.matches('.index28'))el.closest('section').querySelector('.explain28').innerHTML=indexPicture(JSON.parse(el.selectedOptions[0].dataset.info))
})


function gapMessage28(note){
 if(!note)return '';
 if(!/maskflag|mask qc|not trusted|main.summary|trusted for|warningmask|qc.supported|hardfailure|hugegapflag/i.test(note))return `<p>${esc(note)}</p>`;
 const parts=[];
 const removal=note.match(/[0-9.]+% (?:removed|suspect)/);
 if(removal)parts.push('Background check · '+removal[0]+'.');
 if(/before stable start/i.test(note))parts.push('This frame comes before the detected stable start.');
 if(/hugegapflag/i.test(note))parts.push('One gap is unusually large. Check for merged gaps.');
 if(/sparse|insufficient mask support/i.test(note))parts.push('There may be too few gaps for a reliable measurement.');
 if(/weak local contrast/i.test(note))parts.push('Contrast is too low to separate gaps reliably.');
 if(/not trusted|outside the selected|hardfailure|background withheld/i.test(note))parts.push('Some measurements are excluded from the summary. Approval keeps these limits.');
 else parts.push('Check the outline against the original before using the measurements.');
 return `<p>${esc(parts.join(' '))}</p><details class="small"><summary>Technical QC details</summary><p>${esc(note)}</p></details>`
}
