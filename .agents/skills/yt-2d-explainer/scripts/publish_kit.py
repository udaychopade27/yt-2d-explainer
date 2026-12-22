"""Generate a manual publishing checklist, never upload."""
import re
from episode_schema import required_text

def chapters(rows, duration):
    if len(rows)<3:
        return []
    seconds = [r["seconds"] for r in rows]
    if any(type(s) is not int for s in seconds) or seconds[0]!=0 or any(b-a<10 for a,b in zip(seconds,seconds[1:]+[duration])):
        return []
    return [f"{s//60:02d}:{s%60:02d} {required_text(r,'label')}" for s,r in zip(seconds,rows)]

def audit_publish(episode, plan):
    issues = []
    for key in ("series","viewer_benefit","next_episode","description"):
        try: required_text(plan,key)
        except ValueError as exc: issues.append(str(exc))
    if episode["format"]=="short" and not re.fullmatch(r"[A-Za-z0-9_-]{11}", str(plan.get("related_video_id",""))):
        issues.append("Short requires verified related video ID")
    if plan.get("chapters") and not chapters(plan["chapters"],episode["target_seconds"]):
        issues.append("Chapters must start at zero, contain at least 3 entries and each span at least 10s")
    return issues


def write_v2_notes(project, episode):
    from pathlib import Path
    from episode_schema import load
    from media_validation import audio_duration
    project=Path(project)
    base=project/"growth_v2"
    plan=load(base/"publish.json")
    variants=load(base/"packaging.json")
    research=load(base/"research.json")
    issues=audit_publish(episode,plan)
    if issues: raise ValueError("; ".join(issues))
    actual=audio_duration(project/"data/narration.wav")
    timestamps=chapters(plan.get("chapters",[]),actual)
    if plan.get("chapters") and not timestamps:
        raise ValueError("Chapter timestamps do not match actual duration")
    rows=["# Manual V2 publishing package — review before upload", "", plan["description"], "",
          "## Title/thumbnail experiments"]
    for i,v in enumerate(variants,1):
        rows.append(f"- {v['title']} — thumbnails/variant_{i}.png")
    rows += ["","## Series",plan["series"],plan["viewer_benefit"],plan["next_episode"]]
    if plan.get("related_video_id"): rows.append("Related video ID: "+plan["related_video_id"])
    if timestamps: rows += ["","## Chapters",*timestamps]
    rows += ["","## Reviewed source records",*[f"- {c['statement']} — {c['url']} ({c['locator']})" for c in research["claims"]],
             "","## Before publishing","- [ ] Watch final MP4 and complete final_review.json",
             "- [ ] Check actual disclosures, rights, and platform policies","- [ ] Select matching title/thumbnail; publish manually"]
    path=base/"publish_notes.md"
    path.write_text("\n".join(rows)+"\n",encoding="utf-8")
    return path
