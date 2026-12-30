"""V2.3.1 explicit part-level contracts and browser geometry evidence.

Authoring still requires independent factual and creative review. Bounds checks
are axis-aligned screen-space proxies, not an image recognizer or physics engine.
"""
import math
from xml.etree import ElementTree as ET
from itertools import combinations
from episode_schema import digest
from visual_intent import quote, nonempty

STANDARD = "flat_v2_3_1"
# Independent minimum visible part sets; custom classes remain extensible.
PROFILES = {
    "bicycle": {"front_wheel", "rear_wheel", "frame", "handlebar", "seat", "crank", "chain"},
    "person": {"head", "torso", "left_arm", "right_arm", "left_leg", "right_leg"},
    "lever": {"beam", "fulcrum", "load", "effort", "support"},
    "compound_pulley": {"fixed_block", "moving_block", "rope", "load", "support"},
    "tank": {"container", "surface", "liquid"},
    "orbit": {"center", "body", "light"},
    "building": {"wall", "roof", "opening", "floor"},
    "process": {"input", "transformation", "output"},
    "comparison": {"before", "after"},
    "diagram": {"subject"},
}
# Validators operate on parts tagged data-visual-part; selectors are never code.
def parts(scene):
    result = {}
    for layer in scene["layers"]:
        if layer["kind"] != "svg":
            continue
        for node in ET.fromstring(layer["svg"]).iter():
            name = node.get("data-visual-part")
            if name:
                key = layer["id"] + ":" + name
                if key in result:
                    raise ValueError("Duplicate visual part: "+key)
                if node.tag.split("}")[-1] not in {"g","path","rect","circle","ellipse","line","polyline","polygon"}:
                    raise ValueError("Visual part must identify SVG geometry")
                result[key] = node
    return result

def validate_contract(beat, artwork=False):
    s = beat["scene"]
    c = s.get("visual_contract")
    if not isinstance(c,dict) or set(c)!={"assemblies","checks","coverage","direction"}:
        raise ValueError("V2.3.1 visual_contract required")
    available = parts(s)
    if not available:
        raise ValueError("Tag actual visual geometry with data-visual-part")
    assemblies = c["assemblies"]
    if not isinstance(assemblies,list) or not assemblies:
        raise ValueError("Require complete visual assemblies")
    used = set()
    for a in assemblies:
        if set(a)!={"profile","parts","description"} or not nonempty(a["description"]):
            raise ValueError("Invalid assembly")
        roles = a["parts"]
        if not isinstance(roles,dict) or not roles or any(not nonempty(r) or p not in available for r,p in roles.items()):
            raise ValueError("Missing tagged assembly part")
        required = PROFILES.get(a["profile"])
        if required is None and a["profile"]!="custom":
            raise ValueError("Unknown assembly profile")
        if required and not required <= roles.keys():
            raise ValueError("Incomplete "+a["profile"]+" assembly: "+", ".join(sorted(required-roles.keys())))
        if len(set(roles.values())) != len(roles) and not (s.get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and a["profile"]=="orbit" and roles["center"]==roles["light"] and len(set(roles.values()))==len(roles)-1):
            raise ValueError("Distinct roles require distinct geometry")
        used.update(roles.values())
    # Every required graph entity needs at least one declared part, except
    # purely computed connector geometry which is covered by its endpoints.
    for lid in s["graph"]["entities"]:
        if not any(p.startswith(lid+":") for p in used):
            raise ValueError("Required entity has no assembly evidence: "+lid)
    # Mechanism profiles are inferred from the existing typed model, not only
    # from the author's choice of profile.
    profiles = {a["profile"] for a in assemblies}
    for m in s["graph"].get("models",[]):
        if m["kind"] in ("lever","orbit") and m["kind"] not in profiles:
            raise ValueError("Typed mechanism needs matching complete assembly")
    if not artwork and "compound pulley" in beat["text"].casefold() and "compound_pulley" not in profiles:
        raise ValueError("Narrated compound pulley requires fixed and moving block assembly")
    if not artwork and "bicycle" in beat["text"].casefold() and not profiles.intersection({"bicycle","diagram","comparison","process"}):
        raise ValueError("Narrated bicycle requires complete bicycle or explicitly abstract diagram")
    checks=c["checks"]
    if not isinstance(checks,list):
        raise ValueError("Invalid geometry checks")
    for check in checks:
        if not isinstance(check,dict) or set(check)!={"kind","a","b","value","tolerance","when"}:
            raise ValueError("Invalid geometry check")
        if check["kind"] not in ("contact","ground","separation","submersion","ratio_x","ratio_y") or check["a"] not in used or check["b"] not in used or check["a"]==check["b"]:
            raise ValueError("Invalid geometry check endpoints")
        if check["when"] not in ("all","end"):
            raise ValueError("Invalid check timing")
        for k in ("value","tolerance"):
            if type(check[k]) not in (int,float) or not math.isfinite(check[k]) or check[k]<0:
                raise ValueError("Invalid geometry threshold")
        if not 0 <= check["tolerance"] <= .05:
            raise ValueError("Geometry tolerance exceeds 5%")
        if check["kind"] in ("contact","ground","separation","submersion") and check["value"]>1:
            raise ValueError("Normalized value must be at most one")
        if check["kind"] in ("contact","ground") and (check["value"]!=0 or check["tolerance"]>.02):
            raise ValueError("Contact requires zero gap within 2% of short side")
    for a in assemblies:
        r=a["parts"]
        if a["profile"]=="lever" and not any(x["kind"]=="ground" and x["a"]==r["fulcrum"] and x["b"]==r["support"] and x["when"]=="all" for x in checks):
            raise ValueError("Lever fulcrum needs continuous physical support check")
        if a["profile"]=="orbit" and not any(x["kind"]=="separation" and {x["a"],x["b"]}=={r["center"],r["body"]} and x["when"]=="all" for x in checks):
            raise ValueError("Orbit needs non-overlapping center and body")
        if a["profile"]=="bicycle" and not any(x["kind"]=="separation" and {x["a"],x["b"]}=={r["front_wheel"],r["rear_wheel"]} for x in checks):
            raise ValueError("Bicycle needs two separated wheel geometries")
    direction=c["direction"]
    if not isinstance(direction,dict) or set(direction)!={"focal","viewpoint","staging","motion","continuity"} or any(not nonempty(v) for v in direction.values()):
        raise ValueError("Author focal, viewpoint, staging, motion and continuity direction")
    coverage=c["coverage"]
    from semantic_plan import editorial
    if not isinstance(coverage,list) or (not artwork and not coverage and not (s.get("style") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and editorial(beat))):
        raise ValueError("Require claim-to-visual coverage")
    if not artwork:
        seen=set()
        for item in coverage:
            if set(item)!={"claim_id","phrase","evidence","simplification"} or item["claim_id"] not in beat.get("claim_ids",[]) or not nonempty(item["evidence"]) or not nonempty(item["simplification"]):
                raise ValueError("Incomplete claim coverage")
            quote(beat["text"],item["phrase"]);seen.add(item["claim_id"])
        if seen!=set(beat.get("claim_ids",[])):
            raise ValueError("Every claim requires visual evidence")
    return used

# Browser samples actual SVG part bounding rectangles after CSS animation,
# including internal group transforms, artwork whitespace and camera movement.
BROWSER_SAMPLE = """() => {
  const out = {};
  elements.forEach((layer,i) => {
    for (const node of layer.querySelectorAll('[data-visual-part]')) {
      const b=node.getBoundingClientRect();
      let visible=true;
      for(let e=node;e;e=e.parentElement){
        const s=getComputedStyle(e);
        if(s.display==='none'||s.visibility==='hidden'||Number(s.opacity)<0.05){visible=false;break;}
      }
      out[scene.layers[i].id+':'+node.getAttribute('data-visual-part')] =
        {box:[b.left,b.top,b.right,b.bottom].map(x=>Math.round(x*1000)/1000),visible};
    }
  });
  if(["flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"].includes(scene.style)){
    const original=camera.style.transform;
    try {
      camera.style.transform="none";
      elements.forEach((layer,i)=>{
        for(const node of layer.querySelectorAll('[data-visual-part]')){
          const key=scene.layers[i].id+':'+node.getAttribute('data-visual-part');
          const b=node.getBoundingClientRect(), m=node.getScreenCTM();
          const shapes=[node,...node.querySelectorAll('path,rect,circle,ellipse,line,polyline,polygon')].filter(n=>n.localName!=="g");
          const painted=shapes.some(n=>{
            const s=getComputedStyle(n);
            return s.display!=="none"&&s.visibility!=="hidden"&&Number(s.opacity)>.05&&
              ((s.fill!=="none"&&Number(s.fillOpacity)>.05)||(s.stroke!=="none"&&Number(s.strokeOpacity)>.05&&parseFloat(s.strokeWidth)>0));
          });
          out[key].neutral=[b.left,b.top,b.right,b.bottom];
          out[key].matrix=m?[m.a,m.b,m.c,m.d,m.e,m.f]:[];
          if(scene.execution_v241 && /_(shin)$/.test(key)){
            const sole=solePoint(node);
            if(sole)out[key].sole=sole;
          }
          out[key].painted=painted;
          if(["flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"].includes(scene.style) && painted){
            // Hit test actual topmost painted geometry, not bounding boxes alone.
            // Temporarily restore SVG pointer events disabled by decorative CSS.
            const candidates=[...camera.querySelectorAll("svg path,svg rect,svg circle,svg ellipse,svg polygon,svg polyline,svg line")];
            const old=candidates.map(n=>n.style.pointerEvents);
            candidates.forEach(n=>n.style.pointerEvents="visiblePainted");
            let hits=0, total=0;
            if(scene.style==="flat_v2_3_9") camera.style.transform=original;
            const paintedBox=scene.style==="flat_v2_3_9"?node.getBoundingClientRect():b;
            try{
              for(let iy=0;iy<7;iy++)for(let ix=0;ix<7;ix++){
                const x=paintedBox.left+paintedBox.width*(ix+.5)/7,y=paintedBox.top+paintedBox.height*(iy+.5)/7;
                if(x<0||y<0||x>=innerWidth||y>=innerHeight)continue;
                const top=document.elementFromPoint(x,y);
                if(top&&(top===node||node.contains(top)))hits++;
                total++;
              }
            }finally{candidates.forEach((n,j)=>n.style.pointerEvents=old[j]);if(scene.style==="flat_v2_3_9")camera.style.transform="none";}
            out[key].paint_hits=hits;out[key].paint_probes=total;
          }
          if(!painted)out[key].visible=false;
        }
      });
    }finally{camera.style.transform=original;}
  }
  if(["flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"].includes(scene.style)){
    for(const t of scene.tethers||[]){
      const line=taggedPart(t.line);
      out[t.line].tether_ends=[1,2].map(i=>screenPoint(line,[Number(line.getAttribute("x"+i)),Number(line.getAttribute("y"+i))]));
      for(const k of ["a","b"]){
        const v=out[t[k].part];v.anchors=v.anchors||{};
        v.anchors[t.line+":"+k]=screenPoint(taggedPart(t[k].part),t[k].point);
        if(["flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"].includes(scene.style)&&t.markers?.[k]){const m=taggedPart(t.markers[k]);out[t.markers[k]].marker_center=screenPoint(m,[Number(m.getAttribute("cx")),Number(m.getAttribute("cy"))]);}
      }
    }
  }
  return out;
}"""

def sample_times(scene, schedule, elapsed=None, duration=None):
    ts={0,.15,.5,.9,1}
    for a,b in schedule.values():
        ts.update(max(0,min(1,a+(b-a)*i/8)) for i in range(9))
    for l in scene["layers"]:
        e=next((e for e in scene["graph"].get("events",[]) if l["id"] in e["layers"]),None)
        a,b=schedule[e["id"]] if e else (0,1)
        ts.update(a+(b-a)*k["t"] for k in l["keyframes"])
    if scene.get("style") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from behavior_validation import extra_times
        ts.update(extra_times(scene,schedule));ts.add(.65)
    if scene.get("style") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and elapsed is not None:
        from part_quality import caption_progresses
        ts.update(caption_progresses(elapsed,duration))
    if "execution_v241" in scene:
        from execution_v241 import attach_intervals
        for a,lo,hi in attach_intervals(scene,schedule):
            ts.update((lo,(lo+hi)/2,hi,max(0,lo-1e-6),max(0,hi-1e-6)))
        for a in scene["execution_v241"]["grounding"]:
            ts.update((a["from"],a["until"]))
    return sorted(ts)

def inspect_sample(scene, sample, width,height,t):
    issues=[]
    c=scene["visual_contract"]
    short=min(width,height)
    for assembly in c["assemblies"]:
        for p in assembly["parts"].values():
            v=sample.get(p)
            intentional_hidden=scene.get("style") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and any(x["kind"]=="conceal" and x["subject"]==p for x in scene.get("behaviors",[]))
            if not v or (t==1 and not v["visible"] and not intentional_hidden) or max(v["box"][2]-v["box"][0],v["box"][3]-v["box"][1])<2:
                issues.append("Missing or invisible rendered part "+p)
            if scene.get("style") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and v and v["visible"]:
                x0,y0,x1,y1=v["box"]
                from part_quality import extended_support
                if not extended_support(scene,p) and (x0<-.5 or y0<-.5 or x1>width+.5 or y1>height+.5): issues.append("Rendered part clipped: "+p)
                if not v.get("painted") or len(v.get("matrix",[]))!=6: issues.append("Part lacks painted geometry: "+p)
    for check in c["checks"]:
        if check["when"]=="end" and t<1:continue
        if any(p not in sample or not sample[p]["visible"] for p in (check["a"],check["b"])):
            issues.append("Invisible geometry check endpoint");continue
        a,b=(sample[p]["box"] for p in (check["a"],check["b"]))
        dx=max(0,a[0]-b[2],b[0]-a[2]);dy=max(0,a[1]-b[3],b[1]-a[3])
        gap=math.hypot(dx,dy)/short
        k=check["kind"];v=check["value"];tol=check["tolerance"]
        if k=="contact": passed=gap<=tol
        elif k=="ground":
            from part_quality import extended_support
            if scene.get("style")=="flat_v2_3_9" and extended_support(scene,check["b"]):
                actor=check["a"].split(":")[0]
                feet=[sample.get(actor+":"+side+"_shin") for side in ("left","right")]
                feet=[f["neutral"] for f in feet if f and f["visible"]]
                floor=sample[check["b"]]["neutral"]
                current=[r for r in scene.get("execution_v241",{}).get("grounding",[]) if r["actor"]==actor and r["support"]==check["b"]]
                if current:
                    soles=[f.get("sole") for side in ("left","right") if (f:=sample.get(actor+":"+side+"_shin")) and f.get("visible")]
                    soles=[p for p in soles if p is not None]
                    passed=(bool(soles) and any(abs(y-floor[1])<=tol*short and floor[0]<=x<=floor[2] for x,y in soles) and max(y for x,y in soles)<=floor[1]+tol*short)
                elif feet:
                    # A walking actor needs one planted foot, never both feet fixed.
                    passed=(any(abs(f[3]-floor[1])/short<=tol and min(f[2],floor[2])>max(f[0],floor[0]) for f in feet)
                            and max(f[3] for f in feet)<=floor[1]+tol*short)
                else:passed=abs(a[3]-b[1])/short<=tol and min(a[2],b[2])>max(a[0],b[0])
            else:passed=abs(a[3]-b[1])/short<=tol and min(a[2],b[2])>max(a[0],b[0])
        elif k=="separation": passed=gap+tol>=v and (dx>0 or dy>0)
        elif k=="submersion":
            # Only for a rectangular, axis-aligned cross-section and horizontal
            # surface. For arbitrary shapes use separately reviewed measured geometry.
            h=a[3]-a[1]; surface=(b[1]+b[3])/2
            passed=h>0 and abs(max(0,min(1,(a[3]-surface)/h))-v)<=tol
        else:
            i=0 if k=="ratio_x" else 1
            den=b[i+2]-b[i]
            passed=den>0 and abs((a[i+2]-a[i])/den-v)<=tol
        if not passed:issues.append(f"{k} failed: {check['a']} / {check['b']}")
    if scene.get("style") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from tether import evidence
        issues.extend(evidence(scene,sample,width,height))
    return sorted(set(issues))

def brief():
    return {"profiles":{k:sorted(v) for k,v in PROFILES.items()},
            "parts":"Tag real SVG geometry with data-visual-part; bind profile roles to layer:part.",
            "checks":"Declare contact, separation, submersion or ratio_x/ratio_y checks on visible geometry.",
            "coverage":"Every claim ID: unique spoken phrase, visible result, caveats/simplification.",
            "direction":"Focal point, viewpoint, staging, motion choreography and continuity."}
