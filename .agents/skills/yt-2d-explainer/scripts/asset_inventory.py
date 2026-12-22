"""Read-only inventory of cinematic asset requests and locally available files."""
from cinematic import asset_paths
from render_safety import asset_path
from release_manifest import sha
from pathlib import Path

def inventory(episode, project):
    project=Path(project)
    records=[]
    for rel in sorted(asset_paths(episode["beats"])):
        try:
            p=asset_path(project,rel)
            records.append({"path":rel,"status":"present_unreviewed","sha256":sha(p),"bytes":p.stat().st_size})
        except (OSError,ValueError):
            records.append({"path":rel,"status":"missing_blocked"})
    inline=[{"beat":b["id"],"asset":l["library_asset"],"sha256":l.get("library_sha256")} for b in episode["beats"] for l in b.get("scene",{}).get("layers",[]) if l.get("library_asset")]
    return {"inline_library_assets":inline,"assets":records,"paid_provider_calls":0,"missing":sum(r["status"]=="missing_blocked" for r in records),
            "note":"No generation, download or rights approval is performed. Reuse approved art by reference; record rights in compliance.json."}


def request_status(requests,project):
    """Optional local artwork queue. Never contacts a provider; rerun after files arrive."""
    if not isinstance(requests,list): raise ValueError("Requests must be a list")
    records=[]; seen=set()
    for item in requests:
        rel=item["path"]
        if not isinstance(rel,str) or Path(rel).is_absolute() or "\\" in rel or ":" in rel or ".." in Path(rel).parts or Path(rel).suffix.lower() not in (".png",".jpg",".jpeg",".webp") or rel in seen:
            raise ValueError("Unique project-local raster paths required")
        seen.add(rel)
        if item.get("paid_allowed",False) is not False: raise ValueError("Paid generation disallowed")
        try:
            p=asset_path(project,rel)
            from PIL import Image
            with Image.open(p) as im: im.verify()
            records.append({"path":rel,"status":"present_unreviewed","sha256":sha(p)})
        except (OSError,ValueError): records.append({"path":rel,"status":"waiting_for_local_art"})
    return {"records":records,"cash_budget":0,"paid_provider_calls":0,"pending":sum(r["status"]=="waiting_for_local_art" for r in records)}
