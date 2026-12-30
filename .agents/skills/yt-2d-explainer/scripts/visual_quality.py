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

def event_samples(beat,index,schedule):
    for j,e in enumerate(beat["scene"]["graph"].get("events",[])):
        a,b=schedule[e["id"]]
        for k,t in enumerate((max(0,a-.015),(a+b)/2,min(1,b+.015))):
            yield f"event_{index:03d}_{j:02d}_{k}.png",t

def event_evidence(beats,folder,windows):
    return {name:{"sha256":sha(Path(folder)/name),"progress":t} for i,b in enumerate(beats)
            if b.get("scene",{}).get("style") in ("flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for name,t in event_samples(b,i,windows[i])}

def geometry_evidence(beats, folder, windows):
    from visual_contract import inspect_sample, sample_times
    result={}; blocked=[]
    for i,b in enumerate(beats):
        scene=b.get("scene",{})
        if scene.get("style") not in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): continue
        name=f"geometry_{i:03d}.json";path=Path(folder)/name
        data=load(path)
        size=(1080,1920) if scene["aspect"]=="9:16" else (1920,1080)
        if data["beat_sha256"]!=digest(b) or (data["width"],data["height"])!=size or [x["progress"] for x in data["samples"]]!=sample_times(scene,windows[i],*data.get("timing",[])):
            raise ValueError("Stale geometry evidence: "+b["id"])
        for x in data["samples"]:
            issues=inspect_sample(scene,x["parts"],*size,x["progress"])
            if issues!=x["issues"]: raise ValueError("Geometry evidence mismatch")
            blocked.extend(f"{b['id']}: {issue}" for issue in issues)
        # Compare actual rendered event PNG hashes. Declared transforms alone
        # cannot establish that a viewer sees an action.
        if scene["style"] in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            from behavior_validation import evidence_issues
            blocked.extend(f"{b['id']}: {issue}" for issue in evidence_issues(scene,data["samples"],windows[i],*size))
        for j,e in enumerate(scene["graph"].get("events",[])):
            if scene["style"] in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): continue
            names=[Path(folder)/f"event_{i:03d}_{j:02d}_{k}.png" for k in range(3)]
            if len({sha(p) for p in names})==1:
                blocked.append(f"{b['id']}: {e['id']} has identical rendered event frames")
        if scene["style"] in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            from creative_v235 import rendered_issues
            blocked.extend(f"{b['id']}: {issue}" for issue in rendered_issues(b,data,windows[i]))
        if scene["style"] in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            from creative_v236 import rendered_issues as narrative_issues
            blocked.extend(f"{b['id']}: {issue}" for issue in narrative_issues(b,data))
        if scene.get("style") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            from creative_v237 import rendered_issues
            blocked.extend(f"{b['id']}: {issue}" for issue in rendered_issues(b,data,windows[i]))
        if scene.get("style") in ("flat_v2_3_8","flat_v2_3_9"):
            from creative_v238 import rendered_issues as v238_issues
            blocked.extend(f"{b['id']}: {issue}" for issue in v238_issues(b,data,windows[i]))
        if scene.get("style")=="flat_v2_3_9":
            from creative_v239 import rendered_issues as v239_issues
            blocked.extend(f"{b['id']}: {issue}" for issue in v239_issues(b,data,windows[i]))
        if "execution_v241" in scene:
            from execution_v241 import rendered_issues as execution_issues
            blocked.extend(f"{b['id']}: {issue}" for issue in execution_issues(b,data,windows[i]))
        result[name]=sha(path)
    return result,sorted(set(blocked))

def motion_report(beats, folder):
    folder=Path(folder)
    files=frame_names(len(beats))
    warnings=[]; blocked=[]; prev=None; midframes=[]
    for i,b in enumerate(beats):
        frames=[pixels(folder/files[i*3+j]) for j in range(3)]
        if min(detail(f) for f in frames)<4: blocked.append(f"{b['id']}: blank/low-detail sample")
        # Sample the proportion of pixels visually distinct from the corner
        # color; this only flags sparse artwork, never proves visual quality.
        center=frames[1]; corner=Image.new("RGB",center.size,center.getpixel((0,0)))
        diff=ImageChops.difference(center,corner).convert("L")
        if sum(diff.histogram()[18:])/(64*64)<.18: warnings.append(f"{b['id']}: sparse composition")
        changes=[distance(frames[0],frames[1]), distance(frames[1],frames[2])]
        if max(changes)<.012:
            if b.get("scene",{}).get("style") not in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
                warnings.append(f"{b['id']}: little sampled motion")
            else:
                # Actual event crops, not a whole-frame pixel percentage.
                scene=b["scene"]; geo=load(folder/f"geometry_{i:03d}.json")
                for j,e in enumerate(scene["graph"].get("events",[])):
                    tracks=[t for t in scene["behaviors"] if t["event"]==e["id"]]
                    for tr in tracks:
                        boxes=[x["parts"][tr["subject"]]["box"] for x in geo["samples"]]
                        box=(max(0,int(min(a[0] for a in boxes))-3),max(0,int(min(a[1] for a in boxes))-3),min(geo["width"],int(max(a[2] for a in boxes))+4),min(geo["height"],int(max(a[3] for a in boxes))+4))
                        if box[2]<=box[0] or box[3]<=box[1]:
                            blocked.append(f"{b['id']}: invalid event subject crop");continue
                        crops=[]
                        for k in range(3):
                            with Image.open(folder/f"event_{i:03d}_{j:02d}_{k}.png") as im:
                                r=(im.width/geo["width"],im.height/geo["height"])
                                pixel_box=tuple(round(x*r[k%2]) for k,x in enumerate(box))
                                crops.append(im.convert("RGB").crop(pixel_box).resize((96,96)))
                        if max(distance(crops[0],crops[1]),distance(crops[1],crops[2]))<.012:
                            warnings.append(f"{b['id']}: {tr['clause']} little visible localized action")
        if b.get("scene",{}).get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            geo=load(folder/f"geometry_{i:03d}.json")
            for part in b["scene"]["entity_parts"].values():
                visible=[x["parts"][part] for x in geo["samples"] if x["parts"][part]["visible"]]
                if visible and all(x.get("paint_probes",0)>0 and x.get("paint_hits",0)==0 for x in visible):
                    warnings.append(f"{b['id']}: {part} no sampled topmost paint; inspect occlusion")
        if prev is not None and distance(prev,frames[1])<.025: warnings.append(f"{b['id']}: similar consecutive composition")
        prev=frames[1];midframes.append(prev)
    from creative_v234 import repetition_issues
    warnings.extend(repetition_issues(beats,midframes,distance))
    from creative_v235 import diversity_issues
    warnings.extend(diversity_issues(beats,midframes,distance))
    if all(b.get("scene",{}).get("style") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        from creative_v237 import repetition_issues as cycles
        warnings.extend(cycles(beats))
    from creative_v239 import sequence_issues as v239_sequence_issues
    warnings.extend(v239_sequence_issues(beats))
    from sequence_v238 import issues as sequence_issues
    warnings.extend(sequence_issues(beats))
    from flat_quality import structural_warnings
    warnings.extend(structural_warnings(beats))
    from creative_review import reuse_issues
    blocked.extend(reuse_issues(beats))
    return {"files":{n:sha(folder/n) for n in files},"blocked":blocked,"warnings":warnings,
            "note":"Pixel heuristics only; verify meaningful movement, safety and narrative manually."}

def write_motion(beats,folder,key,project=None,aspect=None):
    report=motion_report(beats,folder)
    if any(b.get("scene",{}).get("style") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        from connected_quality import report as connected_report
        report["connected"]=connected_report(beats,project,aspect,folder)
        report["blocked"].extend(report["connected"]["blocked"]);report["warnings"].extend(report["connected"]["warnings"])
    if any(b.get("scene",{}).get("style") in ("flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        report["event_samples"]=event_evidence(beats,folder,report["connected"]["event_windows"])
    if any(b.get("scene",{}).get("style") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        report["geometry_evidence"],blocked=geometry_evidence(beats,folder,report["connected"]["event_windows"])
        report["blocked"].extend(blocked)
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
    if episode.get("visual_standard") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from connected_quality import report as connected_report
        report["connected"]=connected_report(episode["beats"],project,episode["aspect"],folder)
        report["blocked"].extend(report["connected"]["blocked"]);report["warnings"].extend(report["connected"]["warnings"])
    if episode.get("visual_standard") in ("flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        report["event_samples"]=event_evidence(episode["beats"],folder,report["connected"]["event_windows"])
    if episode.get("visual_standard") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        report["geometry_evidence"],blocked=geometry_evidence(episode["beats"],folder,report["connected"]["event_windows"])
        report["blocked"].extend(blocked)
    if saved!={"key":key,**report}: issues.append("Motion preview stale or changed")
    issues.extend(report["blocked"])
    review=load(project/"growth_v2/visual_review.json")
    if review.get("motion_manifest_sha256")!=sha(folder/"motion_manifest.json") or review.get("episode_sha256")!=digest(episode):
        issues.append("Visual review does not match current episode and motion samples")
    if not isinstance(review.get("reviewer"),str) or not review["reviewer"].strip(): issues.append("Visual reviewer required")
    for k in ("approved","storytelling","meaningful_motion","caption_safe","continuity","factual_visuals","thumbnail_promise","mobile_readability"):
        if review.get(k) is not True: issues.append(f"Missing visual approval: {k}")
    if episode.get("visual_standard") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        for k in ("script_action_match","object_contact","mechanism_accuracy","captioned_playback","mobile_thumbnail_review"):
            if review.get(k) is not True: issues.append(f"Missing connected visual approval: {k}")
    if episode.get("visual_standard") in ("flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        animatic=project/"renders/DRAFT_animatic.mp4"
        if not animatic.is_file() or review.get("animatic_sha256")!=sha(animatic):
            issues.append("Review exact full captioned draft animatic")
        else:
            from media_validation import audio_duration, probe
            duration=audio_duration(project/"data/narration.wav")
            if abs(float(probe(animatic)["format"]["duration"])-duration)>.25: issues.append("Animatic duration does not cover full narration")
        reviews=review.get("beat_reviews",{})
        expected={b["id"] for b in episode["beats"]}
        if not isinstance(reviews,dict) or set(reviews)!=expected or any(not isinstance(v,dict) or v.get("approved") is not True or not isinstance(v.get("notes"),str) or not v["notes"].strip() for v in reviews.values()):
            issues.append("Require explicit semantic and creative review notes per narration beat")
    if report["warnings"] and (not isinstance(review.get("warning_resolution"),str) or not review["warning_resolution"].strip()):
        issues.append("Resolve motion/composition warnings in visual review")
    if episode.get("visual_standard") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_review import audit
        issues.extend(audit(episode,project,folder,report))
    return issues
