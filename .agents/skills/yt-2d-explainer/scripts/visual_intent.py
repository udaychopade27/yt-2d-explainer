"""V2.3 authored, script-bound requirements; deterministic checks, not an AI fact checker."""
import math
import re
from episode_schema import digest
from scene_graph import evaluate

NUMBERS=dict(zip("zero one two three four five six seven eight nine ten eleven twelve".split(),range(13)))

def tokens(text):
    return re.findall(r"[\w]+(?:\.\d+)?",text.casefold())

def quote(text, phrase):
    if not isinstance(phrase,str) or not phrase.strip(): raise ValueError("Nonempty source phrase required")
    a,b=tokens(text),tokens(phrase)
    if not b or sum(a[i:i+len(b)]==b for i in range(len(a)))!=1:
        raise ValueError("Visual intent phrase must be unique in narration")

def nonempty(value):
    return isinstance(value,str) and bool(value.strip())

def validate_intent(beat):
    scene=beat["scene"]; g=scene["graph"]; contract=scene.get("intent")
    fields={"narration_sha256","claim_ids","entities","actions","parameters","contacts","distinct","review_notes"}
    if not isinstance(contract,dict) or set(contract)!=fields: raise ValueError("V2.3 visual intent contract required")
    if contract["narration_sha256"]!=digest(beat["text"]) or contract["claim_ids"]!=beat.get("claim_ids",[]): raise ValueError("Visual intent narration or claims changed")
    layers={l["id"]:l for l in scene["layers"]}; entities=g["entities"]; events={e["id"]:e for e in g.get("events",[])}
    for k in ("entities","actions","parameters","contacts","distinct"):
        if not isinstance(contract[k],list): raise ValueError("Visual intent lists required")
    if not contract["entities"] or not nonempty(contract["review_notes"]): raise ValueError("Declare required subject and review notes")
    bound=set()
    for item in contract["entities"]:
        if not isinstance(item,dict) or set(item)!={"phrase","layer","meaning"} or item["layer"] not in entities or not nonempty(item["meaning"]): raise ValueError("Missing required visual entity")
        quote(beat["text"],item["phrase"]);bound.add(item["layer"])
    if set(entities)!=bound: raise ValueError("Every required entity must be linked to narration")
    event_ids=set()
    for item in contract["actions"]:
        if not isinstance(item,dict) or set(item)!={"phrase","event","layer","channel","delta_min","direction"}: raise ValueError("Invalid observable action")
        quote(beat["text"],item["phrase"])
        e=events.get(item["event"]); lid=item["layer"]; ch=item["channel"]
        if not e or lid not in entities or ch not in ("x","y","rotation","scale","opacity") or item["direction"] not in ("increase","decrease"): raise ValueError("Invalid action binding")
        # Evaluate only the named event, with other events held at their initial state.
        ws={k:([0,.5] if k==item["event"] else [.5,1]) for k in events}
        before=evaluate(scene,0,ws)["values"][lid][ch];after=evaluate(scene,.5,ws)["values"][lid][ch]
        delta=(after-before)*(1 if item["direction"]=="increase" else -1)
        threshold=item["delta_min"]
        if type(threshold) not in (int,float) or not math.isfinite(threshold) or threshold<=0 or delta+1e-8<threshold: raise ValueError("Narrated action lacks required observable change")
        event_ids.add(item["event"])
    if event_ids!=set(events): raise ValueError("Every event requires observable action evidence")
    for item in contract["parameters"]:
        if not isinstance(item,dict) or set(item)!={"phrase","model_index","field","value"}: raise ValueError("Invalid numeric requirement")
        quote(beat["text"],item["phrase"]); i=item["model_index"]; value=item["value"]
        if type(i) is not int or not 0<=i<len(g.get("models",[])) or type(value) not in (float,int) or not math.isfinite(value): raise ValueError("Invalid numeric requirement")
        # Require explicit numeric words/digits where possible; other quantitative
        # inferences must be explained in review, not inferred by the tool.
        stated=[NUMBERS[t] if t in NUMBERS else float(t) for t in tokens(item["phrase"]) if t in NUMBERS or re.fullmatch(r"\d+(?:\.\d+)?",t)]
        if stated and value not in stated: raise ValueError("Numeric requirement contradicts quoted narration")
        actual=g["models"][i].get(item["field"])
        if type(actual) not in (int,float) or not math.isclose(actual,value,rel_tol=1e-8,abs_tol=1e-8): raise ValueError("Scene model contradicts narrated numeric requirement")
    for item in contract["contacts"]:
        if not isinstance(item,dict) or set(item)!={"child","parent","kind"} or not any(all(r.get(k)==v for k,v in item.items()) for r in g.get("relations",[])): raise ValueError("Required physical contact missing")
    for pair in contract["distinct"]:
        if not isinstance(pair,list) or len(pair)!=2 or pair[0]==pair[1] or any(x not in entities for x in pair): raise ValueError("Invalid distinct entities")
        a,b=(layers[x] for x in pair)
        if a.get("svg",a.get("asset"))==b.get("svg",b.get("asset")): raise ValueError("Distinct required entities share identical artwork")
    return contract

def brief():
    return {"required_for_new_projects":"intent", "narration_sha256":"digest of exact beat text",
            "claim_ids":"copy exact claim IDs","entities":"bind every essential entity to a unique narration phrase and subject layer",
            "actions":"bind each event to observable direction/channel/minimum displacement; author static rationale when appropriate",
            "parameters":"bind each explicit quantitative relationship to a model field; human review completeness",
            "contacts":"list physical support and interaction relationships","distinct":"pairs of entities whose art must differ",
            "review_notes":"explain semantic coverage, any caveats, and visible result; no automatic approval"}
