"""Narrative-first shot contract; deterministic checks are not aesthetic approval."""
import re
from episode_schema import digest
from creative_v235 import brief as story_brief
from visual_contract import parts

STANDARD = "flat_v2_3_6"
def normalized(s):
    return " ".join(re.findall(r"\w+", s.casefold()))
def concrete(s, label, narration=""):
    if not isinstance(s,str) or len(normalized(s).split())<3 or normalized(s)==normalized(narration):
        raise ValueError(label+": describe visible evidence independently of narration")
    return normalized(s)
def brief(ep):
    return {**story_brief(ep),"narrative_fields":["central_question","opening_poster","visual_thesis","signature_beat","payoff","chapters"],
            "shot_fields":["focus","start","motion","end","information_gain","composition","hold_reason"],
            "instruction":"Author before artwork; specify observable blocking and information gain, not narration paraphrases. Match actual tagged parts and event IDs."}
def bind(ep, assignments):
    doc=assignments.get("narrative_design")
    if not isinstance(doc,dict) or set(doc)!={"script_sha256","story","shots"} or doc["script_sha256"]!=brief(ep)["script_sha256"] or not isinstance(doc["shots"],dict) or set(doc["shots"])!={b["id"] for b in ep["beats"]}:
        raise ValueError("V2.3.6 requires a script-locked narrative design")
    for b in ep["beats"]:
        s=b["scene"]; s["narrative_story"]=doc["story"]; s["narrative_story_sha256"]=digest(doc["story"])
        s["narrative_shot"]=doc["shots"][b["id"]]; s["narrative_shot_sha256"]=digest(s["narrative_shot"])
    validate_episode(ep)
def validate_scene(b):
    s=b["scene"]; row=s.get("narrative_shot"); story=s.get("narrative_story")
    if not isinstance(row,dict) or not isinstance(story,dict) or s.get("narrative_shot_sha256")!=digest(row) or s.get("narrative_story_sha256")!=digest(story):
        raise ValueError("Missing or stale narrative shot")
    if set(row)!={"focus","start","motion","end","information_gain","composition","hold_reason"}:
        raise ValueError("Invalid narrative shot fields")
    if row["focus"]!=s["editorial_shot"]["focal"] or row["focus"] not in parts(s):
        raise ValueError("Narrative focus must bind editorial focal part")
    for k in ("start","end","information_gain"):
        concrete(row[k],k,b["text"])
    if not isinstance(row["hold_reason"],str): raise ValueError("Hold rationale must be text")
    motion=row["motion"]; events={e["id"] for e in s["graph"].get("events",[])}
    if not isinstance(motion,dict) or set(motion)!=events: raise ValueError("Blocking must cover each actual event")
    for e,desc in motion.items():
        concrete(desc,e,b["text"])
    if motion and normalized(row["start"])==normalized(row["end"]):raise ValueError("Motion blocking needs changed end state")
    if not motion: concrete(row["hold_reason"],"Static shot rationale",b["text"])
    comp=row["composition"]
    if not isinstance(comp,dict) or set(comp)!={"framing","contrast","depth","recognition"}:raise ValueError("Require deliberate shot composition")
    for k,v in comp.items(): concrete(v,k,b["text"])
    for c in s["visual_story"]["clauses"].values():
        for k in ("observable_action","observable_result"):
            concrete(c[k],k,c["phrase"])
    return row
def validate_episode(ep):
    beats=ep["beats"]; story=beats[0]["scene"].get("narrative_story")
    if not isinstance(story,dict) or set(story)!={"central_question","opening_poster","visual_thesis","signature_beat","payoff","chapters"}:raise ValueError("Invalid narrative story")
    for k in ("central_question","opening_poster","visual_thesis","payoff"):
        concrete(story[k],k)
    ids=[b["id"] for b in beats]
    if story["signature_beat"] not in ids:raise ValueError("Signature beat must exist")
    chapters=story["chapters"]; flattened=[];names=set();gains=set()
    if not isinstance(chapters,list) or not chapters:raise ValueError("Require narrative chapters")
    for ch in chapters:
        if not isinstance(ch,dict) or set(ch)!={"id","beats","question","payoff"} or not isinstance(ch["id"],str) or not ch["id"].strip() or ch["id"] in names or not isinstance(ch["beats"],list) or not ch["beats"]:raise ValueError("Invalid chapter")
        names.add(ch["id"]); flattened.extend(ch["beats"])
        concrete(ch["question"],"Chapter question");concrete(ch["payoff"],"Chapter payoff")
    if flattened!=ids:raise ValueError("Chapters must partition beats in order")
    if len(beats)>=24 and len(chapters)<3:raise ValueError("Long narrative requires at least three chapters")
    chapter_by_beat={bid:ch["id"] for ch in chapters for bid in ch["beats"]}
    for b in beats:
        s=b["scene"]
        if s.get("narrative_story")!=story or s["editorial_shot"]["chapter"]!=chapter_by_beat[b["id"]]:raise ValueError("Narrative chapter/episode mismatch")
        row=validate_scene(b); gain=normalized(row["information_gain"])
        if gain in gains:raise ValueError("Repeated information gain; plan distinct progression")
        gains.add(gain)
def rendered_issues(b,data):
    """Detect tiny opening/focal art and tiny actor staging (reviewable warnings)."""
    s=b["scene"]; focal=s["narrative_shot"]["focus"]; short=min(data["width"],data["height"])
    def relative(item):
        if not item or not item.get("visible") or not item.get("painted"):return 0
        x,y,X,Y=item["box"];return max(X-x,Y-y)/short
    from part_quality import focal_geometry
    samples=data["samples"]; issues=[]
    if not any(relative(focal_geometry(s,x,focal))>=.18 for x in samples):
        issues.append("Narrative focal never reaches 18% of short frame dimension")
    if b["id"]==s["narrative_story"]["chapters"][0]["beats"][0]:
        zero=[x for x in samples if x.get("progress")==0]
        if zero and relative(focal_geometry(s,zero[0],focal))<.12:
            issues.append("Opening frame lacks legible focal subject")
    for l in s["layers"]:
        if "character_identity" in l and s["editorial_shot"]["kind"] in {"reaction","detail"}:
            if not any(any(relative(v)>=.25 for k,v in x["parts"].items() if k.startswith(l["id"]+":")) for x in samples):
                issues.append("Reaction/detail actor too small")
    return issues
