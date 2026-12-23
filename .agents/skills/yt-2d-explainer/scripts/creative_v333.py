"""Opt-in V2.3.3 authoring, duration and causal evidence contracts.
All heuristics are review aids, not automatic scientific or aesthetic approval.
"""
import math,re
from episode_schema import digest, PROFILES, required_text
from visual_intent import tokens, quote
STANDARD="flat_v2_3_3"
SHOTS={"problem","demonstration","closeup","cutaway","comparison","process","application","recap","transition"}

def duration_bounds(ep):
    lo,hi,_=PROFILES[ep["format"]]
    return max(lo,ep["target_seconds"]*.9),min(hi,ep["target_seconds"]*1.1)

def duration_check(ep, seconds=None):
    lo,hi=duration_bounds(ep)
    n=sum(len(tokens(b["text"])) for b in ep["beats"])
    if seconds is None:
        if n*60/90<lo or n*60/180>hi:
            raise ValueError(f"Script length {n} words implausible for {lo:g}–{hi:g}s at 90–180 WPM")
    elif not math.isfinite(seconds) or not lo<=seconds<=hi:
        raise ValueError(f"Actual duration {seconds:.2f}s outside target tolerance {lo:g}–{hi:g}s")
    return {"words":n,"range_seconds":[lo,hi],"actual_seconds":seconds}

def candidates(text):
    # Conservative article-led noun candidates, not a complete NLP parser.
    return sorted(set(re.findall(r"\b(?:a|an|the)\s+([a-z][a-z-]*)",text.casefold())))

def lock(ep, document):
    if not isinstance(document,dict) or document.get("script_sha256")!=digest([(b["id"],b["text"],b["claim_ids"]) for b in ep["beats"]]) or set(document.get("beats",{}))!={b["id"] for b in ep["beats"]}:
        raise ValueError("Require separate creative brief tied to script")
    if set(document)!={"script_sha256","beats"}:raise ValueError("Invalid creative brief schema")
    return document["beats"]

def validate(beat):
    from visual_contract import parts
    s=beat["scene"]; p=s["semantic_plan"]; c=s.get("creative_plan")
    if not isinstance(c,dict) or c.get("narration_sha256")!=digest(beat["text"]) or digest(c)!=s.get("creative_plan_sha256"):
        raise ValueError("Missing or stale independently locked creative plan")
    if c.get("shot") not in SHOTS: raise ValueError("Explicit editorial shot purpose required")
    required_text(c,"visual_question");required_text(c,"visible_payoff")
    mentions=c.get("mentions")
    if not isinstance(mentions,dict) or set(mentions)!=set(candidates(beat["text"])):
        raise ValueError("Account for every article-led entity candidate")
    for word,m in mentions.items():
        if not isinstance(m,dict):raise ValueError("Invalid mention")
        if m.get("entity") not in p["entities"]:
            required_text(m,"review_reason")
        elif word not in tokens(p["entities"][m["entity"]]) and word not in tokens(m["entity"]):
            raise ValueError("Mention does not match declared entity")
    available=parts(s); art=c.get("art")
    if not isinstance(art,dict) or set(art)!=set(p["entities"]):
        raise ValueError("Describe recognizable art for each entity")
    for entity,a in art.items():
        node=available[s["entity_parts"][entity]]
        required_text(a,"recognition_cue")
        shapes=[x for x in node.iter() if x.tag.split("}")[-1] in {"path","ellipse","rect","circle","polygon","polyline","line"}]
        if a.get("form")=="illustration":
            if len(shapes)<2:raise ValueError("Bare primitive cannot establish recognizable illustration: "+entity)
        elif a.get("form")=="symbol":
            required_text(a,"review_reason")
        else:raise ValueError("Unknown art form")
    outcomes=c.get("outcomes")
    if not isinstance(outcomes,dict) or set(outcomes)!={x["id"] for x in p["clauses"]}:raise ValueError("Every clause needs distinct visual outcome")
    for clause in p["clauses"]:
        o=outcomes[clause["id"]]; required_text(o,"observable_result")
        if not isinstance(o.get("entities"),list) or not set(clause["entities"])<=set(o["entities"])<=set(p["entities"]):raise ValueError("Outcome omits clause entities")
        if re.search(r"\b(because|therefore|causes?|results? in|so that)\b",clause["phrase"],re.I):
            if not any(x.get("clause")==clause["id"] for x in s.get("causal_checks",[])):
                required_text(o,"causal_review_reason")
    from causal_models import validate_checks
    validate_checks(s)
    return c

def bind(ep, assignments):
    plans=lock(ep,assignments.get("creative_plan"))
    for b in ep["beats"]:
        c=plans[b["id"]];b["scene"]["creative_plan"]=c;b["scene"]["creative_plan_sha256"]=digest(c)
