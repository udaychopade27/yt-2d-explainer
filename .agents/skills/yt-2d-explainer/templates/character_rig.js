"use strict";
// Deterministic articulation of original flat-vector limbs, not a skeletal solver.
window.applyCharacterRig=function(el,mode,t){
  const wave=Math.sin(2*Math.PI*t), walk=Math.sin(4*Math.PI*t);
  const angles=mode==="hold"?[0,0,0,0,0]:mode==="walk"?[24*walk,-24*walk,-18*walk,18*walk,3*wave]:
    mode==="reach"?[0,0,-25*Math.sin(Math.PI*t),3*wave,5*Math.sin(Math.PI*t)]:
    mode==="react"?[0,0,18*Math.sin(Math.PI*t),-18*Math.sin(Math.PI*t),-7*wave]:[0,0,2*wave,-2*wave,2*wave];
  const parts=[["leg-left",44,65],["leg-right",56,65],["arm-left",36,47],["arm-right",64,47],["head",50,34]];
  parts.forEach(([name,x,y],i)=>{const part=el.querySelector('[data-part="'+name+'"]');if(part)part.setAttribute("transform","rotate("+angles[i]+" "+x+" "+y+")");});
};
