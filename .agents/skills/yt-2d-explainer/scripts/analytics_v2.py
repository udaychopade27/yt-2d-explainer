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
            if any(not row[k].strip() for k in KEYS) or row["window_days"] not in ("7","28"):
                raise ValueError("Invalid segment/window")
            parsed = {k:row[k].strip() for k in KEYS}
            for metric in METRICS:
                val = row.get(metric,"").strip()
                value = None if not val else float(val)
                if value is not None and (not math.isfinite(value) or value<0 or (metric=="ctr_pct" and value>100)):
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
        output.append({"segment":key,"videos":len({r["video_id"] for r in rows}),"metrics":averages,
                       "subscribers_per_1000":1000*sum(r["subscribers_gained"] for r in pairs)/sum(r["views"] for r in pairs) if pairs else None,
                       "automatic_rule_change":False})
    return output
