"use strict";
// Render live connector geometry supplied by the aspect-aware scene evaluator.
window.drawConnections=function(camera,connectors,progress){
  let svg=camera.querySelector(":scope > .connections");
  if(!svg){svg=document.createElementNS("http://www.w3.org/2000/svg","svg");svg.setAttribute("class","connections");
    Object.assign(svg.style,{position:"absolute",inset:"0",width:"100%",height:"100%",pointerEvents:"none"});camera.append(svg);}
  const W=innerWidth,H=innerHeight;
  // Python evaluates at canonical full resolution; preserve geometry at draft scale.
  const canonicalW=W>H?1920:1080, canonicalH=W>H?1080:1920;
  svg.setAttribute("viewBox",`0 0 ${canonicalW} ${canonicalH}`);svg.replaceChildren();
  for(const c of connectors){
    const path=document.createElementNS(svg.namespaceURI,"polyline");
    path.setAttribute("points",c.points.map(p=>p.join(",")).join(" "));
    path.setAttribute("fill","none");path.setAttribute("stroke",c.kind==="flow"?"#44c8d6":c.kind==="rope"?"#e7cda4":"#f4b74c");
    path.setAttribute("stroke-width",c.kind==="rope"?"7":"5");path.setAttribute("stroke-linejoin","round");path.setAttribute("stroke-linecap","round");
    if(c.kind==="flow"){path.setAttribute("stroke-dasharray","14 10");path.setAttribute("stroke-dashoffset",String(-120*progress));}
    if(c.kind==="orbit"){path.setAttribute("stroke","#708ba9");path.setAttribute("stroke-width","3");path.setAttribute("stroke-dasharray","8 10");svg.prepend(path);continue;}
    if(c.kind==="chain"){
      path.setAttribute("stroke","#d3b77b");path.setAttribute("stroke-width","9");
      const links=path.cloneNode();links.setAttribute("stroke","#142b3a");links.setAttribute("stroke-width","3");
      links.setAttribute("stroke-dasharray","4 11");links.setAttribute("stroke-dashoffset",String(-c.phase));
      svg.append(path,links);
    } else svg.append(path);
  }
};
