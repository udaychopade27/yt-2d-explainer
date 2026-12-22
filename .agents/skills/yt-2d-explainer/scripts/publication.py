"""Bind retention observations to an explicitly reviewed local edit and published ID.

This is a user attestation; it does not compare the bytes hosted by YouTube.
"""
from datetime import date
from math import isfinite
from pathlib import Path
import re
from episode_schema import digest,load,required_text
from release_manifest import sha,review_final
from render_safety import asset_path

def bind(project,episode,record):
    project=Path(project)
    vid=required_text(record,"video_id")
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}",vid): raise ValueError("Invalid published video ID")
    reviewer=required_text(record,"reviewer")
    published=date.fromisoformat(required_text(record,"published_on"))
    if published>date.today() or record.get("same_edit_confirmed") is not True:
        raise ValueError("Actual published date and human same-edit confirmation required")
    rel=required_text(record,"video_path")
    video=asset_path(project,rel)
    final_review=load(project/"growth_v2/final_review.json")
    issues=review_final(project,episode,video,final_review)
    if issues: raise ValueError("; ".join(issues))
    render=load(project/"growth_v2/render_manifest.json")
    return {"video_id":vid,"reviewer":reviewer,"published_on":published.isoformat(),"video_path":rel,
            "video_sha256":sha(video),"episode_sha256":digest(episode),
            "input_manifest_sha256":render["input_manifest_sha256"],"same_edit_confirmed":True,
            "duration_seconds":render["properties"]["video_seconds"],
            "note":"Manual same-edit attestation; YouTube-hosted bytes not verified."}

def retention(project,episode,binding,report):
    project=Path(project)
    # Revalidate the binding against current final review, episode and media.
    fresh=bind(project,episode,binding)
    for k in ("video_sha256","episode_sha256","input_manifest_sha256","duration_seconds"):
        if binding.get(k)!=fresh[k]: raise ValueError("Published edit binding is stale")
    return map_report(episode,load(project/"data/lines.json")["lines"],binding,report)

def map_report(episode,lines,binding,report):
    from analytics_v2 import scene_retention
    if report.get("video_id")!=binding["video_id"] or binding.get("same_edit_confirmed") is not True:
        raise ValueError("Report video ID must match confirmed published edit")
    start,end=date.fromisoformat(report["date_from"]),date.fromisoformat(report["date_to"])
    if not date.fromisoformat(binding["published_on"])<=start<=end<=date.today():
        raise ValueError("Invalid retention reporting period")
    duration=binding["duration_seconds"]
    if type(duration) not in (int,float) or not isfinite(duration) or duration<=0:
        raise ValueError("Invalid bound video duration")
    points=[]
    for p in report["points"]:
        x,y=p["elapsed_video_time_ratio"],p["audience_watch_ratio"]
        if type(x) not in (int,float) or type(y) not in (int,float) or not isfinite(x) or not isfinite(y) or not 0<x<=1 or y<0:
            raise ValueError("Invalid retention ratio")
        points.append({"position_pct":x*100,"retention_pct":y*100})
    # Existing mapper is reused only for scene timing; don't label period data as lifecycle data.
    result=scene_retention(episode,lines,duration,points,video_id=binding["video_id"],window_days=None,source=required_text(report,"traffic_source"),calendar_period=True)
    result.pop("window_days")
    return {**result,"date_from":start.isoformat(),"date_to":end.isoformat(),"window_type":"calendar_period",
            "published_edit_sha256":binding["video_sha256"],"note":"Observed within-scene changes; no causal or lifecycle comparison inferred."}
