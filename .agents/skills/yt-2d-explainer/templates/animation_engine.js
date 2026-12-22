"use strict";
let scene, elements=[];
const camera=document.getElementById("camera"), stage=document.getElementById("stage");
function sample(frames,t) {
  const i=Math.max(1, frames.findIndex(f=>f.t>=t));
  const a=frames[i-1], b=frames[i], u=Math.max(0,Math.min(1,(t-a.t)/(b.t-a.t))), e=u*u*(3-2*u);
  const out={};
  for (const [k,d] of Object.entries({x:0,y:0,scale:1,rotation:0,opacity:1})) out[k]=(a[k]??d)+((b[k]??d)-(a[k]??d))*e;
  return out;
}
function apply(el,frames,t) {
  const v=sample(frames,t);
  el.style.transform=`translate(${v.x}vw,${v.y}vh) rotate(${v.rotation}deg) scale(${v.scale})`;
  el.style.opacity=v.opacity;
}
window.setProgress=function(p) {
  const t=Math.max(0,Math.min(1,Number(p)||0));
  apply(camera,scene.camera,t);
  elements.forEach((el,i)=>apply(el,scene.layers[i].keyframes,t));
  stage.style.opacity=scene.transition==="fade"?Math.min(1,t/.08):1;
};
window.renderBeat=function(beat,meta) {
  scene=beat.scene; camera.replaceChildren(); elements=[];
  for (const l of scene.layers) {
    const el=document.createElement("div"); el.className="layer";
    const [x,y,w,h]=l.box; Object.assign(el.style,{left:x+"%",top:y+"%",width:w+"%",height:h+"%"});
    if(l.kind==="image") { const img=document.createElement("img"); img.src=l.url; img.alt=""; if(l.role==="background") img.style.objectFit="cover"; el.append(img); }
    else {const parsed=new DOMParser().parseFromString(l.svg,"image/svg+xml"); if(parsed.querySelector("parsererror"))throw Error("Invalid SVG"); const node=document.importNode(parsed.documentElement,true); if(node.localName!=="svg")throw Error("Expected SVG"); if(!node.namespaceURI)throw Error("SVG namespace required"); el.append(node);}
    camera.append(el); elements.push(el);
  }
  document.getElementById("label").textContent=scene.label||"";
  window.setProgress(meta.progress??0);
};
