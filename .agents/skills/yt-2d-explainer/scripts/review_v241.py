"""Evidence-linked independent review, with explicit human confirmation.

No function creates a passing review or signs on behalf of a human. A reviewer
must inspect artifacts; schema and hash checks cannot prove honesty or taste.
"""
from pathlib import Path
from episode_schema import digest,load
from release_manifest import sha
from execution_v241 import description

CHECKS={f"CR-{i:02d}" for i in range(1,14)}
SCORES={"appeal","script_alignment","storytelling","recognizability","meaningful_animation","continuity","pacing","thumbnail"}
def independent(ep,reviewer):
    m=ep["director_v241"]
    return isinstance(reviewer,str) and bool(reviewer.strip()) and reviewer.strip().casefold() not in {
        m["execution"]["author"].strip().casefold(),m["meaning"]["reviewer"].strip().casefold(),ep["semantic_author"].strip().casefold()}
def required(ep):
    return {b["id"]+":"+r["id"]:(b["id"],r) for b in ep["beats"] for r in b["scene"]["meaning_v241"]}
def observation(s):
    return isinstance(s,str) and len(s.split())>=8
def board_issues(ep,folder,review):
    try:
        return _board(ep,Path(folder),review)
    except (OSError,KeyError,TypeError,ValueError,IndexError) as e:return ["Incomplete storyboard review: "+str(e)]
def _board(ep,folder,r):
    manifest=load(folder/"board_manifest.json")
    if (manifest["episode_sha256"]!=digest(ep) or not manifest["nominal_timing"] or
        r["episode_sha256"]!=digest(ep) or r["manifest_sha256"]!=sha(folder/"board_manifest.json") or not independent(ep,r["reviewer"])):
        return ["Stale/non-independent storyboard review"]
    if manifest.get("creative_approved") is not False: return ["Storyboard cannot approve production"]
    sheets={x["file"]:x["sha256"] for x in manifest["sheets"]}
    expected={f"board_{i//6:02d}.png" for i in range(0,len(ep["beats"]),6)}
    if set(sheets)!=expected or len(manifest["sheets"])!=len(expected):return ["Incomplete storyboard sheets"]
    from PIL import Image
    for f,h in sheets.items():
        p=(folder/f).resolve()
        if not p.is_relative_to(folder.resolve()) or sha(p)!=h:return ["Stale storyboard sheet"]
        with Image.open(p) as image:
            w,h=(270,480) if ep["aspect"]=="9:16" else (480,270)
            count=min(6,len(ep["beats"])-int(f[6:8])*6)
            if image.format!="PNG" or image.size!=(3*w,count*(h+24)):return ["Invalid storyboard sheet dimensions"]
            image.verify()
    req=required(ep); rows=r["requirements"]; issues=[]
    if set(rows)!=set(req):return ["Review every independently locked visual requirement"]
    for key,(bid,need) in req.items():
        v=rows[key]
        expected_sheet=f"board_{next(i for i,b in enumerate(ep['beats']) if b['id']==bid)//6:02d}.png"
        if v.get("sheet")!=expected_sheet or v.get("sha256")!=sheets.get(expected_sheet) or v.get("phase") not in {"start","change","end","all"} or not observation(v.get("observation")):
            issues.append(key+": require actual relevant storyboard evidence");continue
        if v.get("status")!="PASS":issues.append(key+": visual meaning not accepted")
    if r.get("defects")!=[]:issues.append("Unresolved storyboard defects")
    if r.get("creative_approved") is not False:issues.append("No approval from nominal boards")
    return issues

def require_board(ep,project):
    project=Path(project); folder=project/"growth_v2/director_board"
    issues=board_issues(ep,folder,load(project/"growth_v2/storyboard_review_v241.json"))
    if issues:raise ValueError("Storyboard review gate: "+"; ".join(issues))

def production_review_issues(ep,project):
    project=Path(project)
    try:
        require_board(ep,project)
        return render_review_issues(ep,project,load(project/"growth_v2/render_review_v241.json"))
    except (OSError,ValueError,KeyError,TypeError) as e:return ["V2.4.1 review missing/invalid: "+str(e)]

def render_review_issues(ep,project,r):
    video=Path(project)/"renders/DRAFT_animatic.mp4"
    from media_validation import probe
    from validation_v239 import assess
    try:
        if r["episode_sha256"]!=digest(ep) or r["video_sha256"]!=sha(video) or not independent(ep,r["reviewer"]):
            return ["Stale or non-independent rendered review"]
        result=assess(project,ep)
        if r.get("evidence_sha256")!=result.get("evidence_sha256"):return ["Stale rendered technical evidence"]
        if result["status"] in ("FAIL","BLOCKED"):return ["Technical render evidence failed"]+result["blocked"]+result["missing"]
        duration=float(probe(video)["format"]["duration"])
        if not r["defects"]==[]:return ["Unresolved critical creative defects"]
        if set(r["requirements"])!=set(required(ep)):return ["Review every rendered obligation"]
        def valid(row):
            return row.get("status")=="PASS" and observation(row.get("observation")) and type(row.get("seconds")) in (int,float) and 0<=row["seconds"]<duration
        issues=[]
        from render_2d import compute_beat_durations,connected_schedules
        from media_validation import audio_duration
        ds=compute_beat_durations(load(Path(project)/"data/lines.json")["lines"],audio_duration(Path(project)/"data/narration.wav"))
        windows,_=connected_schedules(ep["beats"],Path(project),ds)
        offset=0; intervals={}
        for b,d,ws in zip(ep["beats"],ds,windows):
            for need in b["scene"]["meaning_v241"]:
                m=b["scene"]["execution_v241"]["mappings"][need["id"]];lo,hi=ws[m["event"]] if m["event"] else (0,1)
                intervals[b["id"]+":"+need["id"]]=(offset+lo*d,offset+hi*d)
            offset+=d
        for k,row in r["requirements"].items():
            if not valid(row) or not intervals[k][0]-.1<=row["seconds"]<=intervals[k][1]+.1:issues.append(k+": missing timestamped semantic evidence")
        if set(r["checks"])!=CHECKS:issues.append("Require all 13 creative checks")
        else:
            for k,row in r["checks"].items():
                if row.get("status")=="N/A" and k in {"CR-03","CR-04"} and not any(l.get("character_identity") for b in ep["beats"] for l in b["scene"]["layers"]) and observation(row.get("observation")):continue
                if not valid(row):issues.append(k+": actual playback evidence pending")
        if set(r["scores"])!=SCORES:issues.append("Require all creative dimensions")
        else:
            for k,row in r["scores"].items():
                if not valid(row) or type(row.get("score")) not in (int,float) or not 8<=row["score"]<=10:
                    issues.append(k+": creative score/evidence below threshold")
        human=r["human"]
        if not (isinstance(human.get("reviewer"),str) and human["reviewer"].strip() and human.get("continuous_muted") is True and human.get("continuous_audio") is True and human.get("video_sha256")==sha(video) and observation(human.get("notes"))):
            issues.append("CR-11/CR-12 human continuous review pending")
        return issues
    except (OSError,KeyError,TypeError,ValueError) as e:return ["Incomplete rendered review: "+str(e)]
