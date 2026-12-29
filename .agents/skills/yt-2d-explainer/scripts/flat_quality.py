"""V2.1 native layouts and conservative structural review proxies."""
import math
from episode_schema import digest

def coverage(layer, image_size, aspect):
    """Visible normalized source rectangle for CSS object-fit cover/position."""
    w,h=image_size; aw,ah=map(int,aspect.split(":")); box=layer["box"]
    target=aw*box[2]/(ah*box[3]); source=w/h
    vw,vh=(target/source,1) if source>target else (1,source/target)
    fx,fy=layer.get("focal_point",[.5,.5])
    return ((1-vw)*fx,(1-vh)*fy,vw,vh)

def crop_issues(layer,size,aspect):
    if layer.get("fit","cover" if layer["role"]=="background" else "contain")=="contain": return []
    x,y,w,h=coverage(layer,size,aspect)
    if w>=.9 and h>=.9: return []
    protected=layer.get("protected_box")
    if protected is None: return ["Cover crop removes >10% of source; use native artwork or declare protected region"]
    px,py,pw,ph=protected
    if px<x-1e-6 or py<y-1e-6 or px+pw>x+w+1e-6 or py+ph>y+h+1e-6: return ["Cover crop clips protected subject"]
    return []

def structural_warnings(beats):
    warnings=[]; previous=None; run=0
    for beat in beats:
        s=beat.get("scene",{})
        if s.get("style") not in ("flat_v2_1","flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): continue
        bg=tuple(digest(l.get("svg",l.get("asset",""))) for l in s["layers"] if l["role"]=="background")
        signature=(bg,s["shot"]) if s["style"]=="flat_v2_1" else (bg,tuple((tuple(l["box"]),l.get("library_asset",l["id"])) for l in s["layers"] if l["role"]=="subject"),digest(s["camera"]))
        run=run+1 if signature==previous else 1; previous=signature
        if run>=3: warnings.append(f"{beat['id']}: repeated background/framing for {run} consecutive shots")
        def moves(l):
            frames=l["keyframes"]
            normalized=[tuple(f.get(k,d) for k,d in (("x",0),("y",0),("scale",1),("rotation",0),("opacity",1))) for f in frames]
            return len(set(normalized))>1 or l.get("rig") in ("walk","reach","react")
        primary=any(moves(l) for l in s["layers"] if l["role"]=="subject") or (s["style"] in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and bool(s.get("behaviors")))
        if s["style"]=="flat_v2_1" and s["aspect"]=="9:16" and any(l["role"]=="subject" and l["box"][1]+l["box"][3]>76 and l["box"][1]<85 for l in s["layers"]): warnings.append(f"{beat['id']}: subject may intersect caption zone; inspect actual captioned draft")
        if not primary and not s.get("graph",{}).get("static_reason"): warnings.append(f"{beat['id']}: no independent primary-subject action; confirm explanatory value")
    return warnings
