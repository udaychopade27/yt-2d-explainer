"""Review evidence gate. Does not generate approval or pretend to watch video."""
from pathlib import Path
import re
from release_manifest import sha
from episode_schema import load
from creative_v235 import CRITERIA
from visual_intent import tokens

# Preserve existing higher thresholds rather than relax them.
WEIGHTS={"script_alignment":25,"appeal":20,"meaningful_animation":15,"storytelling":15,"continuity":10,"recognizability":5,"sync":5,"thumbnail":5}
MINIMA={"script_alignment":9,"appeal":8.5,"meaningful_animation":8.5,"storytelling":8.5,"continuity":8.5,"recognizability":9,"sync":9,"thumbnail":8.5}
def issues(ep,review,project,folder,report):
    result=[];project=Path(project);folder=Path(folder)
    rows=review.get("v238_checks",{})
    if not isinstance(rows,dict) or set(rows)!=set(CRITERIA):return ["Require individual original CR-01–CR-13 records for this episode"]
    animatic=project/"renders/DRAFT_animatic.mp4"
    beats={b["id"]:b for b in ep["beats"]}
    actor=any(b["scene"]["creative_direction"]["characters"] for b in ep["beats"])
    indices={b["id"]:i for i,b in enumerate(ep["beats"])}
    for key,row in rows.items():
        if not isinstance(row,dict) or set(row)!={"criterion","status","beat","progress","expected","observed","artifact","sha256","reviewer_type","severity"}:
            result.append(key+": invalid review record");continue
        if row["criterion"]!=CRITERIA[key]:result.append(key+": criterion changed")
        if row["status"]=="N/A" and key in {"CR-03","CR-04"} and not actor:
            if not isinstance(row["observed"],str) or not row["observed"].strip():result.append(key+": N/A requires justification")
            continue
        if row["status"]!="PASS" or row["severity"] not in ("none","low"):result.append(key+": unresolved creative check")
        if row["beat"] not in beats or type(row["progress"]) not in (int,float) or not 0<=row["progress"]<=1:result.append(key+": missing actual playback location")
        if not isinstance(row["expected"],str) or not isinstance(row["observed"],str) or len(tokens(row["observed"]))<6 or tokens(row["observed"])==tokens(row["expected"]):result.append(key+": observed evidence must be distinct from expectation")
        if not isinstance(row["artifact"],str):
            result.append(key+": invalid evidence path");continue
        path=folder/row["artifact"]
        if key in {"CR-11","CR-12"}:
            if row["reviewer_type"]!="human" or row["artifact"]!="DRAFT_animatic.mp4":result.append(key+": continuous playback human review required")
            path=animatic
        else:
            if row["reviewer_type"] not in ("human","independent_agent"):result.append(key+": independent reviewer type required")
            match=re.fullmatch(r"(?:motion|event)_(\d{3})_.*\.png",row["artifact"])
            if key not in {"CR-08","CR-13"} and (not match or int(match[1])!=indices.get(row["beat"],-1)):
                result.append(key+": evidence frame must belong to reviewed beat")
        try:
            if path.resolve()!=animatic.resolve() and not path.resolve().is_relative_to(folder.resolve()):raise ValueError("Invalid path")
            if sha(path)!=row["sha256"]:raise ValueError("Stale evidence")
        except (OSError,ValueError):result.append(key+": missing/stale evidence")
    scores=review.get("creative_scores",{})
    if not isinstance(scores,dict) or any(type(scores.get(k)) not in (int,float) or not MINIMA[k]<=scores[k]<=10 for k in WEIGHTS):result.append("V2.3.8 creative score minimum not met")
    elif sum(scores[k]*w for k,w in WEIGHTS.items())/100<8.5:result.append("Weighted creative score below 8.5")
    if review.get("high_defects")!=[]:result.append("Unresolved high-severity defects or missing defect declaration")
    # Independent clause observations may never just echo the authored result.
    for b in ep["beats"]:
        for cid,c in b["scene"]["action_intent"]["clauses"].items():
            key=b["id"]+":"+cid;row=review.get("action_evidence",{}).get(key,{})
            if tokens(str(row.get("observation","")))==tokens(c["after"]):result.append(key+": observation merely copies authored result")
    return result
