"""Import normalized Studio CSV; null metrics are never treated as zero."""
import csv
import math
from collections import defaultdict
from pathlib import Path
METRICS = ("views","impressions","ctr_pct","first_30s_retention","apv_pct","subscribers_gained","revenue")
KEYS = ("video_id","format","traffic_source","window_days")

def read_csv(path):
    records = {}
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader = csv.DictReader(f)
        if not set(KEYS).issubset(reader.fieldnames or []):
            raise ValueError("Missing segmentation keys")
        for row in reader:
            if None in row or any(row.get(k) is None for k in reader.fieldnames):
                raise ValueError("Malformed CSV row")
            if any(not row[k].strip() for k in KEYS) or row["window_days"] not in ("7","28"):
                raise ValueError("Invalid segment/window")
            parsed = {k:row[k].strip() for k in KEYS}
            if parsed["format"] not in ("short","longform","deep_dive"):
                raise ValueError("Unknown video format")
            for metric in METRICS:
                val = row.get(metric,"").strip()
                value = None if not val else float(val)
                if value is not None and (not math.isfinite(value) or (value<0 and metric!="revenue") or (metric in ("ctr_pct","first_30s_retention") and value>100) or (metric in ("views","impressions","subscribers_gained") and not value.is_integer())):
                    raise ValueError(f"Invalid metric: {metric}")
                parsed[metric]=value
            key=tuple(parsed[k] for k in KEYS)
            if key in records and records[key]!=parsed:
                raise ValueError("Conflicting duplicate record")
            records[key]=parsed
    return list(records.values())

def analyze(records):
    groups=defaultdict(list)
    for r in records:
        groups[(r["format"],r["traffic_source"],r["window_days"])].append(r)
    output=[]
    for key, rows in sorted(groups.items()):
        averages={}
        for m in METRICS:
            values=[r[m] for r in rows if r[m] is not None]
            averages[m]={"mean":sum(values)/len(values) if values else None,"n":len(values)}
        pairs=[r for r in rows if r["views"] and r["subscribers_gained"] is not None]
        ctr_pairs=[r for r in rows if r["impressions"] and r["ctr_pct"] is not None]
        output.append({"impression_weighted_ctr_pct":sum(r["impressions"]*r["ctr_pct"] for r in ctr_pairs)/sum(r["impressions"] for r in ctr_pairs) if ctr_pairs else None,
                       "segment":key,"videos":len({r["video_id"] for r in rows}),"metrics":averages,
                       "subscribers_per_1000":1000*sum(r["subscribers_gained"] for r in pairs)/sum(r["views"] for r in pairs) if pairs else None,
                       "automatic_rule_change":False})
    return output

def scene_retention(episode, lines, duration, points, *, video_id, window_days, source, calendar_period=False):
    """Map observed percent-of-video retention points to timed beats.

    No interpolation across missing points, no causal attribution, no auto-promoted rules.
    """
    from render_safety import check_lines
    check_lines(episode["beats"],lines,duration)
    if (window_days is not None if calendar_period else window_days not in (7,28)) or not video_id or not source:
        raise ValueError("Video ID, age window, and traffic source required")
    if not isinstance(points,list) or len(points)<2:
        raise ValueError("At least two measured points required")
    previous=-1
    for p in points:
        x,y=p["position_pct"],p["retention_pct"]
        if (type(x) not in (int,float) or type(y) not in (int,float) or not math.isfinite(x)
            or not math.isfinite(y) or not previous<x<=100 or x<0 or y<0):
            raise ValueError("Invalid or unordered retention point")
        previous=x
    rows=[]
    for i,b in enumerate(episode["beats"]):
        start=0 if i==0 else lines[i]["start"]
        end=duration if i==len(lines)-1 else lines[i+1]["start"]
        selected=[p for p in points if start<=p["position_pct"]*duration/100<end or
                  (i==len(lines)-1 and p["position_pct"]==100)]
        drop=selected[0]["retention_pct"]-selected[-1]["retention_pct"] if len(selected)>=2 else None
        rows.append({"beat_id":b["id"],"role":b.get("role"),"start_seconds":start,"end_seconds":end,
                     "sample_points":len(selected),"observed_drop_pp":round(drop,2) if drop is not None else None})
    return {"video_id":video_id,"window_days":window_days,"traffic_source":source,"scenes":rows,
            "automatic_rule_change":False,"note":"Descriptive within-beat changes only; inspect playback and compare equivalent videos before drawing conclusions."}
