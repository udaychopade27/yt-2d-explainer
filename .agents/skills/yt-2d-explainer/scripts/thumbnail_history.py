"""Local cross-project thumbnail fingerprint inventory; no network or paid calls."""
from pathlib import Path
from PIL import Image
from release_manifest import sha
from episode_schema import load,save
from render_safety import asset_path
def fingerprint(path):
    with Image.open(path) as im:
        vals=list(im.convert("L").resize((9,8)).getdata())
        bits=sum((vals[y*9+x]>vals[y*9+x+1])<< (y*8+x) for y in range(8) for x in range(8))
        rgb=list(im.convert("RGB").resize((3,3)).getdata())
    return {"sha256":sha(path),"dhash":f"{bits:016x}","rgb":[v for p in rgb for v in p]}
def near(a,b):
    return (int(a["dhash"],16)^int(b["dhash"],16)).bit_count()<=5 and sum(abs(x-y) for x,y in zip(a["rgb"],b["rgb"]))/27<=18
def scan(root,current):
    current=Path(current).resolve();rows=[]
    for p in sorted(Path(root).glob("*/growth_v2/packaging.json")):
        project=p.parent.parent.resolve()
        if project==current:continue
        for rel in sorted({i for v in load(p) for i in v["images"]}):
            rows.append({"project":project.name,"source":rel,**fingerprint(asset_path(project,rel))})
    return {"version":1,"scope":str(Path(root).resolve()),"sources":rows}
def audit(variants,project):
    try:
        doc=load(Path(project)/"growth_v2/thumbnail_history.json")
        if doc["version"]!=1 or not doc["scope"] or not isinstance(doc["sources"],list):raise ValueError("Invalid history inventory")
        previous=doc["sources"]; seen=[];issues=[]
        for v in variants:
            for rel in v["images"]:
                f=fingerprint(asset_path(project,rel))
                if any(f["sha256"]==p["sha256"] or near(f,p) for p in previous+seen):
                    issues.append(rel+": exact or near-duplicate thumbnail art")
                seen.append(f)
        return issues
    except (OSError,KeyError,TypeError,ValueError) as e:return ["Thumbnail history unavailable/invalid: "+str(e)]
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("project",type=Path);a=p.parse_args()
    output=a.project/"growth_v2/thumbnail_history.json"
    if output.exists():raise SystemExit("Inventory exists; review before replacing")
    save(output,scan(a.root,a.project));print(output)
