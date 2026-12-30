"""Local asset containment, SVG allowlist, timing and preview fingerprints."""
import math
from pathlib import Path
from xml.etree import ElementTree as ET
from episode_schema import digest
import hashlib

def asset_path(root, value):
    root = Path(root).resolve()
    p = (root / value).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError("Missing or out-of-project asset")
    return p

def validate_svg(value):
    if "<!" in value or "<?" in value:
        raise ValueError("SVG declarations prohibited")
    try: root = ET.fromstring(value)
    except ET.ParseError as exc: raise ValueError("Invalid SVG XML") from exc
    allowed = {"svg","g","path","rect","circle","ellipse","line","polyline","polygon","text","tspan","defs","marker","linearGradient","radialGradient","stop","clipPath","title","desc"}
    for e in root.iter():
        if e.tag.startswith("{") and not e.tag.startswith("{http://www.w3.org/2000/svg}"):
            raise ValueError("Unsupported SVG namespace")
        if e.tag.split("}")[-1] not in allowed:
            raise ValueError("Unsupported SVG element")
        for key,val in e.attrib.items():
            key = key.split("}")[-1].lower()
            if key.startswith("on") or key in ("href","style","src") or "javascript:" in val.lower():
                raise ValueError("Unsafe SVG attribute")
            if "url(" in val.lower() and not __import__("re").fullmatch(r"url\(#[\w.-]+\)",val):
                raise ValueError("Unsafe SVG URL")
    if root.tag.split("}")[-1] != "svg":
        raise ValueError("Expected SVG root")

def frame_counts(durations, fps):
    if type(fps) is not int or not 1 <= fps <= 60:
        raise ValueError("FPS must be 1..60")
    if any(not math.isfinite(d) or d<=0 for d in durations):
        raise ValueError("Invalid beat duration")
    counts, elapsed, previous = [],0,0
    for d in durations:
        elapsed += d
        end = round(elapsed*fps)
        if end <= previous:
            raise ValueError("Beat too short for one frame")
        counts.append(end-previous)
        previous=end
    return counts

def check_lines(beats, lines, duration):
    if len(beats)!=len(lines) or not lines or not math.isfinite(duration) or duration<=0:
        raise ValueError("Invalid audio lines or duration")
    previous = 0
    for beat,line in zip(beats,lines):
        start,end = float(line["start"]),float(line["end"])
        if " ".join(beat["text"].split()) != " ".join(line["text"].split()):
            raise ValueError("Stale narration text")
        if not (previous<=start<end<=duration+0.002 and math.isfinite(start) and math.isfinite(end)):
            raise ValueError("Invalid line timing")
        previous=end

def preview_key(beats, root, aspect, template):
    hashes = {b["image"]:hashlib.sha256(asset_path(root,b["image"]).read_bytes()).hexdigest() for b in beats if b.get("image")}
    from cinematic import asset_paths, template_for, ENGINE, RIG
    template=template_for(beats,template)
    for rel in asset_paths(beats): hashes[rel]=hashlib.sha256(asset_path(root,rel).read_bytes()).hexdigest()
    if asset_paths(beats) or any(b.get("visual_type")=="CINEMATIC" for b in beats): hashes["animation_engine"]=hashlib.sha256(ENGINE.read_bytes()).hexdigest(); hashes["character_rig"]=hashlib.sha256(RIG.read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        scripts=Path(__file__).resolve().parent
        for name in ("scene_graph.py","connected_quality.py","voice_timing.py","render_2d.py","flat_quality.py","visual_quality.py"):
            hashes[name]=hashlib.sha256((scripts/name).read_bytes()).hexdigest()
        hashes["mechanism_engine"]=hashlib.sha256((scripts.parent/"templates/mechanism_engine.js").read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style") in ("flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        hashes["visual_intent.py"]=hashlib.sha256((Path(__file__).resolve().parent/"visual_intent.py").read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        hashes["visual_contract.py"]=hashlib.sha256((Path(__file__).resolve().parent/"visual_contract.py").read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        for name in ("semantic_plan.py","behavior_validation.py","creative_review.py","render_cache.py","editorial_assets.py"):
            hashes[name]=hashlib.sha256((Path(__file__).resolve().parent/name).read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        for name in ("creative_v333.py","causal_models.py","numeric_alignment.py","words.py"):
            hashes[name]=hashlib.sha256((Path(__file__).resolve().parent/name).read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        for name in ("creative_v234.py","illustration_v234.py","character_v234.py","part_quality.py","tether.py"):
            hashes[name]=hashlib.sha256((Path(__file__).resolve().parent/name).read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style") in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        for name in ("creative_v235.py","illustration_v235.py"):
            hashes[name]=hashlib.sha256((Path(__file__).resolve().parent/name).read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style") in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        for name in ("creative_v236.py","illustration_v236.py"):
            hashes[name]=hashlib.sha256((Path(__file__).resolve().parent/name).read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        for name in ("creative_v237.py","illustration_v237.py","voice_timing.py"):
            hashes[name]=hashlib.sha256((Path(__file__).resolve().parent/name).read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style") in ("flat_v2_3_8","flat_v2_3_9") for b in beats):
        for name in ("creative_v238.py","illustration_v238.py","sequence_v238.py","creative_audit_v238.py"):
            hashes[name]=hashlib.sha256((Path(__file__).resolve().parent/name).read_bytes()).hexdigest()
    if any(b.get("scene",{}).get("style")=="flat_v2_3_9" for b in beats):
        for name in ("creative_v239.py","illustration_v239.py","creative_audit_v239.py","validation_v239.py","authoring_v239.py"):
            hashes[name]=hashlib.sha256((Path(__file__).resolve().parent/name).read_bytes()).hexdigest()
    if any("execution_v241" in b.get("scene",{}) for b in beats):
        hashes["execution_v241.py"]=hashlib.sha256((Path(__file__).resolve().parent/"execution_v241.py").read_bytes()).hexdigest()
    hashes["template"]=hashlib.sha256(Path(template).read_bytes()).hexdigest()
    for rel in ("data/lines.json", "data/narration.wav", "data/words.json"):
        file = Path(root) / rel
        if file.is_file():
            hashes[rel] = hashlib.sha256(file.read_bytes()).hexdigest()
    return digest([beats,aspect,hashes])
