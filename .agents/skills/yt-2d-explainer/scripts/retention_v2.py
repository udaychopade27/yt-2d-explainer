"""Auditable story structure: explicit question/payoff beats and reviewable CTA."""
from episode_schema import required_text

def audit_retention(episode):
    beats = episode["beats"]
    ids = {b["id"]:i for i,b in enumerate(beats)}
    issues = []
    loops = episode.get("open_loops", [])
    if not loops:
        issues.append("At least one explicit question/payoff connection required")
    for loop in loops:
        try:
            required_text(loop,"question")
            payoff = required_text(loop,"payoff")
            start, end = ids[loop["open_beat"]], ids[loop["payoff_beat"]]
            if start >= end or payoff.casefold() not in beats[end]["text"].casefold():
                issues.append("Payoff must actually occur in a later narration beat")
        except (ValueError,KeyError,TypeError) as exc:
            issues.append(f"Invalid loop: {exc}")
    if not beats[0].get("text","").strip() or beats[0]["text"].casefold().startswith(("welcome back", "hello everyone", "subscribe")):
        issues.append("Open with topic value, not greeting or CTA")
    ctas = [i for i,b in enumerate(beats) if b.get("role") == "cta"]
    if len(ctas)>1 or (ctas and ctas[0] == 0):
        issues.append("Use no more than one CTA, after the opening")
    return issues
