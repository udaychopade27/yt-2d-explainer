"""Action-first intent, measurable relationships and independent creative evidence.

The lexical checks are conservative candidate detectors, not AI understanding.
An independent reviewer must verify meaning, source support and visual quality.
"""
import re
import math
from episode_schema import digest
from visual_contract import parts
from visual_intent import tokens, quote

STANDARD = "flat_v2_3_7"
FAMILIES = {
    "transport": {"translate", "route", "settle", "model"},
    "flow": {"route", "model"}, "rotation": {"rotate", "oscillate", "model"},
    "compression": {"deform", "scale"}, "expansion": {"deform", "scale"},
    "opening": {"rotate", "translate", "model"}, "closing": {"rotate", "translate", "model"},
    "reveal": {"reveal"}, "conceal": {"conceal"}, "contact": {"translate", "act", "model"},
    "acting": {"act"}, "static": {"static"}, "model": {"model"},
}
CANDIDATES = {
    "rotation": r"\b(rotat\w*|spin\w*)\b",
    "compression": r"\b(compress\w*|squeez\w*|shrink\w*)\b",
    "expansion": r"\b(expand\w*|enlarg\w*|inflat\w*|grow\w*)\b",
    "conceal": r"\b(disappear\w*|vanish\w*|fade\s+out)\b",
    "opening": r"\b(open|opens|opened|opening)\b",
    "closing": r"\b(close|closes|closed|closing)\b",
    "acting": r"\b(walk|walks|walked|walking|reach|reaches|reached|reaching)\b",
}
def description(value, label):
    if not isinstance(value,str) or len(tokens(value))<3 or re.fullmatch(r"(stage|step|state|beat|scene)\s*\d+.*",value.strip(),re.I):
        raise ValueError(label+": require concrete observable detail")
    return " ".join(tokens(value))

def bind(ep, assignments):
    doc=assignments.get("action_intent")
    ids={b["id"] for b in ep["beats"]}
    if not isinstance(doc,dict) or set(doc)!={"script_sha256","beats"} or doc["script_sha256"]!=digest([(b["id"],b["text"],b["claim_ids"]) for b in ep["beats"]]) or set(doc["beats"])!=ids:
        raise ValueError("Require script-locked V2.3.7 action intent")
    for b in ep["beats"]:
        s=b["scene"];s["action_intent"]=doc["beats"][b["id"]];s["action_intent_sha256"]=digest(s["action_intent"])
    validate_episode(ep)

def validate_scene(b):
    s=b["scene"]; d=s.get("action_intent")
    if not isinstance(d,dict) or set(d)!={"clauses","claims","grounding","shot_purpose"} or digest(d)!=s.get("action_intent_sha256"):
        raise ValueError("Missing/stale action intent")
    description(d["shot_purpose"],"Shot purpose")
    if set(d["claims"])!=set(b["claim_ids"]):raise ValueError("Every claim requires source support")
    for claim in d["claims"].values():
        if set(claim)!={"source_url","locator","support","limitations"} or not isinstance(claim["source_url"],str) or not claim["source_url"].startswith(("https://","http://")):
            raise ValueError("Require claim source and locator")
        for k in ("locator","support","limitations"):
            if not isinstance(claim[k],str) or not claim[k].strip():raise ValueError("Missing claim "+k)
    clauses={c["id"]:c for c in s["semantic_plan"]["clauses"]}
    tracks={t["clause"]:t for t in s["behaviors"]}; events={e["id"]:e for e in s["graph"].get("events",[])}
    if set(d["clauses"])!=set(clauses):raise ValueError("Action intent must cover every clause")
    available=parts(s)
    for cid,c in clauses.items():
        row=d["clauses"][cid];family=row.get("family")
        if set(row)!={"family","trigger","before","after","representation","context","timing","relationships"} or family not in FAMILIES or c["behavior"] not in FAMILIES[family]:
            raise ValueError(cid+": incompatible intended action and behavior")
        quote(c["phrase"],row["trigger"])
        before=description(row["before"],"Before");after=description(row["after"],"After")
        if family!="static" and before==after:raise ValueError("Action requires changed outcome")
        if row["representation"] not in ("literal","diagram","abstract") or not isinstance(row["context"],str):raise ValueError("Invalid representation")
        candidates={k for k,p in CANDIDATES.items() if re.search(p,c["phrase"],re.I)}
        if candidates-{family}:
            if row["representation"]=="literal":raise ValueError("Literal action phrase conflict; split or use correct behavior")
            description(row["context"],"Action phrase conflict requires contextual explanation")
        t=tracks.get(cid)
        if t:
            e=events[t["event"]]
            if tokens(e["phrase"])!=tokens(row["trigger"]):raise ValueError("Animation must use declared trigger")
            timing=row["timing"]
            if not isinstance(timing,dict) or set(timing)!={"mode","tail","reason"} or timing["mode"] not in ("spoken","fixed") or type(timing["tail"]) not in (int,float) or not 0<=timing["tail"]<=2:
                raise ValueError("Require authored timing")
            description(timing["reason"],"Timing reason")
            if timing["mode"]=="fixed" and timing["tail"]!=0:raise ValueError("Fixed timing cannot have spoken tail")
            q=t["parameters"]
            if family in ("compression","expansion"):
                factors=q.get("factors",[q.get("factor",1)]); sign=-1 if family=="compression" else 1
                if not any(sign*(x-1)>.05 for x in factors) or any(sign*(x-1)<-.01 for x in factors):
                    raise ValueError("Deformation contradicts intended direction")
        elif row["timing"] is not None:raise ValueError("Static clause cannot claim action timing")
        relations=row["relationships"]
        if not isinstance(relations,list):raise ValueError("Relationships must be a list")
        if family in ("contact","opening","closing") and not relations:raise ValueError("Action needs measurable relationship")
        for r in relations:
            if set(r)!={"a","b","anchor_a","anchor_b","kind","when","tolerance"} or r["a"]==r["b"] or any(x not in available for x in (r["a"],r["b"])) or r["kind"] not in ("contact","separation") or r["when"] not in ("start","end","all") or type(r["tolerance"]) not in (int,float) or not .001<=r["tolerance"]<=.05:
                raise ValueError("Invalid measurable relationship")
            if t and t["subject"] not in (r["a"],r["b"]):
                subject=available[t["subject"]]
                if not any(available[r[k]] in list(subject.iter()) for k in ("a","b")):raise ValueError("Relationship must involve action subject or its bound descendant")
            for k in ("anchor_a","anchor_b"):
                if not isinstance(r[k],list) or len(r[k])!=2 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>10000 for x in r[k]):raise ValueError("Invalid part anchor")
    for eid in events:
        timings=[d["clauses"][t["clause"]]["timing"] for t in tracks.values() if t["event"]==eid]
        if timings and any(x!=timings[0] for x in timings):raise ValueError("Shared event timing differs between clauses")
    ground=d["grounding"]
    actors={l["id"] for l in s["layers"] if "character_identity" in l}
    if not isinstance(ground,dict) or set(ground)!=actors:raise ValueError("Grounding decision required for every actor")
    for actor,reason in ground.items():
        walking=any(t["kind"]=="act" and t["parameters"]["gesture"]=="walk" and t["subject"].startswith(actor+":") for t in tracks.values())
        if walking and reason!="grounded":raise ValueError("Walking must be grounded")
        if reason=="grounded":
            if not any(v["kind"]=="ground" and v["a"].startswith(actor+":") and v["when"]=="all" for v in s["visual_contract"]["checks"]):raise ValueError("Grounded actor has no actual ground check")
        else:description(reason,"Grounding exception")
    return d

def signature(s):
    # Strip cosmetic color, identifiers and metadata; keep geometry and mechanics.
    import xml.etree.ElementTree as ET
    def node(n):
        return (n.tag.split("}")[-1],sorted((k,v) for k,v in n.attrib.items() if k not in {"fill","stroke","id","class","data-visual-part","opacity"}),[node(c) for c in n])
    art=[node(ET.fromstring(l["svg"])) for l in s["layers"] if l["role"]=="subject" and l.get("svg")]
    return digest([sorted(art,key=repr),[(t["kind"],t["parameters"]) for t in s["behaviors"]]])

def validate_episode(ep):
    seen={};history=[]
    for b in ep["beats"]:
        d=validate_scene(b);s=b["scene"]; sig=signature(s)
        if sig in seen and not s["semantic_plan"]["reuse_reason"].strip():raise ValueError(b["id"]+": repeated foreground geometry/action needs specific reuse rationale")
        seen[sig]=b["id"];history.append(sig)
    # Multi-shot periodic reuse is reviewable, not automatically aesthetic failure.
    return history

def repetition_issues(beats):
    h=[signature(b["scene"]) for b in beats]; issues=[]
    for n in range(2,9):
        for i in range(len(h)-3*n+1):
            if h[i:i+n]==h[i+n:i+2*n]==h[i+2*n:i+3*n]:
                issues.append(f"{beats[i]['id']}: repetitive {n}-shot cycle; verify chapter progression")
    return sorted(set(issues))

def rendered_issues(b,data,schedule):
    s=b["scene"];short=min(data["width"],data["height"]); issues=[]
    tracks={t["clause"]:t for t in s["behaviors"]}
    def point(part,anchor):
        a,b,c,d,e,f=part["matrix"];x,y=anchor;return (a*x+c*y+e,b*x+d*y+f)
    for cid,row in s["action_intent"]["clauses"].items():
        a,z=schedule[tracks[cid]["event"]] if cid in tracks else (0,1)
        for r in row["relationships"]:
            moments=[a] if r["when"]=="start" else [z] if r["when"]=="end" else [a+(z-a)*i/8 for i in range(9)]
            for t in moments:
                sample=min(data["samples"],key=lambda x:abs(x["progress"]-t))
                p,q=(sample["parts"][r[k]] for k in ("a","b"))
                pa,pb=point(p,r["anchor_a"]),point(q,r["anchor_b"])
                def inside(p,xy):
                    x,y,X,Y=p["neutral"];pad=short*.025
                    return x-pad<=xy[0]<=X+pad and y-pad<=xy[1]<=Y+pad
                if not inside(p,pa) or not inside(q,pb):
                    issues.append(cid+": anchor outside painted part bounds");break
                distance=math.dist(pa,pb)/short
                if not p["visible"] or not q["visible"] or (distance>r["tolerance"] if r["kind"]=="contact" else distance<r["tolerance"]):
                    issues.append(cid+": rendered relationship failed");break
    # Face legibility: fully covered head is an actionable defect for a speaking/reacting actor.
    for layer in s["layers"]:
        if "character_identity" not in layer:continue
        head=layer["id"]+":head"
        samples=[x["parts"][head] for x in data["samples"] if head in x["parts"] and x["parts"][head]["visible"]]
        if samples and all(x.get("paint_probes",0)>0 and x.get("paint_hits",0)==0 for x in samples):issues.append(head+": head entirely occluded in rendered samples")
    return issues

def claim_issues(ep,research):
    indexed={c["id"]:c for c in research.get("claims",[])}
    out=[]
    for b in ep["beats"]:
        for cid,row in b["scene"]["action_intent"]["claims"].items():
            c=indexed.get(cid,{})
            if row["source_url"]!=c.get("url") or row["locator"]!=c.get("locator"):
                out.append(b["id"]+":"+cid+": action evidence does not match research source/locator")
    return out

def review_issues(ep,review,report,folder):
    from pathlib import Path
    from release_manifest import sha
    issues=[]; records=review.get("action_evidence",{}); expected=set()
    for i,b in enumerate(ep["beats"]):
        s=b["scene"]; tracks={t["clause"]:t for t in s["behaviors"]}
        for cid,row in s["action_intent"]["clauses"].items():
            key=b["id"]+":"+cid;expected.add(key);v=records.get(key,{})
            if not all(v.get(k) is True for k in ("intent_correct","source_verified","visible_progression","context_verified")):issues.append(key+": independent intent/source review incomplete")
            if not isinstance(v.get("observation"),str) or len(tokens(v["observation"]))<6:issues.append(key+": describe observed action and consequence")
            event=tracks.get(cid)
            if event:
                j=next(j for j,e in enumerate(s["graph"]["events"]) if e["id"]==event["event"])
                names=[f"event_{i:03d}_{j:02d}_{k}.png" for k in range(3)]
            else:names=[f"geometry_{i:03d}.json"]
            try:
                if v.get("evidence_hashes")!={n:sha(Path(folder)/n) for n in names}:issues.append(key+": stale/missing rendered evidence")
            except OSError:issues.append(key+": missing rendered evidence files")
    if set(records)!=expected:issues.append("Review every action intent")
    for key in ("storytelling","meaningful_animation","visual_comprehension"):
        score=review.get("creative_scores",{}).get(key)
        if type(score) not in (int,float) or not 8.5<=score<=10:issues.append("Creative score below threshold: "+key)
    if review.get("audio_listened") is not True:issues.append("Continuous audio-visual playback review required")
    return issues
