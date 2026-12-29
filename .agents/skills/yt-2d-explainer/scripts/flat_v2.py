"""Offline V2.1 scene materializer. Author assignments; no inference or paid calls."""
import argparse, copy
from pathlib import Path
from episode_schema import load, validate, digest, save
from asset_library import catalog, make_layer

STANDARD="flat_v2_1"

def scene_from_spec(spec,aspect,standard=STANDARD):
    spec=copy.deepcopy(spec); spec["style"]=standard; spec["aspect"]=aspect
    if standard in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        for l in spec["layers"]:
            if l.get("category") in ("environment","character"):
                l.setdefault("options",{}).setdefault("theme","editorial")
    spec["layers"]=[make_layer(l,aspect,standard=standard) if "category" in l else l for l in spec["layers"]]
    return spec

def build(episode, assignments):
    standard=assignments.get("visual_standard",STANDARD)
    if standard not in (STANDARD,"flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): raise ValueError("Unknown flat standard")
    if assignments.get("episode_sha256")!=digest(episode): raise ValueError("Assignment source changed")
    mapping=assignments["beats"]
    if set(mapping)!={b["id"] for b in episode["beats"]}: raise ValueError("Exactly one scene assignment per beat")
    out=copy.deepcopy(episode); out["render_profile"]="cinematic_v2"; out["visual_standard"]=standard
    plans=None
    if standard in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from semantic_plan import lock_plan
        from episode_schema import required_text
        out["semantic_author"]=required_text(assignments,"semantic_author")
        plans=lock_plan(episode["beats"],assignments.get("semantic_plan"))
    for b in out["beats"]:
        spec=copy.deepcopy(mapping[b["id"]])
        b.pop("image",None); b.pop("svg_code",None)
        b["visual_type"]="CINEMATIC"
        if plans is not None:
            spec["semantic_plan"]=plans[b["id"]];spec["semantic_plan_sha256"]=digest(plans[b["id"]])
        b["scene"]=scene_from_spec(spec,episode["aspect"],standard)
    if standard in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v333 import bind
        bind(out,assignments)
    if standard in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v234 import bind
        bind(out,assignments)
    if standard in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v235 import bind as bind_story
        bind_story(out,assignments)
    if standard in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v236 import bind as bind_narrative
        bind_narrative(out,assignments)
    if standard in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v237 import bind as bind_actions
        bind_actions(out,assignments)
    return validate(out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--creative-brief",type=Path,help="Read-only V2.3.4 script-locked direction authoring brief")
    p.add_argument("--narrative-brief",type=Path,help="V2.3.6 independent narrative design brief")
    p.add_argument("--story-brief",type=Path,help="V2.3.5 visual story obligations")
    p.add_argument("--catalog",action="store_true"); p.add_argument("--episode",type=Path); p.add_argument("--assignments",type=Path); p.add_argument("--out",type=Path)
    p.add_argument("--art-spec",type=Path,help="Render a standalone landscape thumbnail source from a scene spec")
    p.add_argument("--project",type=Path,help="Root for local art references")
    p.add_argument("--requests",type=Path,help="Read-only optional artwork request queue")
    a=p.parse_args()
    import json
    if a.narrative_brief:
        from creative_v236 import brief
        print(json.dumps(brief(load(a.narrative_brief)),indent=2,ensure_ascii=False));return
    if a.story_brief:
        from creative_v235 import brief
        print(json.dumps(brief(load(a.story_brief)),indent=2,ensure_ascii=False));return
    if a.creative_brief:
        from creative_v234 import brief
        print(json.dumps(brief(load(a.creative_brief)),indent=2,ensure_ascii=False));return
    if a.catalog:
        print(json.dumps(catalog(),indent=2));return
    if a.requests:
        from asset_inventory import request_status
        if not a.project: p.error("--project required")
        print(json.dumps(request_status(load(a.requests),a.project),indent=2));return
    if a.art_spec:
        if not a.out or not a.project or a.out.suffix.lower()!=".png": p.error("Provide --project and a new PNG --out")
        if a.out.exists() or a.out.with_suffix(".proof.json").exists(): p.error("Output already exists")
        from render_2d import render_preview_frames
        from tempfile import TemporaryDirectory
        beat={"id":"art","visual_type":"CINEMATIC","scene":scene_from_spec(load(a.art_spec),load(a.art_spec).get("aspect","16:9"),load(a.art_spec).get("style",STANDARD))}
        from cinematic import validate_scene
        validate_scene(beat,a.project)
        if beat["scene"]["style"] in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and beat["scene"].get("behaviors"):
            raise ValueError("Thumbnail artwork must not contain unscheduled behavior tracks")
        with TemporaryDirectory() as tmp:
            result=render_preview_frames([beat],a.project.resolve(),Path(tmp),beat["scene"]["aspect"],durations=[1])[0]
            a.out.parent.mkdir(parents=True,exist_ok=True)
            with a.out.open("xb") as f: f.write(result.read_bytes())
            if beat["scene"]["style"] in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
                from release_manifest import sha
                geometry=load(Path(tmp)/"geometry_000.json")
                proof={"image_sha256":sha(a.out),"beat":beat,"geometry":geometry}
                if beat["scene"]["style"] in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): proof["export_progress"]=.65
                with a.out.with_suffix(".proof.json").open("x",encoding="utf-8") as f: json.dump(proof,f,ensure_ascii=False)
        print(a.out);return
    if not all((a.episode,a.assignments,a.out)): p.error("Supply episode, assignments and a new output")
    result=build(validate(load(a.episode)),load(a.assignments))
    # Exclusive output: never overwrite canonical episode or approval records.
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f: json.dump(result,f,indent=2,ensure_ascii=False); f.write("\n")
    print(a.out)
if __name__=="__main__": main()
