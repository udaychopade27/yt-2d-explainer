"""Fail-closed independent review, reusable across topics; never generates approvals."""
from pathlib import Path
from episode_schema import digest, load
from release_manifest import sha

def reuse_issues(beats):
    seen={}; issues=[]
    for b in beats:
        s=b.get("scene",{})
        if s.get("style") not in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):continue
        p=s["semantic_plan"]
        # Ignore layer IDs, placement and cosmetic camera motion.
        art=digest(sorted(l.get("svg",l.get("asset","")) for l in s["layers"] if l["role"]=="subject"))
        behavior=digest([(t["kind"],t["parameters"]) for t in s["behaviors"]])
        key=(art,behavior)
        if key in seen and not p["reuse_reason"].strip():
            issues.append(f"{b['id']}: reused foreground and behavior from {seen[key]} without editorial rationale")
        seen[key]=b["id"]
    return issues

def audit(episode,project,folder,report):
    r=load(Path(project)/"growth_v2/creative_review.json")
    animatic=Path(project)/"renders/DRAFT_animatic.mp4"
    if r.get("episode_sha256")!=digest(episode) or r.get("animatic_sha256")!=sha(animatic) or r.get("motion_manifest_sha256")!=sha(Path(folder)/"motion_manifest.json"):
        return ["Independent creative review stale"]
    if not isinstance(r.get("reviewer"),str) or not r["reviewer"].strip() or r["reviewer"].strip().casefold()==episode["semantic_author"].strip().casefold():
        return ["Independent reviewer identity required"]
    issues=[]; reviews=r.get("clauses",{}); expected={}
    for i,b in enumerate(episode["beats"]):
        for c in b["scene"]["semantic_plan"]["clauses"]: expected[b["id"]+":"+c["id"]]=(i,c)
    if not isinstance(reviews,dict) or set(reviews)!=set(expected):return ["Review every rendered narration clause"]
    for key,(i,c) in expected.items():
        v=reviews[key]
        if not isinstance(v,dict) or not all(v.get(k) is True for k in ("entities","action","result","factual","appealing")) or not isinstance(v.get("notes"),str) or not v["notes"].strip():
            issues.append(key+": semantic/creative review incomplete");continue
        if type(v.get("progress")) not in (float,int) or not 0<=v["progress"]<=1:issues.append(key+": exact beat playback location required")
        elif c["behavior"]!="static":
            tr=next(t for t in episode["beats"][i]["scene"]["behaviors"] if t["clause"]==c["id"])
            a,z=report["connected"]["event_windows"][i][tr["event"]]
            if not a<=v["progress"]<=min(1,z+.1):issues.append(key+": reviewed timestamp is outside actual action window")
    resolved=r.get("warnings",{})
    if not isinstance(resolved,dict) or set(resolved)!=set(report["warnings"]) or any(not isinstance(x,str) or not x.strip() for x in resolved.values()):
        issues.append("Resolve every distinct warning individually")
    if r.get("thumbnail_concepts_distinct") is not True or r.get("quantities_reviewed") is not True or r.get("full_playback") is not True:issues.append("Review full playback, quantities and distinct thumbnail concepts")
    if episode.get("visual_standard") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v333 import duration_check
        from media_validation import audio_duration
        duration_check(episode,audio_duration(animatic))
        scores=r.get("creative_scores",{})
        for field,minimum in (("appeal",7.5),("script_alignment",8.5),("recognizability",7.5),("continuity",7.5)):
            v=scores.get(field)
            if type(v) not in (int,float) or not minimum<=v<=10:issues.append("Creative score below threshold: "+field)
        actual={f"variant_{i}":sha(Path(project)/f"growth_v2/thumbnails/variant_{i}.png") for i in range(1,4)}
        if r.get("thumbnail_hashes")!=actual:issues.append("Review must bind current thumbnail bytes")
        if r.get("critical_defects")!=[]:issues.append("Unresolved critical creative defects")
    if episode.get("visual_standard") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v234 import review_issues
        issues.extend(review_issues(episode,r))
    if episode.get("visual_standard") in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v235 import review_issues as review_story
        issues.extend(review_story(episode,r))
    if episode.get("visual_standard") in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from media_qa import check_report
        try:
            qa=check_report(animatic,animatic.with_suffix(".qa.json"))
            resolutions=r.get("media_qa_warnings",{})
            if not isinstance(resolutions,dict) or set(resolutions)!=set(qa["warnings"]) or any(not isinstance(v,str) or not v.strip() for v in resolutions.values()):
                issues.append("Review every post-render media warning")
        except (OSError,ValueError,TypeError) as e:issues.append(str(e))
    if episode.get("visual_standard") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v237 import review_issues,claim_issues
        issues.extend(review_issues(episode,r,report,folder))
        issues.extend(claim_issues(episode,load(Path(project)/"growth_v2/research.json")))
    if episode.get("visual_standard") in ("flat_v2_3_8","flat_v2_3_9"):
        from creative_audit_v238 import issues as review_v238
        issues.extend(review_v238(episode,r,project,folder,report))
    if episode.get("visual_standard")=="flat_v2_3_9":
        from creative_audit_v239 import issues as v239_issues
        issues.extend(v239_issues(episode,r,report,folder))
        from validation_v239 import assess
        verdict=assess(project,episode)
        if verdict["status"] in ("FAIL","BLOCKED"):issues.extend(verdict["blocked"]+verdict["missing"])
        expected=set(verdict["warnings"])-set(report["warnings"])
        encoded=r.get("encoded_warning_evidence",{})
        # Individual evidence is still required for media/encoded warnings.
        if not isinstance(encoded,dict) or set(encoded)!=expected or any(not isinstance(v,str) or len(v.split())<8 for v in encoded.values()):
            issues.append("Resolve encoded/media warnings with individual observations")
    if "director_v241" in episode:
        from review_v241 import production_review_issues
        issues.extend(production_review_issues(episode,project))
    return issues

def correction(previous,current,attempt):
    """Guard bounded scene-only correction; no implicit approval or script rewrite."""
    if type(attempt) is not int or not 1<=attempt<=3:raise ValueError("Correction budget exhausted; human decision required")
    def locked(ep):return {**ep,"beats":[{k:v for k,v in b.items() if k!="scene"} for b in ep["beats"]]}
    if digest(locked(previous))!=digest(locked(current)):raise ValueError("Correction must preserve locked script and episode metadata")
    affected=[b["id"] for a,b in zip(previous["beats"],current["beats"]) if digest(a["scene"])!=digest(b["scene"])]
    if not affected:raise ValueError("Correction changed no scene")
    for a,b in zip(previous["beats"],current["beats"]):
        if a["scene"]["semantic_plan_sha256"]!=b["scene"]["semantic_plan_sha256"]:raise ValueError("Correction must preserve independently locked semantic plan")
        if a["scene"].get("creative_plan_sha256")!=b["scene"].get("creative_plan_sha256"):raise ValueError("Correction must preserve creative brief")
        for key in ("narrative_story_sha256","narrative_shot_sha256","action_intent_sha256","direction_v238_sha256","direction_v239_sha256"):
            if a["scene"].get(key)!=b["scene"].get(key):raise ValueError("Correction must preserve narrative plan")
        if a["scene"].get("visual_story_sha256")!=b["scene"].get("visual_story_sha256"):raise ValueError("Correction must preserve visual story obligations")
    return {"attempt":attempt,"before":digest(previous),"after":digest(current),"affected":affected,"status":"requires_fresh_review"}
