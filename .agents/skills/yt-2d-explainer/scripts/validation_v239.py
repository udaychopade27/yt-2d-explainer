"""Fail-closed aggregate draft verdict. No generated approval, no publishing."""
import argparse
from pathlib import Path
from episode_schema import load,save,digest,validate
from release_manifest import sha

def aggregate(report,qa,missing=(),review_issues=()):
    blocked=list(dict.fromkeys(report.get("blocked",[])+report.get("connected",{}).get("blocked",[])+qa.get("issues",[])))
    warnings=list(dict.fromkeys(report.get("warnings",[])+report.get("connected",{}).get("warnings",[])+qa.get("warnings",[])))
    missing=list(missing)
    return {"status":"FAIL" if blocked else "BLOCKED" if missing else "REVIEW_REQUIRED" if review_issues or warnings else "TECHNICAL_PASS_REVIEW_PENDING",
            "blocked":blocked,"warnings":warnings,"missing":missing,"review_issues":list(review_issues),"creative_approved":False}

def root_cause_summary(result):
    from collections import Counter
    import re
    patterns={"attachment":r"attachment|visible paint", "ground":r"ground|support",
              "caption":r"caption", "focal":r"focal|dominant|legible",
              "route":r"route node", "rotation":r"angular|rotation", "contact":r"contact",
              "timing":r"timing|interpolated", "repetition":r"similar|repet|reuse|identical",
              "reference":r"Reference moved", "media":r"freeze|silence|decode"}
    grouped={}
    for severity in ("blocked","warnings","missing"):
        groups={}
        for message in result.get(severity,[]):
            family=next((k for k,p in patterns.items() if re.search(p,message,re.I)),"other")
            groups.setdefault(family,[]).append(message)
        grouped[severity]={k:{"count":len(v),"observations":v} for k,v in sorted(groups.items())}
    return grouped

def freeze_attribution(qa,beats,windows,timings):
    """Report the affected spoken event, not just an unexplained timestamp."""
    from media_qa import overlap
    rows=[]
    for interval in qa.get("freeze",[]):
        for b,window,(at,duration) in zip(beats,windows,timings):
            for event,(a,z) in window.items():
                seconds=[at+a*duration,at+z*duration]
                if overlap(interval,seconds)>=.75:
                    rows.append({"beat":b["id"],"event":event,"freeze":interval,"event_seconds":seconds})
    return rows

def assess(project,episode):
    from visual_quality import motion_report,geometry_evidence,event_evidence
    from connected_quality import report as connected_report
    from media_qa import check_report
    from render_safety import preview_key
    from render_2d import TEMPLATE_HTML
    project=Path(project); folder=project/"renders"/("beats_"+episode["aspect"].replace(":","x"))
    report={};qa={};missing=[]; hashes={};region=[]
    try:
        validate(episode)
        if episode.get("visual_standard")!="flat_v2_3_9":raise ValueError("Expected V2.3.9 episode")
    except (ValueError,KeyError,TypeError) as exc:
        return aggregate({"blocked":[str(exc)]},{})
    try:
        beats=episode["beats"]; key=preview_key(beats,project,episode["aspect"],TEMPLATE_HTML)
        saved=load(folder/"motion_manifest.json")
        # Never allow declared blockers to disappear behind a stale evidence failure.
        report=saved
        current=motion_report(beats,folder)
        current["connected"]=connected_report(beats,project,episode["aspect"],folder)
        current["blocked"].extend(current["connected"]["blocked"]);current["warnings"].extend(current["connected"]["warnings"])
        current["event_samples"]=event_evidence(beats,folder,current["connected"]["event_windows"])
        current["geometry_evidence"],blocked=geometry_evidence(beats,folder,current["connected"]["event_windows"])
        current["blocked"].extend(blocked)
        if saved!={"key":key,**current}:
            report={"blocked":saved.get("blocked",[])+current["blocked"],"warnings":saved.get("warnings",[])+current["warnings"]}
            raise ValueError("Stale/mismatched motion manifest")
        report=current;hashes["motion_manifest"]=sha(folder/"motion_manifest.json")
    except (OSError,ValueError,KeyError,TypeError) as exc:missing.append("Motion evidence: "+str(exc))
    try:
        video=project/"renders/DRAFT_animatic.mp4"
        qa=load(video.with_suffix(".qa.json"))
        if qa.get("video_sha256")!=sha(video):raise ValueError("Stale animatic QA")
        expected={"episode_sha256":digest(episode),"input_sha256":{x:sha(project/"data"/x) for x in ("lines.json","words.json","narration.wav")}}
        if qa.get("v239_source")!=expected:raise ValueError("Animatic does not match locked episode/audio/word inputs")
        if qa.get("decode_ok") is not True:qa.setdefault("issues",[]).append("Decode failed")
        if not qa.get("issues"):check_report(video,video.with_suffix(".qa.json"))
        hashes["animatic"]=sha(video);hashes["media_qa"]=sha(video.with_suffix(".qa.json"))
    except (OSError,ValueError,KeyError,TypeError) as exc:missing.append("Animatic evidence: "+str(exc))
    if "motion_manifest" in hashes and "animatic" in hashes:
        try:
            from encoded_evidence_v239 import evidence
            geometry=[load(folder/f"geometry_{i:03d}.json") for i in range(len(episode["beats"]))]
            region,region_warnings=evidence(video,episode,geometry,report["connected"]["event_windows"])
            qa={**qa,"warnings":qa["warnings"]+region_warnings}
        except (OSError,ValueError,KeyError,TypeError,__import__("subprocess").SubprocessError) as exc:
            missing.append("Encoded subject evidence: "+str(exc))
    result=aggregate(report,qa,missing)
    result["encoded_subject_samples"]=region
    result["root_causes"]=root_cause_summary(result)
    result["episode_sha256"]=digest(episode);result["evidence_sha256"]=hashes
    if "motion_manifest" in hashes:
        timings=[load(folder/f"geometry_{i:03d}.json")["timing"] for i in range(len(episode["beats"]))]
        result["freeze_attribution"]=freeze_attribution(qa,episode["beats"],report["connected"]["event_windows"],timings)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--project",type=Path,required=True);p.add_argument("--episode",type=Path,required=True);a=p.parse_args()
    result=assess(a.project,load(a.episode));save(a.project/"renders/v239_validation.json",result)
    print(result);raise SystemExit(result["status"] in ("FAIL","BLOCKED"))
if __name__=="__main__":main()
