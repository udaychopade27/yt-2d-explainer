"""Independent script coverage and rendered visual obligations.

This is conservative contract validation, not natural-language understanding
or an automatic creative approval.
"""
import math
import re
from collections import Counter
from episode_schema import digest
from visual_intent import tokens
from creative_v238 import concrete
from visual_contract import parts

STANDARD = "flat_v2_3_9"
COMPOUND = re.compile(r"\b(?:and|but|then|while|whereas|because|before|after|so that)\b|;")
KINDS = {"action", "relationship", "state", "quantity", "context"}

def verify_analysis(text, analysis, clauses):
    if set(analysis) != {"narration_sha256","obligations","unsplit_reason"} or analysis["narration_sha256"] != digest(text):
        raise ValueError("Independent analysis must lock exact narration")
    rows = analysis["obligations"]
    if not isinstance(rows,list) or not rows:
        raise ValueError("Independent analysis requires ordered obligations")
    offset=0
    for row in rows:
        if set(row)!={"id","phrase","kind","entities","evidence","clause"} or row["kind"] not in KINDS:
            raise ValueError("Invalid independent obligation")
        words=tokens(row["phrase"])
        if not words or tokens(text)[offset:offset+len(words)]!=words:
            raise ValueError("Independent obligations must partition narration in order")
        offset+=len(words)
        concrete(row["evidence"],"Independent visible evidence")
        if not isinstance(row["entities"],list) or not row["entities"]:raise ValueError("Obligation requires entities")
    if offset!=len(tokens(text)) or len({r["id"] for r in rows})!=len(rows):
        raise ValueError("Missing or duplicate narration obligation")
    if len(rows)==1 and COMPOUND.search(text):
        concrete(analysis["unsplit_reason"],"Compound narration requires decomposition or explicit justification")
    elif analysis["unsplit_reason"]:
        raise ValueError("Unsplit rationale only for single compound obligation")
    ids={c["id"]:c for c in clauses}
    if set(ids)!={r["clause"] for r in rows}:raise ValueError("Every obligation and clause must be mapped")
    if len(rows)!=len(ids):raise ValueError("Separate obligations require distinct clause mappings")
    for r in rows:
        c=ids[r["clause"]]
        if tokens(c["phrase"])!=tokens(r["phrase"]) or set(c["entities"])!=set(r["entities"]):
            raise ValueError("Clause differs from independently locked obligation")

def validate_scene(beat):
    s=beat["scene"]
    if s.get("style")!=STANDARD:raise ValueError("Expected V2.3.9 scene visual standard")
    d=s.get("direction_v239")
    if not isinstance(d,dict) or set(d)!={"analysis","storyboard"} or digest(d)!=s.get("direction_v239_sha256"):
        raise ValueError("Missing/stale V2.3.9 direction")
    verify_analysis(beat["text"],d["analysis"],s["semantic_plan"]["clauses"])
    st=d["storyboard"]
    if set(st)!={"start","change","end","focus","reason","feature_parts"}:raise ValueError("Invalid storyboard")
    for k in ("start","change","end","reason"):concrete(st[k],"Storyboard "+k)
    if tokens(st["start"])==tokens(st["end"]):raise ValueError("Storyboard must show information gain")
    available=parts(s)
    if st["focus"]!=s["editorial_shot"]["focal"] or st["focus"] not in available:
        raise ValueError("Storyboard focus must bind rendered focal part")
    for entity, refs in st["feature_parts"].items():
        if entity not in s["entity_parts"] or not isinstance(refs,list) or not refs or len(refs)!=len(set(refs)):
            raise ValueError("Invalid art feature binding")
        if any(ref not in available or ref.split(":")[0]!=s["entity_parts"][entity].split(":")[0] for ref in refs):
            raise ValueError("Art features require actual tagged geometry")
    if set(st["feature_parts"])!=set(s["entity_parts"]):raise ValueError("Every entity needs visible art feature evidence")
    layers={l["id"]:l for l in s["layers"]}
    for a in s["direction_v238"]["attachments"]:
        if any(t["reference"].split(":")[0]==a["child"].split(":")[0] for t in s["behaviors"] if t["kind"]!="model"):
            raise ValueError("Attached object cannot be a stationary action reference; use a world anchor")
        layer,part=a["parent"].split(":",1)
        if "character_identity" in layers[layer] and part not in {"left_hand","right_hand"}:
            raise ValueError("Character attachment requires an actual hand anchor")
        if "character_identity" in layers[layer]:
            hand=available[a["parent"]]
            if hand.tag.split("}")[-1]!="ellipse" or a["parent_anchor"]!=[float(hand.attrib["cx"]),float(hand.attrib["cy"])]:
                raise ValueError("Hand anchor differs from rendered hand geometry")


def painted(p):
    return p.get("visible") is True and p.get("paint_hits",0)>0

def rendered_issues(beat,data,schedule):
    s=beat["scene"]; issues=[]; samples=data["samples"]
    def report(label,ref,seq):
        if not seq or any(not painted(x["parts"].get(ref,{})) for x in seq):
            issues.append(label+": "+ref+" missing visible paint")
    for a in ([] if "execution_v241" in s else s["direction_v238"]["attachments"]):
        start=schedule[a["event"]][0]
        report("Attachment",a["child"],[x for x in samples if x["progress"]>=start-1e-8])
    tracks={t["clause"]:t for t in s["behaviors"]}
    for c in s["semantic_plan"]["clauses"]:
        t=tracks.get(c["id"])
        if not t:continue
        lo,hi=schedule[t["event"]]
        seq=[x for x in samples if lo-1e-8<=x["progress"]<=hi+1e-8]
        # Reveal/conceal have intentionally invisible endpoints.
        for ref in (t["subject"],t["reference"]):
            if ref==t["subject"] and t["kind"] in ("reveal","conceal"):
                seq2=seq[-1:] if t["kind"]=="reveal" else seq[:1]
            else:seq2=seq
            report("Clause "+c["id"],ref,seq2)
    # Compare BOTH endpoints of an angular/travel relationship; a stationary
    # reference must not be presented as a turning compared wheel.
    for cid,row in s["direction_v238"]["clauses"].items():
        if cid not in tracks:continue
        lo,hi=schedule[tracks[cid]["event"]]
        seq=[x for x in samples if lo-1e-8<=x["progress"]<=hi+1e-8]
        for q in row["constraints"]:
            if q["kind"] not in ("equal_rotation","unequal_rotation","equal_travel","unequal_travel"):continue
            for key in ("a","b"):
                ref=s["entity_parts"][q[key]]
                report("Compared subject",ref,seq)
                values=[x["parts"].get(ref,{}) for x in seq]
                if len(values)<2:continue
                try:
                    if q["kind"].endswith("rotation"):
                        angles=[math.atan2(p["matrix"][1],p["matrix"][0]) for p in values]
                        delta=sum(abs(math.atan2(math.sin(b-a),math.cos(b-a))) for a,b in zip(angles,angles[1:]))
                        if delta<math.radians(2):issues.append(cid+": stationary compared rotation "+ref)
                    else:
                        centers=[((p["neutral"][0]+p["neutral"][2])/2,(p["neutral"][1]+p["neutral"][3])/2) for p in values]
                        if max(math.dist(centers[0],x) for x in centers)<min(data["width"],data["height"])*.005:
                            issues.append(cid+": stationary compared travel "+ref)
                except (KeyError,IndexError):issues.append(cid+": incomplete comparison evidence")
    return sorted(set(issues))

def sequence_issues(beats):
    from sequence_v238 import signature
    rows=[b for b in beats if b.get("scene",{}).get("style")==STANDARD]
    result=[]
    sig=[signature(b) for b in rows]
    for p in range(1,min(8,len(rows)//3)+1):
        for i in range(len(rows)-3*p+1):
            if sig[i:i+p]==sig[i+p:i+2*p]==sig[i+2*p:i+3*p]:
                result.append(rows[i]["id"]+f": repeated {p}-shot geometry across three cycles; prove distinct viewer information")
    return sorted(set(result))
