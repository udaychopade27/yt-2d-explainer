"""V2.3.5 script-to-render obligations and review contract.

Structural and pixel tests catch specific mismatches; no automatic aesthetic,
scientific or semantic approval is inferred from successful geometry.
"""
from episode_schema import digest, required_text
from visual_contract import parts

STANDARD="flat_v2_3_5"
CRITERIA={
 "CR-01":"visual_hook","CR-02":"art_direction","CR-03":"character_identity",
 "CR-04":"character_acting","CR-05":"environment_depth","CR-06":"shot_continuity",
 "CR-07":"meaningful_progression","CR-08":"caption_design","CR-09":"voice_pacing",
 "CR-10":"visual_payoff","CR-11":"muted_comprehension","CR-12":"audio_clarity",
 "CR-13":"cross_topic_consistency",
}
def brief(ep):
    return {"script_sha256":digest([(b["id"],b["text"],b["claim_ids"]) for b in ep["beats"]]),
            "beats":{b["id"]:{"narration":b["text"],"obligations":"Independently plan visible entities, action, and result for each clause; no generic proxy. Select shot type and actual focal staging."} for b in ep["beats"]},
            "criteria":CRITERIA}

def bind(ep,assignments):
    doc=assignments.get("visual_story_plan")
    if not isinstance(doc,dict) or set(doc)!={"script_sha256","beats"} or doc["script_sha256"]!=brief(ep)["script_sha256"] or set(doc["beats"])!={b["id"] for b in ep["beats"]}:
        raise ValueError("V2.3.5 requires an independently written locked visual story plan")
    for b in ep["beats"]:
        s=b["scene"];s["visual_story"]=doc["beats"][b["id"]];s["visual_story_sha256"]=digest(s["visual_story"])
        validate_scene(b)

def validate_scene(b):
    s=b["scene"];v=s.get("visual_story")
    if not isinstance(v,dict) or set(v)!={"clauses","shot_parts","reuse"} or s.get("visual_story_sha256")!=digest(v):
        raise ValueError("Missing or stale visual story obligations")
    p=s["semantic_plan"]; actual=parts(s); layers={l["id"]:l for l in s["layers"]}
    clauses=v["clauses"]
    if not isinstance(clauses,dict) or set(clauses)!={x["id"] for x in p["clauses"]}:raise ValueError("Visual story must cover every narration clause")
    for c in p["clauses"]:
        row=clauses[c["id"]]
        if not isinstance(row,dict) or set(row)!={"phrase","depictions","observable_action","observable_result","evidence_parts"} or row["phrase"]!=c["phrase"]:raise ValueError("Visual obligation has stale narration")
        for k in ("observable_action","observable_result"):required_text(row,k)
        dep=row["depictions"]
        if not isinstance(dep,dict) or set(dep)!=set(c["entities"]):raise ValueError("Visual obligation must depict every clause entity")
        for e,d in dep.items():
            if not isinstance(d,dict) or set(d)!={"asset","recognition","representation"} or d["representation"] not in {"literal","diagram","symbol"}:raise ValueError("Invalid depiction")
            required_text(d,"recognition")
            part=s["entity_parts"][e];layer=layers[part.split(":")[0]]
            # Explicit asset identity is checked against the actual layer. A custom
            # drawing is allowed, never a differently named catalog substitute.
            if d["asset"]!=(layer.get("library_asset") or "custom"):raise ValueError("Depiction asset does not match rendered part: "+e)
            art=s["creative_plan"]["art"][e]
            if d["representation"]=="literal" and layer.get("library_asset","").startswith("prop/") and art.get("profile") not in (None,"custom") and layer["library_asset"]!="prop/"+art["profile"]:raise ValueError("Recognition profile does not match catalog asset: "+e)
            if d["representation"]=="literal" and art["form"]!="illustration":raise ValueError("Literal object needs recognizable illustration: "+e)
            if d["representation"]=="symbol" and art["form"]!="symbol":raise ValueError("Symbol depiction must be disclosed")
        ev=row["evidence_parts"]
        mandatory={s["entity_parts"][e] for e in c["entities"]}
        if not isinstance(ev,list) or not set(ev)<=actual.keys() or not mandatory<=set(ev):raise ValueError("Missing clause evidence parts")
        if any(layers[q.split(":")[0]]["role"] not in ("subject","effect") for q in ev):raise ValueError("Clause evidence cannot be decorative background")
    shot=s["editorial_shot"];q=v["shot_parts"]
    if not isinstance(q,list) or len(q)!=len(set(q)) or not set(q)<=actual.keys() or shot["focal"] not in q:raise ValueError("Shot evidence must bind actual focal geometry")
    if shot["kind"] in {"comparison","cutaway"} and len(q)<2:raise ValueError("Comparison or cutaway needs distinct visible parts")
    if shot["kind"]=="comparison" and any(actual[a] in set(actual[z].iter()) for a in q for z in q if a!=z):raise ValueError("Comparison needs independently staged subjects")
    if shot["kind"]=="reaction" and not shot["characters"]:raise ValueError("Reaction shot needs a registered actor")
    if not isinstance(v["reuse"],str):raise ValueError("Reuse rationale must be explicit")
    return v

def rendered_issues(beat,data,windows):
    """Check visibility and legibility at the actual scheduled action window.
    Geometry is an approximation; human review must establish identity/action.
    """
    s=beat["scene"];v=s["visual_story"];issues=[];short=min(data["width"],data["height"])
    def legible(item,minimum=.01):
        if not item or not item.get("visible") or not item.get("painted"):return False
        box=item["box"]
        return max(box[2]-box[0],box[3]-box[1])>=short*minimum and not (item.get("paint_probes",0)>0 and item.get("paint_hits")==0)
    for c in s["semantic_plan"]["clauses"]:
        row=v["clauses"][c["id"]]
        if c["behavior"]=="static": begin,end=0,1
        else:
            track=next(t for t in s["behaviors"] if t["clause"]==c["id"]);begin,end=windows[track["event"]]
        samples=[x for x in data["samples"] if begin-1e-8<=x["progress"]<=end+1e-8]
        for part in row["evidence_parts"]:
            if not any(legible(x["parts"].get(part)) for x in samples):issues.append(c["id"]+": no legible rendered evidence for "+part)
    shot=s["editorial_shot"]
    # Conceal/reveal may legitimately be absent at the midframe; evidence checked above.
    kind=shot["kind"]
    if kind in {"comparison","cutaway"}:
        if not any(all(legible(x["parts"].get(p)) for p in v["shot_parts"]) for x in data["samples"]):issues.append(kind+": distinct parts never simultaneously visible")
    if kind=="detail":
        if not any(legible(x["parts"].get(shot["focal"]),.17) for x in data["samples"]):issues.append("Detail shot focal too small to read")
    return issues

def diversity_issues(beats,frames,distance):
    """Detect both near-static runs and recurring periods 2..8 within 24 beats.
    Flags require review rather than forcing pointless cuts or camera motion.
    """
    result=[];n=len(frames)
    for i in range(n):
        if beats[i].get("scene",{}).get("style") not in (STANDARD,"flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):continue
        if i>=2 and all(distance(frames[i],frames[j])<.025 for j in (i-1,i-2)):
            result.append(beats[i]["id"]+": three consecutive near-identical compositions")
        for period in range(2,9):
            if i+1<period*2:continue
            if all(distance(frames[j],frames[j-period])<.025 for j in range(i-period+1,i+1)):
                result.append(beats[i]["id"]+f": repeated {period}-shot composition cycle")
                break
        if i>=7 and sum(distance(frames[i],frames[j])<.025 for j in range(max(0,i-23),i))>=5:
            result.append(beats[i]["id"]+": frequent composition reuse in recent window")
    return result

def review_issues(episode,review):
    issues=[]
    for key,criterion in CRITERIA.items():
        row=review.get("checks",{}).get(key,{})
        if not isinstance(row,dict):issues.append(key+": invalid review row");continue
        if row.get("criterion")!=criterion:issues.append(key+": criterion ID/name mismatch")
        if row.get("status")=="PASS" and (not isinstance(row.get("observations"),list) or not row["observations"] or any(not isinstance(x,dict) or not x.get("project") or not x.get("timestamp") or not x.get("finding") for x in row["observations"])):
            issues.append(key+": require actual timestamped observations")
    shots=review.get("shot_reviews",{})
    if not isinstance(shots,dict) or set(shots)!={b["id"] for b in episode["beats"]}:issues.append("Review every rendered shot against intended shot and visual story")
    else:
        for b in episode["beats"]:
            r=shots[b["id"]]
            if not isinstance(r,dict) or r.get("kind")!=b["scene"]["editorial_shot"]["kind"] or r.get("matches_intent") is not True or r.get("no_proxy") is not True or not isinstance(r.get("evidence"),str) or not r["evidence"].strip():issues.append(b["id"]+": shot review failed/incomplete")
    return issues
