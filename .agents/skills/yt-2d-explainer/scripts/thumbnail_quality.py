"""Offline thumbnail quality and composition; no inferred CTR."""
from PIL import Image, ImageDraw, ImageFont, ImageOps
from render_safety import asset_path
from visual_quality import pixels, detail, distance

def audit_sources(variants, project, *, connected=False):
    issues=[]; seen=[]
    for i,v in enumerate(variants,1):
        for rel in v["images"]:
            image=pixels(asset_path(project,rel))
            if detail(image)<5: issues.append(f"Variant {i}: blank/low-detail source")
            if any(distance(image,old)<.035 for old in seen): issues.append(f"Variant {i}: reused or near-identical source art")
            seen.append(image)
        focal=v.get("focal_points",[[.5,.5]]*len(v["images"]))
        if not isinstance(focal,list) or len(focal)!=len(v["images"]) or any(not isinstance(p,list) or len(p)!=2 or any(type(x) not in (int,float) or not 0<=x<=1 for x in p) for p in focal):
            issues.append(f"Variant {i}: invalid focal_points")
        if connected and "protected_boxes" not in v: issues.append(f"Variant {i}: protected subject boxes required")
        if "protected_boxes" in v:
            boxes=v["protected_boxes"]
            if not isinstance(boxes,list) or len(boxes)!=len(v["images"]):
                issues.append(f"Variant {i}: protected_boxes must match artwork count")
            elif isinstance(focal,list) and len(focal)==len(boxes) and all(isinstance(p,list) and len(p)==2 and all(type(x) in (int,float) and 0<=x<=1 for x in p) for p in focal):
                from flat_quality import crop_issues
                for rel,box,point in zip(v["images"],boxes,focal):
                    if not isinstance(box,list) or len(box)!=4 or any(type(x) not in (int,float) or not 0<=x<=1 for x in box) or box[2]<=0 or box[3]<=0 or box[0]+box[2]>1 or box[1]+box[3]>1:
                        issues.append(f"Variant {i}: invalid protected box");continue
                    with Image.open(asset_path(project,rel)) as src:
                        layer={"box":[0,0,50 if v["layout"]=="split" else 100,100],"role":"background","focal_point":point,"protected_box":box}
                        issues.extend(f"Variant {i}: {msg}" for msg in crop_issues(layer,src.size,"16:9"))
                        if connected:
                            from flat_quality import coverage
                            x,y,w,h=coverage(layer,src.size,"16:9");px,py,pw,ph=box
                            if px<x-1e-6 or py<y-1e-6 or px+pw>x+w+1e-6 or py+ph>y+h+1e-6: issues.append(f"Variant {i}: protected subject clipped")
        if v.get("text_position","bottom") not in ("bottom","top"): issues.append(f"Variant {i}: unsupported text position")
    return issues

def audit_outputs(paths):
    images=[]; issues=[]
    for p in paths:
        im=pixels(p)
        if detail(im)<8: issues.append(f"{p.name}: low-detail composition")
        if any(distance(im,old)<.035 for old in images): issues.append(f"{p.name}: near-identical output")
        images.append(im)
    return issues

def compose(v,project,font_path, *, connected=False):
    """Full-bleed focal point crop, optional real split, adaptive lower/upper gradient."""
    canvas=Image.new("RGB",(1280,720))
    split=v["layout"]=="split"
    for i,(rel,focus) in enumerate(zip(v["images"],v.get("focal_points",[[.5,.5]]*len(v["images"])))):
        with Image.open(asset_path(project,rel)) as src:
            piece=ImageOps.fit(src.convert("RGB"),(640 if split else 1280,720),centering=tuple(focus))
            canvas.paste(piece,(640*i if split else 0,0))
    overlay=Image.new("RGBA",canvas.size); draw=ImageDraw.Draw(overlay)
    top=v.get("text_position","bottom")=="top"
    for y in range(240):
        alpha=round(185*(1-y/240))
        yy=y if top else 719-y
        draw.line((0,yy,1279,yy),fill=(0,0,0,alpha))
    canvas=Image.alpha_composite(canvas.convert("RGBA"),overlay).convert("RGB")
    draw=ImageDraw.Draw(canvas)
    text=v["thumbnail_text"]
    for size in range(108,55,-2):
        font=ImageFont.truetype(str(font_path),size)
        if draw.textlength(text,font=font)<=1180: break
    else: raise ValueError("Thumbnail copy too long for mobile")
    y=34 if top else 720-size-56
    if connected:
        from flat_quality import coverage
        from connected_quality import overlaps
        tb=draw.textbbox((640,y),text,font=font,anchor="ma",stroke_width=6)
        for i,(rel,box,focus) in enumerate(zip(v["images"],v["protected_boxes"],v.get("focal_points",[[.5,.5]]*len(v["images"])))):
            with Image.open(asset_path(project,rel)) as src:
                layer={"box":[0,0,50 if split else 100,100],"focal_point":focus}
                x0,y0,cw,ch=coverage(layer,src.size,"16:9")
                px,py,pw,ph=box;panel=640 if split else 1280
                rect=[(px-x0)/cw*panel+i*panel,(py-y0)/ch*720,(px+pw-x0)/cw*panel+i*panel,(py+ph-y0)/ch*720]
                if overlaps(rect,tb): raise ValueError("Thumbnail text overlaps protected subject")
    draw.text((640,y),text,font=font,anchor="ma",fill="#f2b23e",stroke_width=6,stroke_fill="#07111f")
    return canvas

def check_rendered_protection(scene, sample, size, box):
    from part_quality import protected
    px,py,pw,ph=box
    for part in protected(scene):
        v=sample["parts"][part]
        if not v["visible"]:continue
        x0,y0,x1,y1=v["box"];w,h=size
        if x0/w<px-.002 or y0/h<py-.002 or x1/w>px+pw+.002 or y1/h>py+ph+.002:
            raise ValueError("Thumbnail declared protection omits actual subject")

def audit_v231_art(variants,project,standard=None):
    """Require validated connected art exports, not disconnected arbitrary PNGs."""
    from episode_schema import load,digest
    from release_manifest import sha
    from cinematic import validate_scene
    from visual_contract import inspect_sample,sample_times
    from pathlib import Path
    issues=[]; past=set(); sources=set()
    if standard in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        history=Path(project)/"growth_v2/history.json"
        if history.exists():
            for row in load(history).get("videos",[]):past.update(row.get("thumbnail_source_sha256",[]))
    for variant in variants:
        for image_index,rel in enumerate(variant["images"]):
            try:
                image=asset_path(project,rel)
                proof=load(asset_path(project,str(Path(rel).with_suffix(".proof.json"))))
                b=proof["beat"]; scene=b["scene"]; g=proof["geometry"]
                if proof["image_sha256"]!=sha(image) or scene["style"] not in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") or g["beat_sha256"]!=digest(b):
                    raise ValueError("Stale art proof")
                if standard in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
                    if scene["style"]!=standard or proof.get("export_progress")!=.65:raise ValueError("V2.3.2 native art proof at export time required")
                    h=sha(image)
                    if h in past or h in sources:raise ValueError("Reused thumbnail source")
                    sources.add(h)
                validate_scene(b,project)
                size=(1080,1920) if scene["aspect"]=="9:16" else (1920,1080)
                schedule={e["id"]:[0,1] for e in scene["graph"].get("events",[])}
                if (g["width"],g["height"])!=size or [x["progress"] for x in g["samples"]]!=sample_times(scene,schedule):
                    raise ValueError("Incomplete art proof")
                if standard in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
                    sample=next(x for x in g["samples"] if x["progress"]==.65)
                    check_rendered_protection(scene,sample,size,variant["protected_boxes"][image_index])
                if any(inspect_sample(scene,x["parts"],*size,x["progress"]) for x in g["samples"]):
                    raise ValueError("Invalid connected thumbnail geometry")
            except (ValueError,TypeError,KeyError,OSError) as e:
                issues.append(f"{rel}: {e}")
    if standard in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        if standard in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            from thumbnail_history_v235 import audit
        else:
            from thumbnail_history import audit
        issues.extend(audit(variants,project))
    return issues
