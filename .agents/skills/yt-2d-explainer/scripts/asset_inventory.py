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
    return {"assets":records,"paid_provider_calls":0,"missing":sum(r["status"]=="missing_blocked" for r in records),
            "note":"No generation, download or rights approval is performed. Reuse approved art by reference; record rights in compliance.json."}
