"""Compare predeclared, equivalent video cohorts. Descriptive evidence only."""
from math import isfinite

METRICS={"ctr_pct":("impressions","ctr_pct"),"subscribers_per_1000":("views","subscribers_gained"),
         "watch_minutes_per_view":("views","estimated_minutes_watched")}

def evaluate(data):
    metric=data.get("metric")
    if metric not in METRICS: raise ValueError("Unsupported experiment metric")
    den,num=METRICS[metric]
    if data.get("format") not in ("short","longform","deep_dive") or not data.get("traffic_source") or data.get("window_days") not in (7,28):
        raise ValueError("Declare format, traffic source and 7/28-day age window")
    if metric=="subscribers_per_1000" and data["format"]=="short": den="engaged_views"
    minimum=data.get("minimum_exposure",1000)
    min_videos=data.get("minimum_videos",3)
    if type(minimum) is not int or minimum<1 or type(min_videos) is not int or min_videos<3:
        raise ValueError("Minimum exposure and at least three videos per cohort required")
    threshold=data.get("minimum_effect")
    if type(threshold) not in (float,int) or not isfinite(threshold) or threshold<=0:
        raise ValueError("Positive minimum effect required, in chosen metric units")
    seen=set(); groups={}
    for arm in ("control","treatment"):
        rows=data.get(arm)
        if not isinstance(rows,list): raise ValueError("Both cohorts required")
        denom,numer,observed=0,0,0
        for r in rows:
            vid=r.get("video_id")
            if not isinstance(vid,str) or not vid.strip() or vid in seen: raise ValueError("Distinct video IDs required across cohorts")
            seen.add(vid)
            if any(r.get(k)!=data[k] for k in ("format","traffic_source","window_days")):
                raise ValueError("Incomparable cohort segment")
            a,b=r.get(den),r.get(num)
            for v in (a,b):
                if v is not None and (type(v) not in (int,float) or not isfinite(v) or v<0):
                    raise ValueError("Invalid metric")
            if a is not None and not float(a).is_integer(): raise ValueError("Exposure must be integer")
            if metric=="ctr_pct" and b is not None and b>100: raise ValueError("CTR is percent, 0..100")
            if a and b is not None:
                denom+=a
                numer+=a*b if metric=="ctr_pct" else b
                observed+=1
        value=numer/denom*(1000 if metric=="subscribers_per_1000" else 1) if denom else None
        groups[arm]={"value":value,"exposure":denom,"observed_videos":observed,"submitted_videos":len(rows)}
    eligible=all(g["exposure"]>=minimum and g["observed_videos"]>=min_videos and g["observed_videos"]==g["submitted_videos"] for g in groups.values())
    a,b=groups["control"]["value"],groups["treatment"]["value"]
    delta=b-a if a is not None and b is not None else None
    decision="insufficient_evidence" if not eligible else "candidate_improvement" if delta>=threshold else "candidate_decline" if delta<=-threshold else "no_material_difference"
    return {"metric":metric,"exposure_metric":den,"cohorts":groups,"difference":delta,"status":decision,"automatic_rule_change":False,
            "note":"Descriptive cohort comparison, not statistical significance or proof of causation. Review sample selection and confounders."}
