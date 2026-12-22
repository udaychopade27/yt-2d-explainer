"""Opt-in, read-only YouTube Data API observations. No scraping or score prediction."""
import json
import os
import re
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError

BASE="https://youtube.googleapis.com/youtube/v3/"
ID=re.compile(r"^[A-Za-z0-9_-]{11}$")

def request(resource, params, key):
    if resource not in ("search","videos"):
        raise ValueError("Unsupported discovery endpoint")
    req=Request(BASE+resource+"?"+urlencode(params),headers={"x-goog-api-key":key,"Accept":"application/json"})
    try:
        with urlopen(req,timeout=20) as response:
            return json.load(response)
    except HTTPError as exc:
        raise ValueError(f"YouTube API request failed: HTTP {exc.code}") from None
    except URLError:
        raise ValueError("YouTube API unreachable") from None

def discover(query, *, limit=25, region=None, language=None, key=None, fetch=request, now=None):
    if not isinstance(query,str) or not query.strip() or not 1<=limit<=50:
        raise ValueError("Query and limit 1..50 required")
    key=key or os.environ.get("YOUTUBE_DATA_API_KEY")
    if not key: raise ValueError("Set YOUTUBE_DATA_API_KEY for explicit live discovery")
    params={"part":"snippet","q":query.strip(),"type":"video","maxResults":limit,"order":"relevance"}
    if region:
        if not re.fullmatch(r"[A-Z]{2}",region): raise ValueError("Invalid region code")
        params["regionCode"]=region
    if language:
        if not re.fullmatch(r"[a-z]{2,3}(?:-[A-Z]{2})?",language): raise ValueError("Invalid language")
        params["relevanceLanguage"]=language
    raw=fetch("search",params,key)
    ids=list(dict.fromkeys(i["id"]["videoId"] for i in raw.get("items",[]) if ID.fullmatch(i.get("id",{}).get("videoId",""))))[:limit]
    data=fetch("videos",{"part":"snippet,statistics,contentDetails","id":",".join(ids)},key) if ids else {}
    items={x["id"]:x for x in data.get("items",[]) if x.get("id") in ids}
    rows=[]
    for id_ in ids:
        item=items.get(id_)
        if item is None: continue
        snippet=item["snippet"]; stats=item.get("statistics",{})
        raw_views=stats.get("viewCount")
        views=int(raw_views) if isinstance(raw_views,str) and raw_views.isdigit() else None
        rows.append({"video_id":id_,"url":"https://www.youtube.com/watch?v="+id_,"title":snippet["title"],
                     "published_at":snippet["publishedAt"],"channel_id":snippet.get("channelId"),
                     "duration_iso8601":item.get("contentDetails",{}).get("duration"),"view_count":views})
    return {"query":query,"observed_at":(now or datetime.now(timezone.utc)).isoformat(),"region":region,
            "language":language,"sample_size":len(rows),"observations":rows,
            "search_volume":None,"expected_ctr":None,"note":"Ranked search sample, not search volume or predicted performance. Refresh observations; never treat omitted videos as zero."}
