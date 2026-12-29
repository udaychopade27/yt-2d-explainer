"""Script-locked creative direction, compositional and continuity contracts.

The author/agent supplies original visual direction. The deterministic renderer
checks the contract; it does not claim to infer aesthetics or narrative truth.
"""
import math,re
from episode_schema import digest,required_text
from visual_contract import parts
from character_v234 import validate_identity,actor,EXPRESSIONS
from illustration_v234 import PROFILES
STANDARD="flat_v2_3_4"
MODES={"mechanism","character","process","comparison","environment","abstract","mixed"}
SHOTS={"establishing","action","detail","cutaway","comparison","reaction","reveal","payoff","transition","recap"}
SCORES={"appeal":8.5,"script_alignment":9,"recognizability":9,"continuity":8.5,"meaningful_animation":8.5,"sync":9,"thumbnail":8.5}
CHECKS={f"CR-{n:02d}" for n in range(1,14)}

def brief(ep):
    return {"script_sha256":digest([(b["id"],b["text"],b["claim_ids"]) for b in ep["beats"]]),
            "direction_fields":["objective","audience","tone","style","palette","mode","hook","payoff","characters"],
            "modes":sorted(MODES),"shot_kinds":sorted(SHOTS),
            "shots":[{"id":b["id"],"narration":b["text"],"claim_ids":b["claim_ids"]} for b in ep["beats"]],
            "instruction":"Independently author direction and shot intent before drawing. Resolve every entity/action; do not invent generic filler or approve your own work."}

def direction(doc):
    if not isinstance(doc,dict) or set(doc)!={"objective","audience","tone","style","palette","mode","hook","payoff","characters"}:
        raise ValueError("Independent art direction required")
    for field in ("objective","audience","tone","style","hook","payoff"):required_text(doc,field)
    colors=doc["palette"]
    if not isinstance(colors,list) or not 4<=len(colors)<=8 or len(set(colors))!=len(colors) or any(not isinstance(c,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",c) for c in colors):
        raise ValueError("Declare a deliberate 4–8 color palette")
    if doc["mode"] not in MODES: raise ValueError("Unknown narrative mode")
    if not isinstance(doc["characters"],dict): raise ValueError("Character bible must be an object")
    for key,value in doc["characters"].items():
        validate_identity(value)
        if key!=value["id"]:raise ValueError("Character bible ID mismatch")
    if doc["mode"]=="character" and not doc["characters"]:raise ValueError("Character-led story requires a character bible")
    return doc

def bind(ep, assignments):
    doc=assignments.get("direction_plan")
    expected=digest([(b["id"],b["text"],b["claim_ids"]) for b in ep["beats"]])
    if not isinstance(doc,dict) or set(doc)!={"script_sha256","direction","shots"} or doc["script_sha256"]!=expected or set(doc["shots"])!={b["id"] for b in ep["beats"]}:
        raise ValueError("Supply script-locked creative direction and shot plan before materialization")
    d=direction(doc["direction"])
    for b in ep["beats"]:
        s=b["scene"]; s["creative_direction"]=d;s["direction_sha256"]=digest(d)
        s["editorial_shot"]=doc["shots"][b["id"]];s["editorial_shot_sha256"]=digest(s["editorial_shot"])
    validate_episode(ep)

def _visible_shapes(node):
    return [x for x in node.iter() if x.tag.split("}")[-1] in {"path","ellipse","rect","circle","polygon","polyline","line"}]

def validate_art(beat):
    s=beat["scene"]; available=parts(s)
    profiles=PROFILES
    if s.get("style") in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from illustration_v235 import PROFILES as profiles
    if s.get("style") in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from illustration_v236 import PROFILES as profiles
    if s.get("style") in ("flat_v2_3_8","flat_v2_3_9"):
        from illustration_v238 import PROFILES as profiles
    if s.get("style")=="flat_v2_3_9":
        from illustration_v239 import PROFILES as profiles
    for entity,art in s["creative_plan"]["art"].items():
        target=available[s["entity_parts"][entity]]
        if art["form"]=="symbol":
            required_text(art,"review_reason")
            continue
        profile=required_text(art,"profile")
        components=art.get("components")
        if not isinstance(components,dict) or len(components)<2 or len(set(components.values()))!=len(components):
            raise ValueError("Illustration requires distinct actual recognition components")
        # Components must be descendants of the represented entity. They may
        # be SVG groups or actual visible geometry, not names on empty shapes.
        descendants=set(target.iter())-{target}
        shapes=_visible_shapes(target)
        if profile in profiles and not profiles[profile]<=components.keys():
            raise ValueError("Missing recognition cues for "+profile)
        if profile not in profiles and profile!="custom":
            raise ValueError("Unknown recognition profile")
        if any(v not in available or available[v] not in descendants or not _visible_shapes(available[v]) for v in components.values()):
            raise ValueError("Recognition components must bind actual descendant geometry")
        if len({x.tag.split("}")[-1] for x in shapes})<2 and all(x.tag.split("}")[-1] in {"rect","line","circle"} for x in shapes):
            raise ValueError("Generic primitives alone cannot establish object recognizability")
        if profile=="custom":required_text(art,"silhouette_reason")

def validate_scene(beat):
    s=beat["scene"]; d=direction(s.get("creative_direction"))
    shot=s.get("editorial_shot")
    if s.get("direction_sha256")!=digest(d) or not isinstance(shot,dict) or s.get("editorial_shot_sha256")!=digest(shot):
        raise ValueError("Creative direction or shot plan stale")
    required={"kind","chapter","world","focal","depth","purpose","new_information","transition_reason","state_in","state_out","continuity_break","composition_reason","characters","grounded"}
    if set(shot)!=required or shot["kind"] not in SHOTS or shot["depth"] not in {"layered","diagram","minimal"}:
        raise ValueError("Invalid editorial shot plan")
    for field in ("chapter","world","purpose","new_information","transition_reason","composition_reason"):required_text(shot,field)
    if not isinstance(shot["continuity_break"],str):raise ValueError("Continuity break must be documented or empty")
    for field in ("state_in","state_out"):
        if not isinstance(shot[field],dict) or any(not isinstance(k,str) or not isinstance(v,str) or not v for k,v in shot[field].items()):raise ValueError("Require named story states")
    available=parts(s); layers={l["id"]:l for l in s["layers"]}; focal=shot["focal"]
    if focal not in available or focal not in s["entity_parts"].values() or layers[focal.split(":")[0]]["role"]!="subject":
        raise ValueError("Shot focal must be an essential visible subject")
    roles=[l["role"] for l in s["layers"]]
    if shot["depth"]=="layered":
        if not {"background","subject","foreground"}<=set(roles) or roles.index("background")>roles.index("subject") or roles.index("foreground")<roles.index("subject"):
            raise ValueError("Layered composition requires back-to-front environment, subject and foreground")
    if not isinstance(shot["grounded"],list) or any(p not in available for p in shot["grounded"]):
        raise ValueError("Unknown grounded visual part")
    for p in shot["grounded"]:
        if not any(c["kind"]=="ground" and c["a"]==p and c["when"]=="all" for c in s["visual_contract"]["checks"]):
            raise ValueError("Grounded subject lacks continuous contact evidence")
    # Match canonical identity to exact generated SVG, not an untrusted label.
    actors={}
    for l in s["layers"]:
        if "character_identity" in l:
            ident=l["character_identity"];validate_identity(ident)
            if ident["id"] in actors or ident!=d["characters"].get(ident["id"]) or l["svg"]!=actor(ident,l.get("expression","neutral"),revised=s.get("style") in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9")):
                raise ValueError("Changed or unregistered character design")
            actors[ident["id"]]=l
        elif l.get("library_asset","").startswith("character/") and d["mode"]=="character":
            raise ValueError("Character-led scenes require registered actor rigs")
    if not isinstance(shot["characters"],dict) or set(shot["characters"])!=set(actors):
        raise ValueError("Record every actor's emotion and action")
    for key,acting in shot["characters"].items():
        if not isinstance(acting,dict) or set(acting)!={"emotion","action","gesture","phrase"} or acting["emotion"] not in EXPRESSIONS or acting["emotion"]!=actors[key]["expression"] or acting["gesture"]!=actors[key]["rig"]:
            raise ValueError("Actor emotion or gesture inconsistent with artwork")
        required_text(acting,"action")
        from visual_intent import quote
        quote(beat["text"],required_text(acting,"phrase"))
        if acting["gesture"] not in {"hold","idle"}:
            events=[e for e in s["graph"]["events"] if actors[key]["id"] in e["layers"]]
            if not any(e["phrase"]==acting["phrase"] for e in events):
                raise ValueError("Actor gesture requires matching narration event")
    validate_art(beat)
    # Conservative guard for unambiguous language, not broad NLP inference.
    for c in s["semantic_plan"]["clauses"]:
        phrase=c["phrase"].casefold()
        if not re.search(r"\b(?:not|never|doesn't|don't)\b",phrase) and re.search(r"\b(?:disappears?|vanishes?|fades? away|fades? quickly from)\b",phrase) and c["behavior"]!="conceal":
            raise ValueError("Disappearance narration needs visible-to-hidden behavior")
    return shot

def validate_episode(ep):
    beats=ep["beats"];prev=None; signature=None; appeared=set()
    for b in beats:
        s=b["scene"]; shot=validate_scene(b)
        if signature is None: signature=s["direction_sha256"]
        if s["direction_sha256"]!=signature:raise ValueError("Episode art direction changed")
        if prev:
            shared=set(prev["state_out"])&set(shot["state_in"])
            if prev["world"]==shot["world"] and any(prev["state_out"][k]!=shot["state_in"][k] for k in shared) and not shot["continuity_break"].strip():
                raise ValueError("Unexplained story-state discontinuity")
        prev=shot;appeared.update(shot["characters"])
    d=beats[0]["scene"]["creative_direction"]
    if set(d["characters"])!=appeared:raise ValueError("Character bible has unused or missing identities")
    if len(beats)>1 and beats[-1]["scene"]["editorial_shot"]["kind"] not in {"payoff","recap"}:
        raise ValueError("Final scene must resolve the visual narrative")
    return ep

def repetition_issues(beats,frames,distance):
    """Flag recurrence using rendered midframes, not only author labels."""
    issues=[]
    for i in range(3,len(frames)):
        if all(b.get("scene",{}).get("style")==STANDARD for b in beats[i-3:i+1]) and distance(frames[i],frames[i-2])<.025 and distance(frames[i-1],frames[i-3])<.025:
            issues.append(beats[i]["id"]+": recurring two-shot visual sequence; require editorial review")
    return issues

def review_issues(episode, review):
    issues=[]
    checks=review.get("checks",{})
    if not isinstance(checks,dict) or set(checks)!=CHECKS:
        return ["Require complete CR-01–CR-13 independent evidence"]
    actor_required=bool(episode["beats"][0]["scene"]["creative_direction"]["characters"])
    for key,row in checks.items():
        if not isinstance(row,dict) or not isinstance(row.get("evidence"),str) or not row["evidence"].strip():
            issues.append(key+": missing review evidence");continue
        allowed={"PASS"} if key not in {"CR-03","CR-04"} or actor_required else {"PASS","N/A"}
        if row.get("status") not in allowed:issues.append(key+": unresolved or untested")
    thresholds={**SCORES,**({"character_quality":8.5} if actor_required else {})}
    scores=review.get("creative_scores",{})
    for k,n in thresholds.items():
        v=scores.get(k)
        if type(v) not in (int,float) or not math.isfinite(v) or not n<=v<=10:
            issues.append("Creative score below V2.3.4 threshold: "+k)
    if review.get("muted_review") is not True or review.get("audio_review") is not True:
        issues.append("Require muted comprehension and complete audio listening")
    if review.get("human_review") is not True or review.get("high_severity_defects")!=[]:
        issues.append("Independent human creative acceptance and zero unresolved high severity defects required")
    return issues
