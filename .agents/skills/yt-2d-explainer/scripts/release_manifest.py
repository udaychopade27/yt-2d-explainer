"""Bind explicit review to current research, packaging, media, rendering and publish inputs."""
from pathlib import Path
import hashlib
from episode_schema import digest, load
from render_safety import asset_path

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def input_manifest(project, episode):
    base=Path(project)
    paths={"growth_v2/research.json","growth_v2/packaging.json","growth_v2/publish.json","growth_v2/history.json",
           "growth_v2/thumbnails/manifest.json","data/narration.wav","data/lines.json","data/words.json"}
    paths.update(f"growth_v2/thumbnails/variant_{i}.png" for i in range(1,4))
    aspect = episode["aspect"].replace(":","x")
    paths.update({"growth_v2/preview_approval.json",f"renders/preview_grid_{aspect}.png",
                  f"renders/beats_{aspect}/preview_manifest.json"})

    paths.update(b["image"] for b in episode["beats"] if b.get("image"))
    from cinematic import asset_paths, TEMPLATE, ENGINE, RIG
    paths.update(asset_paths(episode["beats"]))
    if episode.get("render_profile")=="cinematic_v2":
        from visual_quality import frame_names
        paths.update({"growth_v2/visual_review.json",f"renders/beats_{aspect}/motion_manifest.json",f"renders/motion_grid_{aspect}.png"})
        paths.update(f"renders/beats_{aspect}/{name}" for name in frame_names(len(episode["beats"])))
    paths.update(b["sfx"] for b in episode["beats"] if b.get("sfx"))
    if episode.get("ambient"): paths.add(episode["ambient"])
    variants=load(base/"growth_v2/packaging.json")
    for v in variants: paths.update(v["images"])
    thumb=load(base/"growth_v2/thumbnails/manifest.json")
    paths.add(thumb["font"])
    scripts=Path(__file__).resolve().parent
    renderer_hashes={name:sha(scripts/name) for name in ("render_2d.py","render_safety.py","media_validation.py","packaging.py")}
    if episode.get("render_profile")=="cinematic_v2":
        renderer_hashes.update({name:sha(scripts/name) for name in ("cinematic.py","visual_quality.py","thumbnail_quality.py","flat_quality.py","asset_library.py","svg_factory.py","flat_v2.py")})
        renderer_hashes.update({"cinematic_template":sha(TEMPLATE),"animation_engine":sha(ENGINE),"character_rig":sha(RIG)})
    if episode.get("visual_standard") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        renderer_hashes.update({name:sha(scripts/name) for name in ("scene_graph.py","connected_quality.py","voice_timing.py")})
        renderer_hashes["mechanism_engine"]=sha(scripts.parent/"templates/mechanism_engine.js")
        paths.update(f"growth_v2/thumbnails/mobile_{i}.png" for i in range(1,4))
    if episode.get("visual_standard") in ("flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        renderer_hashes["visual_intent.py"]=sha(scripts/"visual_intent.py")
        paths.add("renders/DRAFT_animatic.mp4")
        motion=load(base/f"renders/beats_{aspect}/motion_manifest.json")
        paths.update(f"renders/beats_{aspect}/{name}" for name in motion["event_samples"])
    if episode.get("visual_standard") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        renderer_hashes["visual_contract.py"]=sha(scripts/"visual_contract.py")
        paths.update(f"renders/beats_{aspect}/{name}" for name in motion["geometry_evidence"])
        paths.update(str(Path(rel).with_suffix(".proof.json")).replace("\\","/") for v in variants for rel in v["images"])
    if episode.get("visual_standard") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        paths.add("growth_v2/creative_review.json")
        renderer_hashes.update({name:sha(scripts/name) for name in ("semantic_plan.py","behavior_validation.py","creative_review.py","render_cache.py","editorial_assets.py")})
    if episode.get("visual_standard") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        paths.add("growth_v2/thumbnail_history.json")
        renderer_hashes.update({n:sha(scripts/n) for n in ("creative_v333.py","causal_models.py","thumbnail_history.py","numeric_alignment.py","words.py")})
    if episode.get("visual_standard") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        renderer_hashes.update({n:sha(scripts/n) for n in ("creative_v234.py","illustration_v234.py","character_v234.py","part_quality.py","tether.py")})
    if episode.get("visual_standard") in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        renderer_hashes.update({n:sha(scripts/n) for n in ("creative_v235.py","illustration_v235.py","thumbnail_history_v235.py")})
    if episode.get("visual_standard") in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        paths.update({"renders/DRAFT_animatic.qa.json","renders/DRAFT_animatic.frames.png"})
        renderer_hashes.update({n:sha(scripts/n) for n in ("creative_v236.py","illustration_v236.py","media_qa.py")})
    if episode.get("visual_standard") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        renderer_hashes.update({n:sha(scripts/n) for n in ("creative_v237.py","illustration_v237.py","voice_timing.py","authoring_v237.py")})
    if episode.get("visual_standard") in ("flat_v2_3_8","flat_v2_3_9"):
        renderer_hashes.update({n:sha(scripts/n) for n in ("authoring_v238.py","creative_v238.py","illustration_v238.py","sequence_v238.py","creative_audit_v238.py")})
    if episode.get("visual_standard")=="flat_v2_3_9":
        renderer_hashes.update({n:sha(scripts/n) for n in ("authoring_v239.py","creative_v239.py","illustration_v239.py","creative_audit_v239.py","validation_v239.py","encoded_evidence_v239.py")})
    if "director_v241" in episode:
        paths.update({"growth_v2/storyboard_review_v241.json","growth_v2/render_review_v241.json","growth_v2/director_board/board_manifest.json"})
        for row in load(base/"growth_v2/director_board/board_manifest.json")["sheets"]:
            paths.add("growth_v2/director_board/"+row["file"])
        renderer_hashes.update({n:sha(scripts/n) for n in ("execution_v241.py","director_v241.py","review_v241.py","illustration_v241.py","review_excerpt_v241.py")})
    return {"episode_sha256":digest(episode),"files":{p:sha(asset_path(base,p)) for p in sorted(paths)},
            "renderer":renderer_hashes,"template":sha(scripts.parent/"templates/scene.html")}

def review_final(project, episode, video, review):
    manifest=load(Path(project)/"growth_v2/render_manifest.json")
    if manifest.get("input_manifest_sha256") != digest(input_manifest(project,episode)):
        return ["Inputs changed after render"]
    if manifest.get("video_sha256") != sha(video) or review.get("video_sha256") != sha(video):
        return ["Final video changed or review does not match"]
    from media_validation import verify_video,audio_duration
    verify_video(video,episode["aspect"],30 if episode.get("visual_standard") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") else 24,audio_duration(Path(project)/"data/narration.wav"))
    if episode.get("visual_standard") in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from media_qa import check_report
        qa=check_report(video,Path(video).with_suffix(".qa.json"))
        if review.get("media_qa_sha256")!=sha(Path(video).with_suffix(".qa.json")):return ["Final review must bind post-render media QA"]
        if qa["warnings"] and not review.get("media_warning_resolution"):return ["Review final media warnings"]
    from datetime import date
    reviewed=date.fromisoformat(review.get("reviewed_on",""))
    if not 0 <= (date.today()-reviewed).days <= 90 or review.get("input_manifest_sha256")!=manifest["input_manifest_sha256"]:
        return ["Current final review tied to render inputs required"]
    if review.get("approved") is not True or not isinstance(review.get("reviewer"),str) or not review["reviewer"].strip():
        return ["Final human playback approval required"]
    for field in ("playback","captions","facts","rights","disclosures"):
        if review.get(field) is not True:
            return [f"Final review missing: {field}"]
    return []
