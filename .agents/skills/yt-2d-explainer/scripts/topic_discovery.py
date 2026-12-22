"""Rank explicitly supplied observations; do not infer unavailable demand."""
from math import isfinite
from datetime import date
from urllib.parse import urlparse
from difflib import SequenceMatcher
import re
WEIGHTS = {"fit":25,"demand":20,"opportunity":20,"packaging":15,"evergreen":10,"feasibility":10}

def rank(candidates, previous=(), today=None):
    today = today or date.today()
    result = []
    for candidate in candidates:
        title = candidate["topic"].strip()
        if not title:
            raise ValueError("Empty topic")
        normalized = lambda x: " ".join(re.findall(r"\w+", x.casefold()))
        duplicates = [p["video_id"] for p in previous if SequenceMatcher(None,normalized(title),normalized(p["topic"])).ratio() >= .8]
        evidence = candidate.get("evidence", {})
        missing, weighted = [], 0
        for key, weight in WEIGHTS.items():
            item = evidence.get(key, {})
            value = item.get("score")
            try:
                observed = date.fromisoformat(item.get("observed_on", ""))
                valid = (type(value) in (float,int) and isfinite(value) and 0<=value<=100
                         and 0 <= (today-observed).days <= 90 and bool(item.get("rationale","").strip())
                         and urlparse(item.get("source","")).scheme == "https"
                         and bool(urlparse(item.get("source","")).hostname))
            except (ValueError, TypeError, AttributeError):
                valid = False
            if valid:
                weighted += weight * value / 100
            else:
                missing.append(key)
        result.append({"topic":title,"score":None if missing or duplicates else round(weighted,2),
                       "missing":missing,"duplicate_video_ids":duplicates})
    return sorted(result,key=lambda x: (x["score"] is None,-(x["score"] or 0),x["topic"]))
