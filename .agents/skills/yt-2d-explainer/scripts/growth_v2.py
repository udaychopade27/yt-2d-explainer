"""Opt-in project audit, no publishing or network side effects."""
import argparse
import json
from pathlib import Path
from episode_schema import adapt_legacy, digest, load, save, validate

def audit(project, episode):
    from evidence import review_evidence
    from packaging import audit_variants
    from retention_v2 import audit_retention
    from publish_kit import audit_publish
    from compliance import audit_compliance
    from render_safety import preview_key
    from render_2d import TEMPLATE_HTML
    base = project / "growth_v2"
    def check(name, callback):
        try:
            return callback()
        except (ValueError, KeyError, TypeError, OSError, AttributeError) as exc:
            return [f"{name}: {exc}"]
    def preview():
        key = preview_key(episode["beats"], project, episode["aspect"], TEMPLATE_HTML)
        import hashlib
        aspect_slug = episode["aspect"].replace(":", "x")
        grid = project/"renders"/f"preview_grid_{aspect_slug}.png"
        manifest = load(project/"renders"/f"beats_{aspect_slug}"/"preview_manifest.json")
        actual = hashlib.sha256(grid.read_bytes()).hexdigest()
        if manifest.get("key") != key or manifest.get("grid_sha256") != actual:
            return ["Preview file or manifest stale"]
        approval = load(base / "preview_approval.json")
        if approval.get("key") != key or approval.get("grid_sha256") != actual or not approval.get("reviewer") or approval.get("approved") is not True:
            return ["Preview approval missing or outdated"]
        return []
    results = {
        "research": check("research", lambda: review_evidence(episode,load(base/"research.json"))),
        "packaging": check("packaging",lambda: audit_variants(load(base/"packaging.json"))),
        "retention": check("retention",lambda: audit_retention(episode)),
        "publish": check("publish",lambda: audit_publish(episode,load(base/"publish.json"))),
        "preview": check("preview",preview),
        "compliance": check("compliance",lambda: audit_compliance(episode,load(base/"compliance.json"),project)),
    }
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
    args = parser.parse_args()
    target = args.project / "growth_v2" / "episode.json"
    try:
        if args.thumbnails:
            from packaging import render_variants,audit_variants
            variants=load(args.project/"growth_v2"/"packaging.json")
            if args.dry_run:
                issues=audit_variants(variants)
                print(json.dumps(issues))
                if issues: raise SystemExit(1)
                return
            if not args.font: raise ValueError("--font required")
            print(json.dumps([str(p) for p in render_variants(variants,args.project,args.project/"growth_v2"/"thumbnails",args.font)]))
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
        if args.audit:
            result = audit(args.project,data)
            print(json.dumps(result,indent=2))
            if not args.dry_run:
                save(args.project/"growth_v2"/"audit.json",result)
            if result["status"] == "blocked":
                raise SystemExit(1)
        else:
            print(json.dumps({"status": "draft", "episode_sha256": digest(data)}, indent=2))
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.exit(2, f"V2 validation failed: {exc}\n")
if __name__ == "__main__":
    main()
