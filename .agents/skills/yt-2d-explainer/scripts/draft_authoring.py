"""Evidence-grounded draft narration and visual briefs; never approves or creates assets."""
import math
from episode_schema import digest, required_text, validate, PROFILES
from story_planner import plan
from evidence import review_evidence

def _sentence(text):
    text=text.strip()
    return text if text.endswith((".", "?", "!")) else text+"."

def draft(research, fmt, seconds, question, payoff_claim, *, next_lesson=None, words_per_minute=132):
    if type(words_per_minute) not in (int,float) or not math.isfinite(words_per_minute) or not 90<=words_per_minute<=180:
        raise ValueError("Draft speaking rate must be 90..180 WPM")
    topic=required_text(research,"topic")
    outline=plan(topic,fmt,seconds,research,question,payoff_claim)
    claims={c["id"]:c for c in research["claims"]}
    # Safety-critical claims need qualified human-authored narration, not templated advice.
    if any(c["safety_critical"] for c in claims.values()):
        raise ValueError("Safety-critical claims require human-authored narration; use the outline instead")
    beats=[{"id":"b001","role":"hook","text":question.strip(),"claim_ids":[],
            "editorial_exception":"Nonfactual audience question; human review required",
            "visual_brief":{"purpose":"Show the question without asserting an answer","subject":topic,"suggested_type":"ILLUSTRATION"}}]
    for scene in outline["scenes"]:
        if scene["role"] not in ("explanation","payoff"): continue
        cid=scene["claim_ids"][0]
        c=claims[cid]
        text=_sentence(c["statement"])
        caveat=c["caveats"].strip()
        text += " " + _sentence(caveat)
        beats.append({"id":f"b{len(beats)+1:03}","role":scene["role"],"text":text,"claim_ids":[cid],
                      "visual_brief":{"purpose":scene["visual_intent"],"subject":c["statement"],"suggested_type":"SVG_DIAGRAM"},
                      "source_url":c["url"],"source_locator":c["locator"]})
    if next_lesson is not None:
        if not isinstance(next_lesson,str) or not next_lesson.strip(): raise ValueError("Next lesson must be nonempty text")
        beats.append({"id":f"b{len(beats)+1:03}","role":"cta","text":f"If that helped, subscribe for more explanations. For the next lesson, explore {next_lesson.strip().rstrip('.?!')}.",
                      "claim_ids":[],"editorial_exception":"Optional channel invitation, not a factual assertion",
                      "visual_brief":{"purpose":"Point to a relevant next lesson","subject":next_lesson.strip(),"suggested_type":"ILLUSTRATION"}})
    for b in beats:
        b["visual_brief"]["connected_plan"]={"required_entities":"Author subject layer IDs and meanings","events":"Quote a unique phrase in the final narration, describe action and observable result","relationships":"Specify contact anchors or explain static staging","framing":"Plan native aspect and caption placement"}
        b["visual_brief"]["visual_intent_v2_3"]=__import__("visual_intent").brief()
        b["visual_brief"]["visual_contract_v2_3_1"]=__import__("visual_contract").brief()
        b["visual_brief"]["semantic_plan_v2_3_2"]=__import__("semantic_plan").brief()
    payoff=next(b for b in beats if b["role"]=="payoff")
    count=sum(len(b["text"].split()) for b in beats)
    estimate=round(count*60/words_per_minute,1)
    low,high,_=PROFILES[fmt]
    return {"status":"draft_unreviewed","topic":topic,"format":fmt,"aspect":outline["aspect"],"target_seconds":seconds,
            "research_sha256":digest(research),"beats":beats,"open_loops":[{"question":question.strip(),"payoff":_sentence(claims[payoff_claim]["statement"]),
            "open_beat":"b001","payoff_beat":payoff["id"]}],"word_count":count,"estimated_speech_seconds":estimate,
            "duration_warning":not low<=estimate<=high,"needs_more_research":outline["needs_more_research"],
            "note":"Draft reuses supplied reviewed statements and caveats; requires original editorial rewriting, visuals, and independent review. Never publish as generated."}

def materialize(draft_data, research, assignments):
    """Explicit editor-provided narration and visual mapping; never invent approval."""
    if draft_data.get("status")!="draft_unreviewed" or draft_data.get("research_sha256")!=digest(research):
        raise ValueError("Draft research changed or draft status invalid")
    if not isinstance(assignments,dict) or assignments.get("draft_sha256")!=digest(draft_data):
        raise ValueError("Assignments do not match current draft")
    required_text(assignments,"editor")
    mapping=assignments.get("beats")
    if not isinstance(mapping,dict) or set(mapping)!={b["id"] for b in draft_data["beats"]}:
        raise ValueError("One explicit authored visual and narration mapping per draft beat required")
    standard=assignments.get("visual_standard")
    if standard not in (None,"flat_v2_1","flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): raise ValueError("Unknown visual standard")
    beats=[]
    for b in draft_data["beats"]:
        a=mapping[b["id"]]
        text=required_text(a,"text")
        visual=required_text(a,"visual_type")
        if visual not in ("SVG_DIAGRAM","ILLUSTRATION","CINEMATIC"): raise ValueError("Unsupported visual type")
        key="scene" if visual=="CINEMATIC" else "svg_code" if visual=="SVG_DIAGRAM" else "image"
        payload=a.get("scene") if visual=="CINEMATIC" else required_text(a,key)
        if standard:
            if key!="scene": raise ValueError("Flat visual standard requires cinematic scenes")
            from flat_v2 import scene_from_spec
            payload=scene_from_spec(payload,draft_data["aspect"],standard)
        if key=="svg_code":
            from render_safety import validate_svg
            validate_svg(payload)
        out={"id":b["id"],"role":b["role"],"text":text,"claim_ids":b["claim_ids"],"visual_type":visual,key:payload}
        if "editorial_exception" in b: out["editorial_exception"]=b["editorial_exception"]
        beats.append(out)
    if standard in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from semantic_plan import lock_plan
        plans=lock_plan(beats,assignments.get("semantic_plan"))
        for b in beats:
            b["scene"]["semantic_plan"]=plans[b["id"]];b["scene"]["semantic_plan_sha256"]=digest(plans[b["id"]])
    if standard in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v333 import bind
        bind({"beats":beats},assignments)
    if standard in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v234 import bind
        bind({"beats":beats},assignments)
    if standard in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v235 import bind as bind_story
        bind_story({"beats":beats},assignments)
    if standard in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v236 import bind as bind_narrative
        bind_narrative({"beats":beats},assignments)
    if standard in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v237 import bind as bind_actions
        bind_actions({"beats":beats},assignments)
    episode=validate({"schema_version":2,"topic":draft_data["topic"],"format":draft_data["format"],"aspect":draft_data["aspect"],
                      "target_seconds":draft_data["target_seconds"],"beats":beats,
                      **({"render_profile":"cinematic_v2"} if any(b["visual_type"]=="CINEMATIC" for b in beats) else {}),
                      **({"visual_standard":standard} if standard else {}),
                      **({"semantic_author":required_text(assignments,"semantic_author")} if standard in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") else {}),
                      "open_loops":assignments.get("open_loops",draft_data["open_loops"]),
                      "draft_sha256":digest(draft_data),"authoring_status":"draft_requires_review"})
    from retention_v2 import audit_retention
    errors=review_evidence(episode,research)+audit_retention(episode)
    if errors: raise ValueError("; ".join(errors))
    return episode
