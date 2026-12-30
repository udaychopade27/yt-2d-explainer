"use strict";
let scene, elements=[], particles=[];
const camera=document.getElementById("camera"), stage=document.getElementById("stage");
function sample(frames,t) {
  const i=Math.max(1, frames.findIndex(f=>f.t>=t));
  const a=frames[i-1], b=frames[i], u=Math.max(0,Math.min(1,(t-a.t)/(b.t-a.t))), e=u*u*(3-2*u);
  const out={};
  for (const [k,d] of Object.entries({x:0,y:0,scale:1,rotation:0,opacity:1})) out[k]=(a[k]??d)+((b[k]??d)-(a[k]??d))*e;
  return out;
}
function applyValue(el,v) {
  if(v.origin)el.style.transformOrigin=v.origin[0]+"% "+v.origin[1]+"%";
  el.style.transform=`translate(${v.x}vw,${v.y}vh) rotate(${v.rotation}deg) scale(${v.scale})`;
  el.style.opacity=v.opacity;
}
function apply(el,frames,t){applyValue(el,sample(frames,t));}
// Reference tagged SVG geometry using the same layer IDs as the scene graph.
function taggedPart(key) {
  const idx=scene.layers.findIndex(l=>key.startsWith(l.id+":"));
  if(idx<0)throw Error("Unknown visual layer");
  return [...elements[idx].querySelectorAll("[data-visual-part]")].find(n=>n.getAttribute("data-visual-part")===key.slice(scene.layers[idx].id.length+1));
}
function screenPoint(node,point) {
  const m=node.getScreenCTM();
  if(!m)throw Error("Missing SVG transform");
  const p=new DOMPoint(point[0],point[1]).matrixTransform(m);
  return [p.x,p.y];
}
function updateTethers() {
  for(const t of scene.tethers||[]) {
    const line=taggedPart(t.line), inv=line.getScreenCTM().inverse();
    for(const [k,i] of [["a",1],["b",2]]) {
      const p=screenPoint(taggedPart(t[k].part),t[k].point);
      const v=new DOMPoint(...p).matrixTransform(inv);
      line.setAttribute("x"+i,v.x);line.setAttribute("y"+i,v.y);
      if(["flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"].includes(scene.style)&&t.markers?.[k]){
        const marker=taggedPart(t.markers[k]), m=new DOMPoint(...p).matrixTransform(marker.getScreenCTM().inverse());
        marker.setAttribute("cx",m.x); marker.setAttribute("cy",m.y);
      }
    }
  }
}

function boxCenter(node) {
  const b=node.getBoundingClientRect();
  return new DOMPoint((b.left+b.right)/2,(b.top+b.bottom)/2);
}
function movePartTo(node, target) {
  const inv=node.parentNode.getScreenCTM().inverse();
  const a=boxCenter(node).matrixTransform(inv), b=target.matrixTransform(inv);
  node.setAttribute("transform",`translate(${b.x-a.x} ${b.y-a.y}) `+(node.getAttribute("transform")||""));
}
// Actor artwork has a separate final shoe path in each shin group. Its
// transformed centerline plus stroke radius gives a true planted sole point.
function solePoint(shin) {
  const shoe=shin?.querySelector("path:last-child");
  if(!shoe || !shoe.getTotalLength)return null;
  const len=shoe.getTotalLength(), m=shoe.getScreenCTM();
  const p=shoe.getPointAtLength(len/2), a=shoe.getPointAtLength(0), b=shoe.getPointAtLength(len);
  const radius=parseFloat(getComputedStyle(shoe).strokeWidth)/2;
  const points=[a,b,p].map(x=>new DOMPoint(x.x,x.y).matrixTransform(m));
  const center=points.reduce((a,b)=>a.y>b.y?a:b);
  return [center.x,center.y+radius*Math.hypot(m.b,m.d)];
}
function groundExecution(graph) {
  const original=camera.style.transform;
  try{
    camera.style.transform="none";
    for(const a of scene.execution_v241.grounding||[]){
      if(graph.progress<a.from||graph.progress>a.until)continue;
      const i=scene.layers.findIndex(l=>l.id===a.actor);
      const floor=taggedPart(a.support).getBoundingClientRect();
      const feet=["left","right"].map(side=>solePoint(taggedPart(a.actor+":"+side+"_shin"))).filter(Boolean);
      if(!feet.length)continue;
      const dy=floor.top-Math.max(...feet.map(p=>p[1]));
      // Never conceal authoring errors with a large teleport.
      if(Math.abs(dy)<=Math.min(innerWidth,innerHeight)*.08)
         applyValue(elements[i],{...graph.values[a.actor],y:graph.values[a.actor].y+100*dy/innerHeight});
    }
  }finally{camera.style.transform=original;}
}
function groundActors(graph) {
  if(!graph)return;
  const seen=new Set();
  for(const c of scene.visual_contract?.checks||[]){
    if(c.kind!=="ground"||c.when!=="all")continue;
    const id=c.a.split(":")[0], i=scene.layers.findIndex(l=>l.id===id);
    if(i<0||seen.has(id)||!scene.layers[i].character_identity)continue;
    const support=taggedPart(c.b), feet=["left_shin","right_shin"].map(k=>taggedPart(id+":"+k));
    if(!support||feet.some(f=>!f))continue;
    seen.add(id);
    // CSS translations are viewport units before the camera transform.
    const original=camera.style.transform;
    try{
      camera.style.transform="none";
      const dy=support.getBoundingClientRect().top-Math.max(...feet.map(f=>f.getBoundingClientRect().bottom));
      // Refuse large teleports; the validator will flag genuinely bad staging.
      if(Math.abs(dy)<=Math.min(innerWidth,innerHeight)*.20)
        applyValue(elements[i],{...graph.values[id],y:graph.values[id].y+100*dy/innerHeight});
    }finally{camera.style.transform=original;}
  }
}
function routeByNodes(graph) {
  for(const r of graph?.routes||[]){
    const n=taggedPart(r.part);
    n.ownerSVGElement.style.overflow="visible";
    const base=n.getAttribute("data-base-transform")||"";
    n.setAttribute("transform",base);
    const z=r.u*(r.nodes.length-1), i=Math.min(r.nodes.length-2,Math.floor(z)), f=z-i;
    const a=boxCenter(taggedPart(r.nodes[i])), b=boxCenter(taggedPart(r.nodes[i+1]));
    movePartTo(n,new DOMPoint(a.x+(b.x-a.x)*f,a.y+(b.y-a.y)*f));
  }
}

window.setProgress=function(p,graph=null) {
  const t=Math.max(0,Math.min(1,Number(p)||0));
  apply(camera,scene.camera,t);
  elements.forEach((el,i)=>{const layer=scene.layers[i];if(graph){applyValue(el,graph.values[layer.id]);}else{apply(el,layer.keyframes,t);}if(layer.rig)window.applyCharacterRig(el,layer.rig,graph?.values[layer.id]?.rig_progress??t);});
  if(graph)window.drawConnections(camera,graph.connectors,graph.progress);
  if(["flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"].includes(scene.style)&&graph?.parts){
    for(const tr of graph.parts){
      const i=scene.layers.findIndex(l=>tr.part.startsWith(l.id+":"));
      const part=tr.part.slice(scene.layers[i].id.length+1);
      const n=[...elements[i].querySelectorAll("[data-visual-part]")].find(x=>x.getAttribute("data-visual-part")===part);
      if(!n)throw Error("Missing animated part");
      if(!n.hasAttribute("data-base-transform")) n.setAttribute("data-base-transform",n.getAttribute("transform")||"");
      n.setAttribute("transform",tr.transform+" "+n.getAttribute("data-base-transform"));
      if(tr.opacity!==null)n.style.opacity=String(tr.opacity);
    }
  }
  if(["flat_v2_3_8","flat_v2_3_9"].includes(scene.style)){
    if(scene.style==="flat_v2_3_9"){if(scene.execution_v241&&graph)groundExecution(graph);else groundActors(graph);routeByNodes(graph);}
    // Restore artist-authored transform before evaluating attachment to make
    // arbitrary frame seeking deterministic (including a released object).
    for(const a of scene.execution_v241?.attachments||scene.direction_v238?.attachments||[]){
      const n=taggedPart(a.child);
      if(scene.style==="flat_v2_3_9") n.ownerSVGElement.style.overflow="visible";
      if(!n.hasAttribute("data-attachment-base"))n.setAttribute("data-attachment-base",n.getAttribute("transform")||"");
      n.setAttribute("transform",n.getAttribute("data-attachment-base"));
    }
    for(const a of graph?.attachments||[]){
      const n=taggedPart(a.child), parent=taggedPart(a.parent);
      const inv=n.parentNode.getScreenCTM().inverse();
      const target=new DOMPoint(...screenPoint(parent,a.parent_anchor)).matrixTransform(inv);
      const current=new DOMPoint(...screenPoint(n,a.child_anchor)).matrixTransform(inv);
      n.setAttribute("transform",`translate(${target.x-current.x} ${target.y-current.y}) `+n.getAttribute("data-attachment-base"));
    }
  }
  if(["flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"].includes(scene.style))updateTethers();
  particles.forEach(({el,x,y,phase,config,size})=>{
    const progress=(phase+t)%1;
    const wrap=v=>((v%100)+100)%100;
    el.style.left=wrap(x+config.dx*progress)+"%";
    el.style.top=wrap(y+config.dy*progress)+"%";
    el.style.opacity=String(.2+.55*Math.sin(Math.PI*progress));
  });
  stage.style.opacity=scene.transition==="fade"?Math.min(1,t/.08):1;
};
window.renderBeat=function(beat,meta) {
  scene=beat.scene; camera.replaceChildren(); elements=[]; particles=[];
  for (const l of scene.layers) {
    const el=document.createElement("div"); el.className="layer";
    const [x,y,w,h]=l.box; Object.assign(el.style,{left:x+"%",top:y+"%",width:w+"%",height:h+"%"});
    const pivot=l.pivot??[50,50];el.style.transformOrigin=pivot[0]+"% "+pivot[1]+"%";
    if(l.kind==="particles"){
      let state=l.particles.seed>>>0;
      const random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
      for(let i=0;i<l.particles.count;i++){
        const dot=document.createElement("span"); const size=l.particles.size*(.5+random()*.5);
        Object.assign(dot.style,{position:"absolute",width:size+"%",aspectRatio:"1",borderRadius:"50%",background:l.particles.color,pointerEvents:"none"});
        el.append(dot); particles.push({el:dot,x:random()*100,y:random()*100,phase:random(),config:l.particles,size});
      }
    }
    else if(l.kind==="image") { const img=document.createElement("img"); img.src=l.url; img.alt=""; img.style.objectFit=l.fit??(l.role==="background"?"cover":"contain"); const focal=l.focal_point??[.5,.5];img.style.objectPosition=(focal[0]*100)+"% "+(focal[1]*100)+"%"; el.append(img); }
    else {const parsed=new DOMParser().parseFromString(l.svg,"image/svg+xml"); if(parsed.querySelector("parsererror"))throw Error("Invalid SVG"); const node=document.importNode(parsed.documentElement,true); if(node.localName!=="svg")throw Error("Expected SVG"); if(!node.namespaceURI)throw Error("SVG namespace required"); el.append(node);}
    camera.append(el); elements.push(el);
  }
  document.getElementById("label").textContent=scene.label||"";
  window.setProgress(meta.progress??0,meta.graph??null);
};
