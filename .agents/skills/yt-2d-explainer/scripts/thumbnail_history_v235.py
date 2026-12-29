"""Persistent V2 history: live roots and immutable deliverable archives.
Exact hashes always block; near matches require corroborating foreground detail.
A low-resolution fingerprint is not a semantic recognizer.
"""
import hashlib, io, json, re, zipfile
from pathlib import Path, PurePosixPath
from PIL import Image
from episode_schema import load,save
from render_safety import asset_path
from thumbnail_history import near

def _bits(im):
    v=list(im.convert("L").resize((9,8)).getdata())
    return f'{sum((v[y*9+x]>v[y*9+x+1])<<(y*8+x) for y in range(8) for x in range(8)):016x}'
def fingerprint(raw):
    with Image.open(io.BytesIO(raw)) as image:
        im=image.convert("RGB");w,h=im.size
        foreground=im.crop((w//8,h//8,w-w//8,h-h//8))
        return {"sha256":hashlib.sha256(raw).hexdigest(),"dhash":_bits(im),
                "rgb":[v for p in im.resize((3,3)).getdata() for v in p],
                "foreground":_bits(foreground),
                "detail":[v for p in foreground.resize((8,8)).getdata() for v in p]}

def duplicate(a,b):
    if a["sha256"]==b["sha256"]:return True
    if not near(a,b):return False
    return (int(a["foreground"],16)^int(b["foreground"],16)).bit_count()<=5 and sum(abs(x-y) for x,y in zip(a["detail"],b["detail"]))/192<=15

def valid_row(r):
    return isinstance(r,dict) and isinstance(r.get("project"),str) and isinstance(r.get("source"),str) and all(isinstance(r.get(k),str) and re.fullmatch(p,r[k]) for k,p in (("sha256",r"[0-9a-f]{64}"),("dhash",r"[0-9a-f]{16}"),("foreground",r"[0-9a-f]{16}"))) and all(isinstance(r.get(k),list) and len(r[k])==n and all(type(x) is int and 0<=x<=255 for x in r[k]) for k,n in (("rgb",27),("detail",192)))
def validate(doc):
    if not isinstance(doc,dict) or doc.get("version")!=2 or not isinstance(doc.get("scope"),list) or not doc["scope"] or not all(isinstance(x,str) and x.strip() for x in doc["scope"]) or not isinstance(doc.get("sources"),list) or not all(valid_row(r) for r in doc["sources"]):raise ValueError("Invalid persistent thumbnail history")
    return doc

def archive_member(names, project, rel):
    """Resolve exact colocated path, then unique project-qualified suffix only."""
    relative=PurePosixPath(rel)
    def safe(n):
        q=PurePosixPath(n)
        return not q.is_absolute() and ".." not in q.parts and "\\" not in n and ":" not in n and not n.startswith("/") and str(q)==n
    if not safe(rel) or not safe(str(project)):raise ValueError("Invalid archive source path")
    exact=str(project/relative)
    if exact in names:return exact
    suffix=str(PurePosixPath(project.name)/relative)
    matches=[n for n in names if safe(n) and (n==suffix or n.endswith("/"+suffix))]
    if len(matches)!=1:raise ValueError("Missing or ambiguous archive source: "+exact)
    return matches[0]

def archive_gaps(archive):
    """List missing/ambiguous source members without silently dropping history."""
    gaps=[]
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len({n.casefold() for n in names})!=len(names):raise ValueError("Duplicate archive names")
        for n in sorted(x for x in names if x.endswith("/growth_v2/packaging.json")):
            for rel in sorted({i for v in json.loads(z.read(n)) for i in v["images"]}):
                try:archive_member(names,PurePosixPath(n).parent.parent,rel)
                except ValueError as e:gaps.append({"manifest":n,"source":rel,"issue":str(e)})
    return gaps

def collect(roots,archives,current,previous=None):
    current=Path(current).resolve();rows=[];scope=[]
    if previous:
        old=validate(load(previous));rows.extend(old["sources"]);scope.extend(old["scope"])
    for root in roots:
        root=Path(root).resolve()
        if not root.is_dir():raise ValueError("History root missing: "+str(root))
        scope.append(str(root))
        for p in sorted(root.glob("*/growth_v2/packaging.json")):
            project=p.parent.parent.resolve()
            if project==current:continue
            for rel in sorted({i for v in load(p) for i in v["images"]}):
                rows.append({"project":project.name,"source":rel,**fingerprint(asset_path(project,rel).read_bytes())})
    for archive in archives:
        archive=Path(archive)
        with archive.open("rb") as f:hashcode=hashlib.file_digest(f,"sha256").hexdigest()
        scope.append("archive:"+archive.name+":"+hashcode)
        with zipfile.ZipFile(archive) as z:
            names=z.namelist()
            if len({n.casefold() for n in names})!=len(names):raise ValueError("Duplicate archive names")
            for n in sorted(x for x in names if x.endswith("/growth_v2/packaging.json")):
                project=PurePosixPath(n).parent.parent
                if project.name==current.name:continue
                doc=json.loads(z.read(n))
                for rel in sorted({i for v in doc for i in v["images"]}):
                    relative=PurePosixPath(rel)
                    if relative.is_absolute() or ".." in relative.parts or "\\" in rel:raise ValueError("Invalid archive source path")
                    name=archive_member(names,project,rel)
                    if z.getinfo(name).file_size>25*1024*1024:raise ValueError("Excessive thumbnail source")
                    rows.append({"project":project.name,"source":rel,**fingerprint(z.read(name))})
    if not scope:raise ValueError("Provide explicit history sources or a previous persistent inventory")
    by_id={(r["project"],r["source"],r["sha256"]):r for r in rows}
    return validate({"version":2,"scope":sorted(set(scope)),"sources":[by_id[k] for k in sorted(by_id)]})

def audit(variants,project):
    try:
        doc=validate(load(Path(project)/"growth_v2/thumbnail_history.json"))
        seen=[];issues=[]
        for v in variants:
            for rel in v["images"]:
                f=fingerprint(asset_path(project,rel).read_bytes())
                if any(duplicate(f,p) for p in doc["sources"]+seen):issues.append(rel+": exact or corroborated near-duplicate thumbnail art")
                seen.append(f)
        return issues
    except (OSError,TypeError,ValueError,KeyError) as e:return ["Persistent thumbnail history unavailable/invalid: "+str(e)]

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project",type=Path,required=True);p.add_argument("--root",type=Path,action="append",default=[]);p.add_argument("--archive",type=Path,action="append",default=[]);p.add_argument("--previous",type=Path);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--diagnose",action="store_true",help="Report archive gaps without making history inventory")
    a=p.parse_args()
    if a.diagnose:
        print(json.dumps({str(z):archive_gaps(z) for z in a.archive},indent=2));raise SystemExit(1 if any(archive_gaps(z) for z in a.archive) else 0)
    if a.out.exists():p.error("Choose a new output; never overwrite historical inventory")
    save(a.out,collect(a.root,a.archive,a.project,a.previous));print(a.out)
