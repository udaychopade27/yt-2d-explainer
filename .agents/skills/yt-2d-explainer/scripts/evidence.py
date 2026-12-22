"""Evidence readiness checks, not automated fact verification."""
from datetime import date
from urllib.parse import urlparse
from episode_schema import required_text

def review_evidence(episode, research, today=None):
    today = today or date.today()
    issues, ids = [], set()
    if research.get("topic") != episode["topic"]:
        issues.append("Research topic mismatch")
    claims = research.get("claims", [])
    if not isinstance(claims, list) or not claims:
        return issues + ["No reviewed claims"]
    for claim in claims:
        try:
            cid = required_text(claim, "id")
            if cid in ids:
                raise ValueError("Duplicate claim")
            ids.add(cid)
            for key in ("statement", "locator", "caveats", "reviewer"):
                required_text(claim, key)
            url = urlparse(required_text(claim, "url"))
            if url.scheme != "https" or not url.hostname or url.username:
                raise ValueError("HTTPS source URL required")
            reviewed = date.fromisoformat(required_text(claim, "reviewed_on"))
            if not 0 <= (today - reviewed).days <= 365:
                raise ValueError("Review date is stale or in future")
            if claim.get("status") != "approved":
                raise ValueError("Human approval required")
            if type(claim.get("safety_critical")) is not bool:
                raise ValueError("Safety classification required")
            if claim["safety_critical"]:
                required_text(claim, "qualified_reviewer")
        except (ValueError, TypeError, AttributeError) as exc:
            issues.append(f"Claim {claim.get('id') if isinstance(claim,dict) else '?'}: {exc}")
    for beat in episode["beats"]:
        if not beat["claim_ids"]:
            exception=beat.get("editorial_exception")
            if beat.get("role") not in ("hook","transition","cta") or not isinstance(exception,str) or not exception.strip():
                issues.append(f"{beat['id']}: claim mapping or documented editorial exception required")
        for cid in beat["claim_ids"]:
            if cid not in ids:
                issues.append(f"{beat['id']}: unknown claim {cid}")
    return issues
