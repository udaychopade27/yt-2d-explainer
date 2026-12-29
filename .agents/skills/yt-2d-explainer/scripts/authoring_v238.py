"""Compile one shot-oriented creative spec to all existing locked contracts.
The agent authors visual meaning and artwork; no automatic aesthetic approval.
"""
import argparse
import copy
import json
from pathlib import Path
from episode_schema import digest,load
from flat_v2 import build,scene_from_spec
from creative_v333 import candidates

STANDARD="flat_v2_3_8"
def expect(obj,fields,label):
    if not isinstance(obj,dict) or set(obj)!=set(fields.split()):
        raise ValueError(label+" requires exactly "+fields)
    return obj

def compile_spec(spec, *, standard=STANDARD, extra=None):
    expect(spec,"episode semantic_author direction story shots","Creative specification")
    ep=copy.deepcopy(spec["episode"]); rows=spec["shots"]
    if set(rows)!={b["id"] for b in ep["beats"]}:raise ValueError("Exactly one shot specification per locked beat")
    lock=digest([(b["id"],b["text"],b["claim_ids"]) for b in ep["beats"]])
    plans={k:{} for k in ("semantic_plan","creative_plan","direction_plan","visual_story_plan","narrative_design","action_intent")}
    scenes={}
    for b in ep["beats"]:
        bid=b["id"];r=rows[bid]
        expect(r,"scene entities clauses quantities claims shot grounding attachments","Shot")
        scene=scene_from_spec(r["scene"],ep["aspect"],standard)
        # Reject conflicts, rather than trusting stale generated contract data.
        reserved={"semantic_plan","creative_plan","editorial_shot","visual_story","narrative_shot","narrative_story","action_intent","creative_direction","direction_v238"}
        if any(k in scene or k+"_sha256" in scene for k in reserved):raise ValueError("Scene contains compiled contracts; author only source spec")
        es=r["entities"];cs=r["clauses"];sh=r["shot"]
        expect(sh,"purpose kind creative_kind chapter world focal depth continuity transition state_in state_out continuity_break composition characters grounded question gain viewer_before viewer_after start end hold_reason reuse stage shot_parts","Shot direction")
        # One entity definition generates identity, recognition, depiction and binding.
        names={};art={};dep={};v238art={};bindings={}
        layers={l["id"]:l for l in scene["layers"]}
        for k,e in es.items():
            expect(e,"identity part art representation role reference_reason features","Entity")
            names[k]=e["identity"];bindings[k]=e["part"];art[k]=e["art"]
            dep[k]={"asset":layers[e["part"].split(":")[0]].get("library_asset","custom"),"recognition":e["art"]["recognition_cue"],"representation":e["representation"]}
            v238art[k]={x:e[x] for x in ("identity","role","reference_reason","features")}
        if "entity_parts" in scene and scene["entity_parts"]!=bindings:raise ValueError("Conflicting scene entity bindings")
        scene["entity_parts"]=bindings
        semantic=[];outcomes={};visual={};intents={};obligations={};motion={};tracks=[];events=[]
        if "behaviors" in scene or "events" in scene["graph"]:raise ValueError("Author actions once, not in raw scene")
        for c in cs:
            expect(c,"id phrase entities subject reference behavior parameters event family cue timing before after action representation representation_reason context relationships constraints critical causal_review_reason","Clause")
            cid=c["id"]
            if cid in outcomes:raise ValueError("Duplicate clause")
            semantic.append({**{k:c[k] for k in ("id","phrase","entities","subject","reference","behavior")},"initial":c["before"],"result":c["after"]})
            outcomes[cid]={"entities":c["entities"],"observable_result":c["after"]}
            if c["causal_review_reason"]:outcomes[cid]["causal_review_reason"]=c["causal_review_reason"]
            visual[cid]={"phrase":c["phrase"],"depictions":{k:dep[k] for k in c["entities"]},"observable_action":c["action"],"observable_result":c["after"],"evidence_parts":[bindings[k] for k in c["entities"]]}
            intents[cid]={"family":c["family"],"trigger":c["cue"],"before":c["before"],"after":c["after"],"representation":c["representation"],"context":c["context"],"timing":c["timing"],"relationships":c["relationships"]}
            obligations[cid]={"cue":c["cue"],"representation_reason":c["representation_reason"],"constraints":c["constraints"],"critical":c["critical"]}
            if c["behavior"]!="static":
                event=expect(c["event"],"id seconds layers","Event")
                if event["id"] in motion:raise ValueError("Use distinct clause event IDs in V2.3.8")
                motion[event["id"]]=c["action"]
                events.append({**event,"phrase":c["cue"],"action":c["action"],"result":c["after"]})
                tracks.append({"clause":cid,"event":event["id"],"kind":c["behavior"],"subject":bindings[c["subject"]],"reference":bindings[c["reference"]],"parameters":c["parameters"]})
            elif c["event"] is not None or c["parameters"] is not None:raise ValueError("Static clause cannot animate")
        scene["graph"]["events"]=events;scene["behaviors"]=tracks
        mention={}
        for word in candidates(b["text"]):
            matches=[k for k,name in names.items() if word in __import__("visual_intent").tokens(name) or word in __import__("visual_intent").tokens(k)]
            mention[word]={"entity":matches[0]} if len(matches)==1 else {"review_reason":"Independent reviewer must resolve article-led candidate: "+word}
        plans["semantic_plan"][bid]={"narration_sha256":digest(b["text"]),"claim_ids":b["claim_ids"],"entities":names,"clauses":semantic,"quantities":r["quantities"],"purpose":sh["purpose"],"new_information":sh["gain"],"continuity":sh["continuity"],"reuse_reason":sh["reuse"]}
        plans["creative_plan"][bid]={"narration_sha256":digest(b["text"]),"shot":sh["creative_kind"],"visual_question":sh["question"],"visible_payoff":sh["end"],"mentions":mention,"art":art,"outcomes":outcomes}
        plans["direction_plan"][bid]={"kind":sh["kind"],"chapter":sh["chapter"],"world":sh["world"],"focal":sh["focal"],"depth":sh["depth"],"purpose":sh["viewer_after"],"new_information":sh["gain"],"transition_reason":sh["transition"],"state_in":sh["state_in"],"state_out":sh["state_out"],"continuity_break":sh["continuity_break"],"composition_reason":sh["composition"]["framing"],"characters":sh["characters"],"grounded":sh["grounded"]}
        plans["visual_story_plan"][bid]={"clauses":visual,"shot_parts":sh["shot_parts"],"reuse":sh["reuse"]}
        plans["narrative_design"][bid]={"focus":sh["focal"],"start":sh["start"],"motion":motion,"end":sh["end"],"information_gain":sh["gain"],"composition":sh["composition"],"hold_reason":sh["hold_reason"]}
        plans["action_intent"][bid]={"clauses":intents,"claims":r["claims"],"grounding":r["grounding"],"shot_purpose":sh["viewer_after"]}
        doc={"clauses":obligations,"shot":{k:sh[k] for k in ("viewer_before","viewer_after","stage","reuse")}|{"camera_reason":sh["composition"]["framing"]},"art":v238art,"attachments":r["attachments"]}
        scene["direction_v238"]=doc;scene["direction_v238_sha256"]=digest(doc)
        if extra: extra(b, r, scene)
        scenes[bid]=scene
    assignments={"visual_standard":standard,"episode_sha256":digest(ep),"semantic_author":spec["semantic_author"],"beats":scenes}
    for k,v in plans.items():
        assignments[k]={"script_sha256":lock,"beats":v}
    assignments["direction_plan"]={"script_sha256":lock,"direction":spec["direction"],"shots":plans["direction_plan"]}
    assignments["narrative_design"]={"script_sha256":lock,"story":spec["story"],"shots":plans["narrative_design"]}
    return assignments,build(ep,assignments)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("spec",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    assignments,episode=compile_spec(load(a.spec))
    a.out.mkdir(parents=True,exist_ok=False)
    for name,value in (("flat_assignments.json",assignments),("episode.json",episode)):
        with (a.out/name).open("x",encoding="utf-8") as f:json.dump(value,f,indent=2,ensure_ascii=False);f.write("\n")
    print("Compiled V2.3.8 draft; no approvals created")
if __name__=="__main__":main()
