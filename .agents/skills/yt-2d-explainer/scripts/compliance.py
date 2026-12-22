"""Record human review and asset licenses; not a monetization guarantee."""
from datetime import date
from pathlib import Path
import hashlib
import math
from episode_schema import required_text, digest, load
from render_safety import asset_path

def audit_compliance(episode, record, root):
    issues=[]
    if record.get("episode_sha256")!=digest(episode):
        issues.append("Review does not match current episode")
    for key in ("reviewer","original_contribution","advertiser_review","synthetic_disclosure","safety_review"):
        try: required_text(record,key)
        except ValueError as exc: issues.append(str(exc))
    if record.get("decision")!="approved":
        issues.append("Human approval missing")
    try:
        reviewed=date.fromisoformat(record.get("reviewed_on",""))
        if not 0 <= (date.today()-reviewed).days <= 90:
            raise ValueError()
    except (ValueError,TypeError):
        issues.append("Current review date required")
    assets={a.get("path"):a for a in record.get("assets",[])}
    required={b["image"] for b in episode["beats"] if b.get("image")}
    packaging = Path(root)/"growth_v2/packaging.json"
    if packaging.exists():
        for variant in load(packaging):
            required.update(variant.get("images",[]))
    for i in range(1,4):
        thumb = Path(root)/"growth_v2/thumbnails"/f"variant_{i}.png"
        if not thumb.is_file():
            issues.append(f"Missing thumbnail export {i}")
    for path in required | set(assets):
        try:
            a=assets[path]
            for k in ("rights_basis","source","license","sha256"):
                required_text(a,k)
            actual=hashlib.sha256(asset_path(root,path).read_bytes()).hexdigest()
            if actual!=a["sha256"]:
                raise ValueError("Asset changed")
        except (KeyError,ValueError,OSError,TypeError):
            issues.append(f"Missing or invalid asset provenance: {path}")
    cost=record.get("cost",{})
    try: required_text(cost,"currency")
    except ValueError as exc: issues.append(str(exc))
    for k in ("production_minutes","cash_spent"):
        v = cost.get(k)
        if type(v) not in (int,float) or not math.isfinite(v) or v<0:
            issues.append(f"Missing or invalid cost field: {k}")
    return issues
