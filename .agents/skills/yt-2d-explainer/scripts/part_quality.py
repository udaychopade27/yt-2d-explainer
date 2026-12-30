"""V2.3.4 sampled, time-aligned critical-part and caption bounds.

Bounding rectangles are conservative geometric evidence, not semantic image
recognition. A full-canvas layer is never itself a protected subject.
"""
import math
from episode_schema import digest

def caption_progresses(elapsed, duration):
    if duration <= 0:
        raise ValueError("Invalid duration")
    return [(n/4-elapsed)/duration for n in range(max(0,math.ceil(elapsed*4)),math.ceil((elapsed+duration)*4))
            if elapsed<=n/4<elapsed+duration]

def protected(scene):
    return set(scene.get("entity_parts",{}).values()) | {
        p for a in scene["visual_contract"]["assemblies"] for p in a["parts"].values()}

def extended_support(scene, part):
    """Only a non-semantic background used as the ground plane may extend off-screen."""
    if scene.get("style") != "flat_v2_3_9" or part in scene.get("entity_parts",{}).values():
        return False
    layer=next((l for l in scene["layers"] if l["id"]==part.split(":")[0]),{})
    checks=scene["visual_contract"]["checks"]
    return (layer.get("role")=="background" and
            any(c["kind"]=="ground" and c["b"]==part for c in checks) and
            all(c["kind"]=="ground" and c["b"]==part for c in checks if part in (c["a"],c["b"])))

def issues_for_sample(scene, parts, width, height, mask=None):
    from connected_quality import overlaps
    issues=[]
    for part in sorted(protected(scene)):
        value=parts.get(part)
        if not value:
            issues.append(part+" missing rendered geometry"); continue
        if not value["visible"]:
            continue # behavior evidence independently verifies intentional visibility
        box=value["box"]
        if len(box)!=4 or any(not math.isfinite(v) for v in box):
            issues.append(part+" invalid rendered bounds"); continue
        if extended_support(scene,part):continue
        x0,y0,x1,y1=box
        if x0<-.5 or y0<-.5 or x1>width+.5 or y1>height+.5:
            issues.append(part+" leaves rendered viewport")
        norm=[x0/width,y0/height,x1/width,y1/height]
        if mask and overlaps(norm,mask):
            issues.append(part+" intersects sampled rendered caption")
    return issues

def check_beat(beat, geometry, elapsed, duration, masks, windows):
    from visual_contract import sample_times
    s=beat["scene"]; width,height=(1080,1920) if s["aspect"]=="9:16" else (1920,1080)
    expected=sample_times(s,windows,elapsed,duration)
    if (geometry.get("beat_sha256")!=digest(beat) or
        (geometry.get("width"),geometry.get("height"))!=(width,height) or
        geometry.get("timing")!=[elapsed,duration] or
        [x["progress"] for x in geometry["samples"]]!=expected):
        raise ValueError("Stale or incomplete time-aligned geometry: "+beat["id"])
    by_progress={x["progress"]:x["parts"] for x in geometry["samples"]}
    issues=set()
    for sample in geometry["samples"]:
        issues.update(issues_for_sample(s,sample["parts"],width,height))
    count=0
    for t,mask in masks:
        if elapsed<=t<elapsed+duration:
            progress=(t-elapsed)/duration
            if progress not in by_progress:
                raise ValueError("No exact caption-time geometry sample")
            count+=1
            issues.update(issues_for_sample(s,by_progress[progress],width,height,mask))
    return sorted(issues),count

def focal_geometry(scene, sample, ref):
    """Measure the actor's actual visible silhouette for non-detail framing.
    Acting joint remains the semantic evidence; do not enlarge genuine detail shots.
    """
    pieces=sample["parts"]; item=pieces.get(ref)
    if scene.get("style")!="flat_v2_3_9" or scene["editorial_shot"]["kind"] in {"detail","cutaway"}:
        return item
    layer=ref.split(":")[0]
    if not any(l["id"]==layer and "character_identity" in l for l in scene["layers"]):return item
    visible=[p for k,p in pieces.items() if k.startswith(layer+":") and p.get("visible") and p.get("paint_hits",0)>0]
    if not visible:return item
    boxes=[p["box"] for p in visible]
    return {"box":[min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)],"visible":True,"painted":True,"paint_hits":sum(p["paint_hits"] for p in visible)}
