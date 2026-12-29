"""Compile a single authored storyboard to existing locked contracts, without inventing content."""
import argparse
import copy
import json
from pathlib import Path
from episode_schema import digest, load
from flat_v2 import build

FIELDS={"semantic","creative","editorial","visual_story","narrative","intent","scene"}

def compile_spec(spec):
    if set(spec)!={"episode","semantic_author","direction","story","beats"}:raise ValueError("Invalid authoring spec fields")
    ep=copy.deepcopy(spec["episode"]);rows=spec["beats"]
    if set(rows)!={b["id"] for b in ep["beats"]} or any(set(r)!=FIELDS for r in rows.values()):raise ValueError("One complete authored row per locked beat required")
    lock=digest([(b["id"],b["text"],b["claim_ids"]) for b in ep["beats"]])
    def mapped(key):return {bid:copy.deepcopy(row[key]) for bid,row in rows.items()}
    def plan(key):return {"script_sha256":lock,"beats":mapped(key)}
    assignments={"visual_standard":"flat_v2_3_7","episode_sha256":digest(ep),"semantic_author":spec["semantic_author"],"beats":mapped("scene"),
        "semantic_plan":plan("semantic"),"creative_plan":plan("creative"),
        "direction_plan":{"script_sha256":lock,"direction":spec["direction"],"shots":mapped("editorial")},
        "visual_story_plan":plan("visual_story"),"narrative_design":{"script_sha256":lock,"story":spec["story"],"shots":mapped("narrative")},
        "action_intent":plan("intent")}
    return assignments,build(ep,assignments)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("spec",type=Path);p.add_argument("--out",type=Path);args=p.parse_args()
    assignments,episode=compile_spec(load(args.spec))
    if args.out:
        # Exclusive directory: never overwrite a project or any approval.
        args.out.mkdir(parents=True,exist_ok=False)
        for name,obj in (("flat_assignments.json",assignments),("episode.json",episode)):
            with (args.out/name).open("x",encoding="utf-8") as f:json.dump(obj,f,indent=2,ensure_ascii=False);f.write("\n")
    print("Validated V2.3.7 authoring spec; no approval or render created")
if __name__=="__main__":main()
