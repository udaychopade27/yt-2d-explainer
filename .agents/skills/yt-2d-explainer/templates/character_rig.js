"use strict";
// Deterministic articulation of original flat-vector limbs, not a skeletal solver.
window.applyCharacterRig=function(el,mode,t){
  const wave=Math.sin(2*Math.PI*t), walk=Math.sin(4*Math.PI*t);
  // V2.3.4 character-specific anchors; older characters use original rig below.
  if(el.querySelector("[data-rig-joint]")){
    const reach=Math.sin(Math.PI*t), swing=mode==="walk"?walk:0;
    const angles={left_hip:20*swing,right_hip:-20*swing,
      left_knee:Math.max(0,-24*swing),right_knee:Math.max(0,24*swing),
      left_shoulder:mode==="reach"?-40*reach:mode==="react"?-24*reach:-15*swing,
      right_shoulder:mode==="reach"?12*reach:mode==="react"?24*reach:15*swing,
      left_elbow:mode==="reach"?-30*reach:mode==="react"?-15*reach:0,
      right_elbow:mode==="react"?15*reach:0,head:mode==="hold"?0:3*wave};
    el.querySelectorAll("[data-rig-joint]").forEach(n=>{
      const a=angles[n.getAttribute("data-rig-joint")]||0;
      n.setAttribute("transform", "rotate("+a+" "+n.getAttribute("data-joint-x")+" "+n.getAttribute("data-joint-y")+")");
    });
    el.querySelectorAll("[data-actor-eyes]").forEach(n=>n.style.opacity=(t>.46&&t<.49)?"0":"1");
    return;
  }

  const angles=mode==="hold"?[0,0,0,0,0]:mode==="walk"?[24*walk,-24*walk,-18*walk,18*walk,3*wave]:
    mode==="reach"?[0,0,-25*Math.sin(Math.PI*t),3*wave,5*Math.sin(Math.PI*t)]:
    mode==="react"?[0,0,18*Math.sin(Math.PI*t),-18*Math.sin(Math.PI*t),-7*wave]:[0,0,2*wave,-2*wave,2*wave];
  const parts=[["leg-left",44,65],["leg-right",56,65],["arm-left",36,47],["arm-right",64,47],["head",50,34]];
  parts.forEach(([name,x,y],i)=>{const part=el.querySelector('[data-part="'+name+'"]');if(part)part.setAttribute("transform","rotate("+angles[i]+" "+x+" "+y+")");});
};
