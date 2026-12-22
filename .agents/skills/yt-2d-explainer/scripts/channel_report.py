"""Normalize a manually exported Windsor/Studio per-video report.

Period totals are not lifecycle windows. No external requests or synthetic metrics.
"""
from datetime import date
from math import isfinite
import re
from collections import defaultdict

METRICS=("views","engaged_views","estimated_minutes_watched","subscribers_gained","subscribers_lost",
         "likes","comments","shares","average_view_duration","average_view_percentage")
COUNTS={"views","engaged_views","subscribers_gained","subscribers_lost","likes","comments","shares"}
FORMATS={"shorts":"short","videoOnDemand":"longform","liveStream":"live","story":"story","unspecified":"unknown"}
def _number(raw,key):
    if raw is None or raw=="": return None
    if type(raw) is bool: raise ValueError(f"Invalid {key}")
    v=float(raw)
    if not isfinite(v) or v<0 or (key in COUNTS and not v.is_integer()): raise ValueError(f"Invalid {key}")
    return int(v) if key in COUNTS else v

def normalize(report):
    if report.get("source") not in ("windsor_youtube","youtube_studio") or report.get("aggregation")!="video":
        raise ValueError("Declare source and one row per video; do not mix daily or traffic-source rows")
    start,end=date.fromisoformat(report["date_from"]),date.fromisoformat(report["date_to"])
    if start>end: raise ValueError("Invalid reporting period")
    if not isinstance(report.get("rows"),list): raise ValueError("Rows must be an array")
    parsed={}
    for row in report["rows"]:
        vid=row.get("video")
        if not isinstance(vid,str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}",vid):
            raise ValueError("Invalid video ID")
        kind=row.get("creator_content_type")
        record={"video_id":vid,"title":row.get("video_title"),"format":FORMATS.get(kind,"unknown")}
        for m in METRICS: record[m]=_number(row.get(m),m)
        if vid in parsed and parsed[vid]!=record: raise ValueError("Conflicting duplicate video rows")
        parsed[vid]=record
    return {"source":report["source"],"date_from":start.isoformat(),"date_to":end.isoformat(),
            "days":(end-start).days+1,"complete":report.get("complete") is True,
            "rows":list(parsed.values())}

def summarize(report):
    report=normalize(report)
    rows=report["rows"]
    totals={}
    for m in METRICS:
        if m.startswith("average_"): continue
        vals=[r[m] for r in rows if r[m] is not None]
        totals[m]={"sum_observed":sum(vals) if vals else None,"observed_videos":len(vals),"total_videos":len(rows)}
    rankings={}
    for m in ("estimated_minutes_watched","views","subscribers_gained"):
        rankings[m]=[{"video_id":r["video_id"],"title":r["title"],"format":r["format"],"value":r[m]}
                     for r in sorted((r for r in rows if r[m] is not None),key=lambda r:(-r[m],r["video_id"]))]
    groups=defaultdict(list)
    for r in rows: groups[r["format"]].append(r)
    breakdown=[]
    for fmt,items in sorted(groups.items()):
        # Shorts use engaged views where known; don't silently fall back to plays.
        denominator="engaged_views" if fmt=="short" else "views" if fmt=="longform" else None
        pairs=[r for r in items if denominator and r[denominator] and r["subscribers_gained"] is not None]
        watched=[r["estimated_minutes_watched"] for r in items if r["estimated_minutes_watched"] is not None]
        breakdown.append({"format":fmt,"videos":len(items),"watch_hours_observed":sum(watched)/60 if watched else None,
            "watch_time_coverage":len(watched),"subscriber_conversion_denominator":denominator,
            "subscribers_per_1000":1000*sum(r["subscribers_gained"] for r in pairs)/sum(r[denominator] for r in pairs) if pairs else None,
            "conversion_coverage":len(pairs)})
    return {**{k:v for k,v in report.items() if k!="rows"},"videos":len(rows),"observed_totals":totals,
            "rankings":rankings,"formats":breakdown,"unavailable":["thumbnail_impressions","thumbnail_ctr","revenue"],
            "note":"Per-video observed sums, not channel totals; deleted videos or missing rows may be excluded. No causal or predicted growth claims."}
