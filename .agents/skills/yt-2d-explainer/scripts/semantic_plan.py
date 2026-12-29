"""Script-first V2.3.2 authoring contract. No NLP or external provider is implied."""
import re
from episode_schema import digest, required_text
from visual_intent import tokens, quote

STANDARD = "flat_v2_3_2"
PURPOSES = {"setup", "mechanism", "comparison", "application", "transition", "payoff", "recap"}
BEHAVIORS = {"deform", "settle", "route", "oscillate", "translate", "rotate", "scale", "reveal", "conceal", "act", "model"}
NUMBER_WORDS = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion half quarter twice double triple fourth third percent".split())

def quantity_tokens(text):
    """Conservative candidate detector; a reviewer must find implicit quantities too."""
    return {i for i,x in enumerate(tokens(text)) if x in NUMBER_WORDS or re.fullmatch(r"\d+(?:\.\d+)?",x)}

def editorial(beat):
    return not beat.get("claim_ids") and beat.get("role") in ("hook","transition","cta") and isinstance(beat.get("editorial_exception"),str) and bool(beat["editorial_exception"].strip())

def validate_plan(beat, plan):
    if not isinstance(plan,dict) or set(plan)!={"narration_sha256","claim_ids","entities","clauses","quantities","purpose","new_information","continuity","reuse_reason"}:
        raise ValueError("V2.3.2 requires a separate script-first semantic plan")
    if plan["narration_sha256"]!=digest(beat["text"]) or plan["claim_ids"]!=beat.get("claim_ids",[]):
        raise ValueError("Semantic plan is stale")
    if not beat.get("claim_ids") and not editorial(beat):
        raise ValueError("Factual beat needs claims or valid editorial exception")
    if plan["purpose"] not in PURPOSES: raise ValueError("Unknown storyboard purpose")
    for name in ("new_information","continuity"): required_text(plan,name)
    if not isinstance(plan["reuse_reason"],str): raise ValueError("Reuse rationale must be text")
    entities=plan["entities"]
    if not isinstance(entities,dict) or not entities or any(not isinstance(k,str) or not k or not isinstance(v,str) or not v.strip() for k,v in entities.items()):
        raise ValueError("Declare identifiable essential entities")
    clauses=plan["clauses"]; words=tokens(beat["text"]); cursor=0; ids=set(); used=set()
    if not isinstance(clauses,list) or not clauses: raise ValueError("Require narration clause coverage")
    for c in clauses:
        if set(c)!={"id","phrase","entities","behavior","subject","reference","initial","result"} or not isinstance(c["id"],str) or not c["id"] or c["id"] in ids:
            raise ValueError("Invalid or duplicate clause")
        ids.add(c["id"])
        phrase=tokens(required_text(c,"phrase"))
        if words[cursor:cursor+len(phrase)]!=phrase: raise ValueError("Clauses must cover script in order without gaps")
        cursor+=len(phrase)
        if not isinstance(c["entities"],list) or not c["entities"] or len(set(c["entities"]))!=len(c["entities"]) or not set(c["entities"])<=entities.keys():
            raise ValueError("Unknown or missing clause entities")
        used.update(c["entities"])
        if c["behavior"] not in BEHAVIORS|{"static"}: raise ValueError("Unsupported behavior; extend reusable engine or stop")
        if c["subject"] not in c["entities"]: raise ValueError("Clause must identify acting subject")
        if c["behavior"]!="static":
            if c["reference"] not in c["entities"] or c["reference"]==c["subject"]: raise ValueError("Dynamic action requires distinct reference entity")
        elif c["reference"] is not None: raise ValueError("Static clause does not need action reference")
        required_text(c,"initial");required_text(c,"result")
    if cursor!=len(words) or used!=set(entities): raise ValueError("Narration or essential entity lacks clause coverage")
    covered=set()
    if not isinstance(plan["quantities"],list): raise ValueError("Quantities must be a list")
    for q in plan["quantities"]:
        if set(q)!={"phrase","value","unit","explanation"}: raise ValueError("Invalid quantity")
        quote(beat["text"],q["phrase"]); p=tokens(q["phrase"])
        i=next(i for i in range(len(words)) if words[i:i+len(p)]==p)
        covered.update(range(i,i+len(p)))
        from cinematic import number
        number(q["value"],-1e12,1e12); required_text(q,"unit");required_text(q,"explanation")
    if quantity_tokens(beat["text"])-covered: raise ValueError("Explicit quantitative candidate lacks semantic requirement")
    return plan

def lock_plan(beats, document):
    if not isinstance(document,dict) or set(document)!={"script_sha256","beats"} or document["script_sha256"]!=digest([(b["id"],b["text"],b["claim_ids"]) for b in beats]):
        raise ValueError("Supply separately authored semantic plan tied to locked script")
    if set(document["beats"])!={b["id"] for b in beats}: raise ValueError("Semantic plan needs every beat")
    return {b["id"]:validate_plan(b,document["beats"][b["id"]]) for b in beats}

def brief():
    return {"stage":"Before scene assignment, independently read locked narration; no inference from existing art",
            "script_sha256":"digest([[id,text,claim_ids], ...])","beats":"Map beat IDs to semantic plans",
            "clauses":"Partition complete narration in order. Map essential entities, acting subject, stationary reference, initial state, behavior and visible result.",
            "quantities":"Detect explicit and implicit educational quantities; bind later to actual model, geometry or reviewed omission.",
            "purposes":sorted(PURPOSES),"behaviors":sorted(BEHAVIORS),
            "warning":"Structural coverage is not semantic truth. Independent rendered review is mandatory."}
