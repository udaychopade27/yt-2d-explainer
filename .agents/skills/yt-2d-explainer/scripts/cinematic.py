"""Opt-in, offline cinematic scene contract. No provider calls or generated approvals."""
import math
from pathlib import Path
from xml.etree import ElementTree as ET
from episode_schema import required_text, digest
from render_safety import asset_path, validate_svg

PROFILE = "cinematic_v2"
SHOTS = {"establishing", "closeup", "character", "cutaway", "comparison", "mechanism", "reveal"}
TEMPLATE = Path(__file__).resolve().parents[1]/"templates"/"scene_cinematic.html"
ENGINE = TEMPLATE.with_name("animation_engine.js")
RIG = TEMPLATE.with_name("character_rig.js")

def number(v, lo, hi):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError(f"Expected finite number in {lo}..{hi}")
    return v

def keyframes(frames):
    if not isinstance(frames,list) or not 2 <= len(frames) <= 24:
        raise ValueError("Require 2..24 animation keyframes")
    last=-1
    for f in frames:
        if not isinstance(f,dict) or set(f)-{"t","x","y","scale","rotation","opacity"}:
            raise ValueError("Unknown keyframe property")
        t=number(f.get("t"),0,1)
        if t<=last: raise ValueError("Keyframes must be strictly ordered")
        last=t
        for k,lo,hi,default in (("x",-100,100,0),("y",-100,100,0),("scale",.1,5,1),("rotation",-360,360,0),("opacity",0,1,1)):
            number(f.get(k,default),lo,hi)
    if frames[0]["t"]!=0 or frames[-1]["t"]!=1:
        raise ValueError("Keyframes must span 0..1")

def svg_subject(svg, *, supporting=False):
    validate_svg(svg)
    root=ET.fromstring(svg)
    # Deliberately conservative heuristic: rectangles, circles and text alone
    # aren't enough evidence of a physical subject. Human review is still needed.
    shapes=[e for e in root.iter() if e.tag.split("}")[-1] in ("path","polygon","polyline","ellipse")]
    if root.tag != "{http://www.w3.org/2000/svg}svg" or not root.get("viewBox") or (not supporting and len(shapes)<2):
        raise ValueError("Object SVG requires viewBox and at least two object geometry elements")

def validate_scene(beat, root=None):
    scene=beat.get("scene")
    if not isinstance(scene,dict): raise ValueError("Cinematic scene required")
    for k in ("subject","environment","action","visual_intent","continuity","transition"):
        required_text(scene,k)
    if scene.get("shot") not in SHOTS: raise ValueError("Unknown shot")
    if scene["transition"] not in ("cut","fade"): raise ValueError("Unsupported transition")
    flat=scene.get("style") in ("flat_v2_1","flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9")
    if flat and scene.get("aspect") not in ("9:16","16:9"): raise ValueError("Flat scene requires native aspect")
    layers=scene.get("layers")
    if not isinstance(layers,list) or not 1<=len(layers)<=12: raise ValueError("Require 1..12 layers")
    ids=set(); subjects=0
    for layer in layers:
        if not isinstance(layer,dict): raise ValueError("Invalid layer")
        lid=required_text(layer,"id")
        if lid in ids: raise ValueError("Duplicate layer")
        ids.add(lid)
        role=layer.get("role")
        if role not in ("background","subject","foreground","effect"): raise ValueError("Invalid layer role")
        box=layer.get("box")
        if not isinstance(box,list) or len(box)!=4: raise ValueError("Require normalized layer box")
        x,y,w,h=box
        number(x,0,100); number(y,0,100); number(w,1,100); number(h,1,100)
        if x+w>100 or y+h>100: raise ValueError("Layer box outside stage")
        if role=="subject":
            subjects+=1
            if w*h<(100 if scene.get("style") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") else 500): raise ValueError("Subject too small for cinematic scene")
        if "pan_depth" in layer:
            if scene.get("style") not in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") or role not in ("background","foreground"):raise ValueError("Depth pan reserved for decorative layers")
            number(layer["pan_depth"],0,1.5)
        pivot=layer.get("pivot",[50,50])
        if not isinstance(pivot,list) or len(pivot)!=2: raise ValueError("Invalid layer pivot")
        for val in pivot: number(val,0,100)
        kind=layer.get("kind")
        if "rig" in layer and (kind!="svg" or layer["rig"] not in ("idle","walk","reach","react","hold")): raise ValueError("Invalid character rig")
        if kind=="image":
            if layer.get("fit","cover" if role=="background" else "contain") not in ("cover","contain"): raise ValueError("Unknown raster fit")
            focal=layer.get("focal_point",[.5,.5])
            if not isinstance(focal,list) or len(focal)!=2: raise ValueError("Invalid focal point")
            for val in focal: number(val,0,1)
            if "protected_box" in layer:
                rect=layer["protected_box"]
                if not isinstance(rect,list) or len(rect)!=4: raise ValueError("Invalid protected region")
                px,py,pw,ph=rect
                for val in rect: number(val,0,1)
                if pw<=0 or ph<=0 or px+pw>1 or py+ph>1: raise ValueError("Invalid protected region")
            path=required_text(layer,"asset")
            if Path(path).is_absolute() or "\\" in path or ":" in path or ".." in Path(path).parts or Path(path).suffix.lower() not in (".png",".jpg",".jpeg",".webp"):
                raise ValueError("Use project-local raster artwork")
            if root is not None:
                from PIL import Image, ImageStat
                with Image.open(asset_path(root,path)) as im:
                    if flat:
                        from flat_quality import crop_issues
                        issues=crop_issues(layer,im.size,scene["aspect"])
                        if issues: raise ValueError("; ".join(issues))
                    if min(im.size)<64: raise ValueError("Asset too small")
                    sample=im.convert("RGBA").resize((64,64))
                    if sample.getchannel("A").getextrema()[1]==0 or max(ImageStat.Stat(sample.convert("RGB")).stddev)<3:
                        raise ValueError("Blank or low-detail asset")
        elif kind=="svg":
            svg=required_text(layer,"svg")
            native=scene.get("style") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and layer.get("library_asset")=="prop/native_support"
            if native:
                from illustration_v237 import support
                if svg!=support(box,scene["aspect"]):raise ValueError("Invalid native support geometry")
            supporting=native or (scene.get("style") in ("flat_v2_3_8","flat_v2_3_9") and role!="subject")
            svg_subject(svg,supporting=supporting)
            if native and role=="subject":subjects-=1
            if "rig" in layer:
                node=ET.fromstring(layer["svg"])
                parts=[e.get("data-part") for e in node.iter() if e.get("data-part")]
                if scene.get("style") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and "character_identity" in layer:
                    from character_v234 import actor
                    if layer["svg"]!=actor(layer["character_identity"],layer.get("expression","neutral"),revised=scene.get("style") in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9")):raise ValueError("Changed character design or rig geometry")
                elif sorted(parts)!=sorted(["leg-left","leg-right","arm-left","arm-right","head"]): raise ValueError("Rig requires exactly five named character parts")
            if flat and role=="background":
                vb=ET.fromstring(layer["svg"]).get("viewBox","").split()
                try:
                    _,_,vw,vh=map(float,vb); aw,ah=map(int,scene["aspect"].split(":"))
                    if min(vw,vh)<=0 or abs(math.log((vw/vh)/(aw*w/(ah*h))))>.12: raise ValueError()
                except (ValueError,ZeroDivisionError): raise ValueError("Flat vector background must match native layer aspect")
        elif kind=="particles":
            if role!="effect": raise ValueError("Particles may only be effects, not primary subjects")
            effect=layer.get("particles")
            if not isinstance(effect,dict) or set(effect)!={"count","seed","color","size","dx","dy"}: raise ValueError("Invalid particle parameters")
            if type(effect["count"]) is not int or not 1<=effect["count"]<=80 or type(effect["seed"]) is not int or not 0<=effect["seed"]<=2**32-1: raise ValueError("Invalid particle count or seed")
            import re
            if not isinstance(effect["color"],str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",effect["color"]): raise ValueError("Particle color must be hex")
            number(effect["size"],.3,8); number(effect["dx"],-100,100); number(effect["dy"],-100,100)
        else: raise ValueError("Unsupported layer kind")
        keyframes(layer.get("keyframes"))
    if scene.get("style") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and not any(l["role"]=="subject" and l.get("library_asset")!="prop/native_support" and l["box"][2]*l["box"][3]>=500 for l in layers): raise ValueError("Require one dominant subject")
    if not subjects: raise ValueError("Require visible physical subject")
    keyframes(scene.get("camera"))
    label=scene.get("label","")
    if not isinstance(label,str) or len(label.split())>5 or len(label)>48: raise ValueError("Keep optional label concise")
    if scene.get("style") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        if scene.get("caption_position","bottom") not in ("top","bottom"): raise ValueError("Invalid caption placement")
        from scene_graph import validate_graph
        validate_graph(beat, artwork=beat.get("id")=="art" and "text" not in beat)
    if scene.get("style") in ("flat_v2_3","flat_v2_3_1") and not (beat.get("id")=="art" and "text" not in beat):
        from visual_intent import validate_intent
        validate_intent(beat)
    if scene.get("style") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from visual_contract import validate_contract
        validate_contract(beat, artwork=beat.get("id")=="art" and "text" not in beat)
    if scene.get("style") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and not (beat.get("id")=="art" and "text" not in beat):
        from behavior_validation import validate_behavior
        validate_behavior(beat)
        if scene["style"] in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            from creative_v333 import validate
            validate(beat)
    if scene.get("style") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from tether import validate_tethers
        validate_tethers(scene)
        if not (beat.get("id")=="art" and "text" not in beat):
            from creative_v234 import validate_scene as validate_editorial
            validate_editorial(beat)
    if scene.get("style") in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and not (beat.get("id")=="art" and "text" not in beat):
        from creative_v235 import validate_scene as validate_story
        validate_story(beat)
        if scene["style"] in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            from creative_v236 import validate_scene as validate_narrative
            validate_narrative(beat)
        if scene["style"] in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            from creative_v237 import validate_scene as validate_actions
            validate_actions(beat)
        if scene["style"] in ("flat_v2_3_8","flat_v2_3_9"):
            from creative_v238 import validate_scene as validate_v238
            validate_v238(beat)
        if scene["style"]=="flat_v2_3_9":
            from creative_v239 import validate_scene as validate_v239
            validate_v239(beat)
    return scene

def asset_paths(beats):
    return {l["asset"] for b in beats if b.get("visual_type")=="CINEMATIC" for l in b["scene"]["layers"] if l["kind"]=="image"}

def template_for(beats, legacy):
    types={b.get("visual_type")=="CINEMATIC" for b in beats}
    if len(types)>1: raise ValueError("Do not mix legacy and cinematic beats")
    return TEMPLATE if True in types else legacy

def payload(beat, root):
    if beat.get("visual_type")!="CINEMATIC": return beat
    validate_scene(beat,root)
    scene=beat["scene"]
    return {**beat,"scene":{**scene,"layers":[{**l,**({"url":asset_path(root,l["asset"]).as_uri()} if l["kind"]=="image" else {})} for l in scene["layers"]]}}

def storyboard(episode):
    """Draft a shot brief from existing narration; actual artwork/actions are authored."""
    return {"status":"needs_editor_and_assets","episode_sha256":digest(episode),"aspect":episode["aspect"],
            "beats":[{"id":b["id"],"narration":b["text"],"claim_ids":b["claim_ids"],
                      "shot_suggestion":"establishing" if i==0 else "reveal" if b.get("role")=="payoff" else "mechanism",
                      "required_fields":["subject","environment","action","visual_intent","continuity","transition","layers","camera"],
                      "visual_intent_v2_3":__import__("visual_intent").brief(),
                      "visual_contract_v2_3_1":__import__("visual_contract").brief(),
                      "connected_v2_2":{"required_for_new_projects":["graph","caption_position"],"entities":"List every essential subject by layer ID","events":"Map unique spoken phrases to animated roles, action and observable result","relations":"Declare contact anchors and supported models when relevant","static_reason":"Explain any intentionally static shot"},
                      "asset_instruction":"Create or reuse approved aspect-specific artwork; no text-card fallback.",
                      "shot_brief":{"environment":"Author concrete location and lighting","subject":"Author recognizable physical subject","action":"Show the narrated event or mechanism","composition":"Specify native aspect, focal point and caption-safe region","continuity":"Reference approved character/environment assets","motion":"Specify layered positions and keyframes at narration-relative times"},
                      "budget":{"paid_generation_allowed":False,"fallback":"approved local art or original object SVG, otherwise blocked"}}
                     for i,b in enumerate(episode["beats"])]}
