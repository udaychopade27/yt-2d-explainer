"""Review quality checks. Human playback remains mandatory in inherited gate."""
from decimal import Decimal
from creative_audit_v238 import WEIGHTS,MINIMA
from visual_intent import tokens
from release_manifest import sha
from pathlib import Path

def weighted(scores):
    if set(scores)!=set(WEIGHTS) or any(type(scores[k]) not in (int,float) or not MINIMA[k]<=scores[k]<=10 for k in WEIGHTS):
        raise ValueError("Creative score minima or fields invalid")
    return sum(Decimal(str(scores[k]))*w for k,w in WEIGHTS.items())/100

def issues(ep,review,report,folder):
    result=[]
    rows=review.get("v238_checks",{})
    observed=[tuple(tokens(str(r.get("observed","")))) for r in rows.values() if isinstance(r,dict) and r.get("status")!="N/A"]
    if len(observed)!=len(set(observed)):result.append("Creative check observations must be distinct")
    try:
        score=weighted(review.get("creative_scores",{}))
        if score<Decimal("8.5") or Decimal(str(review.get("weighted_score")))!=score:result.append("Weighted creative score inconsistent")
    except (ValueError,ArithmeticError,TypeError):result.append("Missing or invalid exact weighted score")
    resolutions=review.get("warning_evidence",{})
    if not isinstance(resolutions,dict) or set(resolutions)!=set(report["warnings"]):result.append("Require evidence for each distinct warning")
    else:
        for warning,row in resolutions.items():
            try:
                if set(row)!={"observation","artifact","sha256"} or len(tokens(row["observation"]))<8 or tokens(row["observation"])==tokens(warning):raise ValueError()
                p=Path(folder)/row["artifact"]
                if not p.resolve().is_relative_to(Path(folder).resolve()) or p.name not in report["files"] and p.name not in report.get("event_samples",{}):raise ValueError()
                if sha(p)!=row["sha256"]:raise ValueError()
            except (ValueError,TypeError,OSError,KeyError):result.append("Unresolved warning evidence: "+warning)
    return result
