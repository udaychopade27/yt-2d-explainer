"""Opt-in project audit, no publishing or network side effects."""
import argparse
import json
from pathlib import Path
from episode_schema import adapt_legacy, digest, load, save, validate

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--adapt", action="store_true")
    parser.add_argument("--topic")
    parser.add_argument("--format", choices=["short", "longform", "deep_dive"])
    parser.add_argument("--seconds", type=float)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    target = args.project / "growth_v2" / "episode.json"
    try:
        if args.adapt:
            data = adapt_legacy(load(args.project / "beats.json"), args.topic, args.format, args.seconds)
            if not args.dry_run:
                save(target, data)
        else:
            data = validate(load(target))
        print(json.dumps({"status": "draft", "episode_sha256": digest(data)}, indent=2))
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.exit(2, f"V2 validation failed: {exc}\n")
if __name__ == "__main__":
    main()
