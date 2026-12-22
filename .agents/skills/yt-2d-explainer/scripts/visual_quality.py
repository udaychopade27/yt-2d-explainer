"""Deterministic image/motion proxies, not a substitute for editorial review."""
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
from episode_schema import load, save, digest
from release_manifest import sha
from cinematic import validate_scene, asset_paths

def pixels(path):
    with Image.open(path) as im: return im.convert("RGB").resize((64,64))

def distance(a,b):
    return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3/255

def detail(im):
    return max(ImageStat.Stat(im).stddev)

def frame_names(count):
    return [f"motion_{i:03d}_{j}.png" for i in range(count) for j in range(3)]

def motion_report(beats, folder):
    folder=Path(folder)
    files=frame_names(len(beats))
    warnings=[]; blocked=[]; prev=None
    for i,b in enumerate(beats):
        frames=[pixels(folder/files[i*3+j]) for j in range(3)]
        if min(detail(f) for f in frames)<4: blocked.append(f"{b['id']}: blank/low-detail sample")
        # Sample the proportion of pixels visually distinct from the corner
        # color; this only flags sparse artwork, never proves visual quality.
        center=frames[1]; corner=Image.new("RGB",center.size,center.getpixel((0,0)))
        diff=ImageChops.difference(center,corner).convert("L")
        if sum(diff.histogram()[18:])/(64*64)<.18: warnings.append(f"{b['id']}: sparse composition")
        changes=[distance(frames[0],frames[1]), distance(frames[1],frames[2])]
        if max(changes)<.012: warnings.append(f"{b['id']}: little sampled motion")
        if prev is not None and distance(prev,frames[1])<.025: warnings.append(f"{b['id']}: similar consecutive composition")
        prev=frames[1]
    from flat_quality import structural_warnings
    warnings.extend(structural_warnings(beats))
    return {"files":{n:sha(folder/n) for n in files},"blocked":blocked,"warnings":warnings,
            "note":"Pixel heuristics only; verify meaningful movement, safety and narrative manually."}

def write_motion(beats,folder,key,project=None,aspect=None):
    report=motion_report(beats,folder)
    if any(b.get("scene",{}).get("style")=="flat_v2_2" for b in beats):
        from connected_quality import report as connected_report
        report["connected"]=connected_report(beats,project,aspect)
        report["blocked"].extend(report["connected"]["blocked"]);report["warnings"].extend(report["connected"]["warnings"])
    save(Path(folder)/"motion_manifest.json",{"key":key,**report})
    return report

def audit_visual(episode,project,key):
    project=Path(project); folder=project/"renders"/("beats_"+episode["aspect"].replace(":","x"))
    issues=[]
    for b in episode["beats"]:
        try: validate_scene(b,project)
        except (ValueError,OSError,TypeError) as exc: issues.append(f"{b['id']}: {exc}")
    saved=load(folder/"motion_manifest.json")
    report=motion_report(episode["beats"],folder)
    if episode.get("visual_standard")=="flat_v2_2":
        from connected_quality import report as connected_report
        report["connected"]=connected_report(episode["beats"],project,episode["aspect"])
        report["blocked"].extend(report["connected"]["blocked"]);report["warnings"].extend(report["connected"]["warnings"])
    if saved!={"key":key,**report}: issues.append("Motion preview stale or changed")
    issues.extend(report["blocked"])
    review=load(project/"growth_v2/visual_review.json")
    if review.get("motion_manifest_sha256")!=sha(folder/"motion_manifest.json") or review.get("episode_sha256")!=digest(episode):
        issues.append("Visual review does not match current episode and motion samples")
    if not isinstance(review.get("reviewer"),str) or not review["reviewer"].strip(): issues.append("Visual reviewer required")
    for k in ("approved","storytelling","meaningful_motion","caption_safe","continuity","factual_visuals","thumbnail_promise","mobile_readability"):
        if review.get(k) is not True: issues.append(f"Missing visual approval: {k}")
    if episode.get("visual_standard")=="flat_v2_2":
        for k in ("script_action_match","object_contact","mechanism_accuracy","captioned_playback","mobile_thumbnail_review"):
            if review.get(k) is not True: issues.append(f"Missing connected visual approval: {k}")
    if report["warnings"] and (not isinstance(review.get("warning_resolution"),str) or not review["warning_resolution"].strip()):
        issues.append("Resolve motion/composition warnings in visual review")
    return issues
