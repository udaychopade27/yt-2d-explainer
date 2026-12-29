"""Pure helpers for monotonic non-overlapping sentence split boundaries."""
import math

def choose_cuts(targets, pauses, duration):
    if not math.isfinite(duration) or duration<=0 or any(not math.isfinite(t) for t in targets):
        raise ValueError("Invalid sentence duration")
    if list(targets)!=sorted(set(targets)) or any(not 0<t<duration for t in targets):
        raise ValueError("Invalid sentence cuts")
    cuts=[(0.0,0.0)]
    for i,target in enumerate(targets):
        limit=targets[i+1] if i+1<len(targets) else duration
        previous=cuts[-1][1]
        near=[p for p in pauses if previous<p[0]<=p[1]<limit and abs(sum(p)/2-target)<.4]
        if near:
            cuts.append(min(near,key=lambda p:abs(sum(p)/2-target)))
        else:
            if not previous<target<limit: raise ValueError("No nonoverlapping sentence split")
            cuts.append((target,target))
    return cuts

def event_schedule(beat, index, words, start, duration):
    """Resolve unique exact script phrases to word timings; estimated words require review."""
    from words import norm
    ws=[w for w in words if w["line"]==index]
    tokens=[norm(w["w"]) for w in ws]
    result={};warnings=[]
    for e in beat["scene"]["graph"].get("events",[]):
        phrase=[norm(w) for w in e["phrase"].split() if norm(w)]
        matches=[i for i in range(len(tokens)) if tokens[i:i+len(phrase)]==phrase]
        if len(matches)!=1: raise ValueError(f"{beat['id']}: ambiguous or missing timed phrase {e['phrase']}")
        i=matches[0];a=(float(ws[i]["s"])-start)/duration;b=a+e["seconds"]/duration
        if beat["scene"].get("style") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            tr=next(t for t in beat["scene"]["behaviors"] if t["event"]==e["id"])
            timing=beat["scene"]["action_intent"]["clauses"][tr["clause"]]["timing"]
            if timing["mode"]=="spoken":
                b=(float(ws[i+len(phrase)-1]["e"])-start+timing["tail"])/duration
        if not 0<=a<b<=1+1e-6: raise ValueError(f"{beat['id']}: event does not fit beat: {e['id']}")
        if beat["scene"].get("style") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and (1-b)*duration<.12:
            raise ValueError(f"{beat['id']}: action needs at least 120ms visible result hold")
        if any(w.get("alignment") not in (("matched","normalized") if beat["scene"].get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") else ("matched",)) for w in ws[i:i+len(phrase)]):
            if beat["scene"].get("style") in ("flat_v2_3_8","flat_v2_3_9"):
                clauses=beat["scene"]["direction_v238"]["clauses"]
                if any(clauses[t["clause"]]["critical"] for t in beat["scene"]["behaviors"] if t["event"]==e["id"]):
                    raise ValueError(f"{beat['id']}: critical event {e['id']} uses unverified/interpolated timing; realign narration")
            warnings.append(f"{beat['id']}: {e['id']} uses unverified/interpolated word timing")
        result[e["id"]]=[a,min(1,b)]
    if beat["scene"].get("style") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        # Long gaps before/between/after actions must be explicitly designed.
        gaps=[];end=0
        for a,b in sorted(result.values()):
            if a>end:gaps.append(a-end)
            end=max(end,b)
        gaps.append(1-end)
        if max(gaps)*duration>2.5:
            from creative_v237 import description
            description(beat["scene"]["narrative_shot"]["hold_reason"],"Unplanned >2.5s comprehension hold; split beat or justify")
    return result,warnings

def schedules(beats, words, durations):
    result=[];warnings=[];start=0
    for i,(b,d) in enumerate(zip(beats,durations)):
        if b.get("scene",{}).get("style") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            r,w=event_schedule(b,i,words,start,d);result.append(r);warnings.extend(w)
        else: result.append({})
        start+=d
    return result,warnings
