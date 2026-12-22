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
