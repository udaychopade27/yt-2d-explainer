"""Build an evidence-grounded editorial outline from reviewed source records.

Does not write fictional claims, synthesize safety advice, or approve assets.
The user's writing agent creates original narration and visuals from this plan.
"""
import re
from episode_schema import required_text,PROFILES
from evidence import review_evidence

def plan(topic, fmt, target_seconds, research, question, payoff_id):
    if fmt not in PROFILES: raise ValueError("Unknown format")
    low,high,aspect=PROFILES[fmt]
    if type(target_seconds) not in (int,float) or not low<=target_seconds<=high:
        raise ValueError("Target outside profile")
    if not isinstance(question,str) or not question.strip() or not question.rstrip().endswith("?"):
        raise ValueError("Supply the actual audience question")
    claims=research.get("claims",[])
    if not claims: raise ValueError("Reviewed claims required")
    ids=[required_text(c,"id") for c in claims]
    issues=review_evidence({"topic":topic,"beats":[{"id":"planning","claim_ids":ids}]},research)
    if issues: raise ValueError("; ".join(issues))
    if payoff_id not in ids: raise ValueError("Payoff must reference a reviewed claim")
    payoff=next(c for c in claims if c["id"]==payoff_id)
    remaining=[c for c in claims if c["id"]!=payoff_id]
    scenes=[{"role":"hook","question":question,"claim_ids":[],"intent":"Show the central visual question, without invented stakes"}]
    for c in remaining:
        scenes.append({"role":"explanation","claim_ids":[c["id"]],"source_statement":c["statement"],
                       "caveats":c["caveats"],"visual_intent":"Use original visuals to explain this specific mechanism or observation"})
    scenes.append({"role":"payoff","claim_ids":[payoff_id],"source_statement":payoff["statement"],
                   "caveats":payoff["caveats"],"visual_intent":"Connect the explanation back to the opening visual question"})
    scenes.append({"role":"cta","claim_ids":[],"intent":"Offer a relevant next lesson after providing value; optional"})
    for scene in scenes:
        scene["cinematic_brief"]={"subject":"Identify a recognizable physical object or character","environment":"Set the scene and preserve continuity","action":"Show the specific question or reviewed mechanism","camera":"Choose native aspect composition and visible motion","assets":"Use approved local assets or original object geometry; block missing art"}
    for scene in scenes:
        scene["connected_brief"]={"entities":"List required visible subjects by layer ID","events":"Quote unique narration trigger, intended action, driven layers and observable result","relationships":"Declare anchor contacts and mechanism constraints or explain why none","shot":"Choose framing that explains the action, not a cosmetic cut","static_reason":"Justify any intentionally static explanation"}
    budget=round(target_seconds*2.2)
    words=sum(len(re.findall(r"\S+",c["statement"])) for c in claims)
    return {"status":"draft_outline","topic":topic,"format":fmt,"aspect":aspect,"target_seconds":target_seconds,
            "estimated_word_budget":budget,"reviewed_source_words":words,"scenes":scenes,
            "needs_more_research":len(claims)<(2 if fmt=="short" else 6),
            "note":"Word budget is planning guidance, not a duration guarantee. No factual expansion or narration approval is implied."}
