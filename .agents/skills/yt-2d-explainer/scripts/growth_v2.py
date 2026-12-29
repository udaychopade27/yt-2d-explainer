"""Opt-in project audit, no publishing or network side effects."""
import argparse
import json
import subprocess
from pathlib import Path
from episode_schema import adapt_legacy, digest, load, save, validate

def audit(project, episode):
    from evidence import review_evidence
    from packaging import audit_variants, audit_exports
    from retention_v2 import audit_retention
    from publish_kit import audit_publish
    from compliance import audit_compliance
    from originality import audit_history
    from render_safety import preview_key
    from render_2d import TEMPLATE_HTML
    from media_validation import audio_inputs, check_png
    import subprocess
    project = Path(project)
    validate(episode)
    base = project / "growth_v2"
    def check(name, callback):
        try:
            return callback()
        except (ValueError, KeyError, TypeError, OSError, AttributeError, subprocess.SubprocessError, StopIteration) as exc:
            return [f"{name}: {exc}"]
    def preview():
        key = preview_key(episode["beats"], project, episode["aspect"], TEMPLATE_HTML)
        import hashlib
        aspect_slug = episode["aspect"].replace(":", "x")
        grid = project/"renders"/f"preview_grid_{aspect_slug}.png"
        manifest = load(project/"renders"/f"beats_{aspect_slug}"/"preview_manifest.json")
        check_png(grid)
        actual = hashlib.sha256(grid.read_bytes()).hexdigest()
        if manifest.get("key") != key or manifest.get("grid_sha256") != actual:
            return ["Preview file or manifest stale"]
        approval = load(base / "preview_approval.json")
        if approval.get("key") != key or approval.get("grid_sha256") != actual or not approval.get("reviewer") or approval.get("approved") is not True:
            return ["Preview approval missing or outdated"]
        return []
    def packaging():
        variants = load(base/"packaging.json")
        issues=audit_variants(variants)
        if not issues and episode.get("visual_standard") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            from thumbnail_quality import audit_v231_art
            issues=audit_v231_art(variants,project,episode.get("visual_standard"))
        return issues or audit_exports(variants,project,cinematic=episode.get("render_profile")=="cinematic_v2",connected=episode.get("visual_standard") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"))
    def media():
        duration,_=audio_inputs(episode,project)
        from publish_kit import chapters
        plan=load(base/"publish.json")
        if plan.get("chapters") and not chapters(plan["chapters"],duration):
            return ["Chapters do not fit actual render duration"]
        return []
    results = {
        "media": check("media",media),
        "originality": check("originality",lambda: audit_history(episode,load(base/"history.json"))),
        "research": check("research", lambda: review_evidence(episode,load(base/"research.json"))),
        "packaging": check("packaging",packaging),
        "retention": check("retention",lambda: audit_retention(episode)),
        "publish": check("publish",lambda: audit_publish(episode,load(base/"publish.json"))),
        "preview": check("preview",preview),
        "compliance": check("compliance",lambda: audit_compliance(episode,load(base/"compliance.json"),project)),
    }
    if episode.get("render_profile")=="cinematic_v2":
        from visual_quality import audit_visual
        results["visual"]=check("visual",lambda: audit_visual(episode,project,preview_key(episode["beats"],project,episode["aspect"],TEMPLATE_HTML)))
    return {"status":"blocked" if any(results.values()) else "editorial_checks_passed",
            "episode_sha256":digest(episode),"gates":results,
            "note":"No upload; final video playback and policy review remain manual."}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--adapt", action="store_true")
    parser.add_argument("--topic")
    parser.add_argument("--format", choices=["short", "longform", "deep_dive"])
    parser.add_argument("--seconds", type=float)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--topics", type=Path, help="JSON file with candidates and previous videos")
    parser.add_argument("--analytics", type=Path, help="Normalized Studio CSV")
    parser.add_argument("--thumbnails", action="store_true")
    parser.add_argument("--font", type=Path)
    parser.add_argument("--review-manifest", action="store_true")
    parser.add_argument("--discover", help="Explicit YouTube API search query; no writes")
    parser.add_argument("--region")
    parser.add_argument("--language")
    parser.add_argument("--limit",type=int,default=25)
    parser.add_argument("--scene-retention",type=Path,help="Normalized measured retention JSON")
    parser.add_argument("--asset-inventory",action="store_true",help="Read-only cinematic asset inventory")
    parser.add_argument("--storyboard",action="store_true",help="Plan cinematic shots from canonical episode; no assets purchased")
    parser.add_argument("--check-correction",type=Path,help="Check revised episode against prior canonical script")
    parser.add_argument("--attempt",type=int,default=1)
    parser.add_argument("--semantic-brief",action="store_true",help="Read-only locked script and independent semantic plan instructions")
    parser.add_argument("--outline",action="store_true")
    parser.add_argument("--draft-script",action="store_true")
    parser.add_argument("--next-lesson")
    parser.add_argument("--materialize-draft",type=Path,help="Editor assignments JSON; writes new episode only")
    parser.add_argument("--channel-report",type=Path,help="Manually exported per-video analytics JSON")
    parser.add_argument("--evaluate-experiment",type=Path,help="Predeclared comparable cohorts JSON")
    parser.add_argument("--prepare-isolated",type=Path,help="Copy inputs into a new sibling project without approvals or outputs")
    parser.add_argument("--question")
    parser.add_argument("--payoff-claim")
    parser.add_argument("--final-review", type=Path, help="Check final video against final_review.json")
    parser.add_argument("--bind-publication",type=Path,help="Manual publication attestation JSON")
    parser.add_argument("--published-retention",type=Path,help="Retention ratios for bound published edit")
    args = parser.parse_args()
    target = args.project / "growth_v2" / "episode.json"
    try:
        if args.check_correction:
            from creative_review import correction
            print(json.dumps(correction(validate(load(target)),validate(load(args.check_correction)),args.attempt),indent=2))
            return
        if args.semantic_brief:
            from semantic_plan import brief
            source=load(target if target.exists() else args.project/"growth_v2/script_draft.json")
            locked=[(b["id"],b["text"],b["claim_ids"]) for b in source["beats"]]
            print(json.dumps({"script_sha256":digest(locked),"script":locked,"instructions":brief()},indent=2))
            return
        if args.evaluate_experiment:
            from experiment_evaluator import evaluate
            print(json.dumps(evaluate(load(args.evaluate_experiment)),indent=2))
            return
        if args.channel_report:
            from channel_report import summarize
            print(json.dumps(summarize(load(args.channel_report)),indent=2))
            return
        if args.draft_script:
            from draft_authoring import draft
            result=draft(load(args.project/"growth_v2/research.json"),args.format,args.seconds,args.question,args.payoff_claim,next_lesson=args.next_lesson)
            if not args.dry_run:
                path=args.project/"growth_v2/script_draft.json"
                if path.exists(): raise ValueError("Draft already exists; archive it before regenerating")
                save(path,result)
            print(json.dumps(result,indent=2))
            return
        if args.materialize_draft:
            from draft_authoring import materialize
            result=materialize(load(args.project/"growth_v2/script_draft.json"),load(args.project/"growth_v2/research.json"),load(args.materialize_draft))
            if not args.dry_run:
                if target.exists(): raise ValueError("Canonical episode already exists; use isolated project")
                save(target,result)
            print(json.dumps(result,indent=2))
            return
        if args.prepare_isolated:
            if args.dry_run: raise ValueError("Isolation creates a new directory; omit --dry-run explicitly")
            from project_isolation import prepare
            print(prepare(args.project,args.prepare_isolated))
            return
        if args.outline:
            from story_planner import plan
            research=load(args.project/"growth_v2/research.json")
            outline=plan(args.topic or research["topic"],args.format,args.seconds,research,args.question,args.payoff_claim)
            if not args.dry_run: save(args.project/"growth_v2/story_outline.json",outline)
            print(json.dumps(outline,indent=2))
            return
        if args.discover:
            if args.dry_run: raise ValueError("Discovery needs network; omit --dry-run explicitly")
            from youtube_discovery import discover
            print(json.dumps(discover(args.discover,limit=args.limit,region=args.region,language=args.language),indent=2))
            return
        if args.thumbnails:
            from packaging import render_variants,audit_variants
            variants=load(args.project/"growth_v2"/"packaging.json")
            if args.dry_run:
                issues=audit_variants(variants)
                print(json.dumps(issues))
                if issues: raise SystemExit(1)
                return
            if not args.font: raise ValueError("--font required")
            if target.exists() and load(target).get("visual_standard") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
                from thumbnail_quality import audit_v231_art
                issues=audit_variants(variants) or audit_v231_art(variants,args.project,load(target).get("visual_standard"))
                if issues: raise ValueError("; ".join(issues))
            print(json.dumps([str(p) for p in render_variants(variants,args.project,args.project/"growth_v2"/"thumbnails",args.font,cinematic=target.exists() and load(target).get("render_profile")=="cinematic_v2",connected=target.exists() and load(target).get("visual_standard") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"))]))
            return
        if args.topics:
            from topic_discovery import rank
            data = load(args.topics)
            print(json.dumps(rank(data["candidates"],data.get("previous",[])),indent=2))
            return
        if args.analytics:
            from analytics_v2 import read_csv, analyze
            print(json.dumps(analyze(read_csv(args.analytics)),indent=2))
            return
        if args.adapt:
            data = adapt_legacy(load(args.project / "beats.json"), args.topic, args.format, args.seconds)
            if not args.dry_run:
                save(target, data)
        else:
            data = validate(load(target))
        if args.asset_inventory:
            from asset_inventory import inventory
            print(json.dumps(inventory(data,args.project),indent=2))
            return
        if args.storyboard:
            from cinematic import storyboard
            result=storyboard(data)
            if not args.dry_run: save(args.project/"growth_v2/visual_storyboard.json",result)
            print(json.dumps(result,indent=2))
            return
        if args.bind_publication:
            from publication import bind
            editorial=audit(args.project,data)
            if editorial["status"]!="editorial_checks_passed": raise ValueError("Editorial gates must pass")
            result=bind(args.project,data,load(args.bind_publication))
            if not args.dry_run:
                target_binding=args.project/"growth_v2/publication.json"
                if target_binding.exists(): raise ValueError("Publication binding already exists")
                save(target_binding,result)
            print(json.dumps(result,indent=2))
            return
        if args.published_retention:
            from publication import retention
            result=retention(args.project,data,load(args.project/"growth_v2/publication.json"),load(args.published_retention))
            print(json.dumps(result,indent=2))
            return
        if args.scene_retention:
            from analytics_v2 import scene_retention
            from media_validation import audio_duration
            points=load(args.scene_retention)
            lines=load(args.project/"data/lines.json")["lines"]
            result=scene_retention(data,lines,audio_duration(args.project/"data/narration.wav"),points["points"],
                video_id=points["video_id"],window_days=points["window_days"],source=points["traffic_source"])
            print(json.dumps(result,indent=2))
            return
        if args.review_manifest:
            from release_manifest import input_manifest
            manifest=input_manifest(args.project,data)
            print(json.dumps({"input_manifest_sha256":digest(manifest),"manifest":manifest},indent=2))
            return
        if args.final_review:
            from release_manifest import review_final
            result=audit(args.project,data)
            issues=review_final(args.project,data,args.final_review,load(args.project/"growth_v2/final_review.json"))
            print(json.dumps({"status":"blocked" if issues or result["status"]=="blocked" else "manual_review_recorded","issues":issues,"editorial":result},indent=2))
            if issues or result["status"]=="blocked": raise SystemExit(1)
            return
        if args.audit:
            result = audit(args.project,data)
            print(json.dumps(result,indent=2))
            if not args.dry_run:
                save(args.project/"growth_v2"/"audit.json",result)
            if result["status"] == "blocked":
                raise SystemExit(1)
        else:
            print(json.dumps({"status": "draft", "episode_sha256": digest(data)}, indent=2))
    except (ValueError, KeyError, OSError, TypeError, AttributeError, subprocess.SubprocessError, StopIteration) as exc:
        parser.exit(2, f"V2 validation failed: {exc}\n")
if __name__ == "__main__":
    main()
