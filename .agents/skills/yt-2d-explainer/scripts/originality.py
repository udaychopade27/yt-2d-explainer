"""Conservative similarity diagnostics against supplied channel history."""
import re
from episode_schema import required_text

def shingles(text,n=4):
    tokens=re.findall(r"\w+",text.casefold())
    return {tuple(tokens[i:i+n]) for i in range(max(0,len(tokens)-n+1))}

def similarity(a,b):
    return round(len(a&b)/len(a|b),4) if a or b else None

def audit_history(episode, history):
    if not isinstance(history,dict) or not isinstance(history.get("videos"),list):
        raise ValueError("Provide channel history videos array")
    required_text(history,"reviewer")
    required_text(history,"scope")
    rows=history["videos"]
    if not rows:
        required_text(history,"empty_reason")
    full=" ".join(b["text"] for b in episode["beats"])
    opening=episode["beats"][0]["text"]
    ids=set(); findings=[]
    for v in rows:
        vid=required_text(v,"video_id")
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}",vid) or vid in ids:
            raise ValueError("Invalid or duplicate prior video ID")
        ids.add(vid)
        transcript=required_text(v,"transcript")
        hook=required_text(v,"opening")
        score=similarity(shingles(full),shingles(transcript))
        intro=similarity(shingles(opening),shingles(hook))
        if score is not None and score>=.4 or intro is not None and intro>=.7:
            findings.append(f"Review substantial transcript/opening overlap with {vid}")
    return findings
