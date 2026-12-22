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
