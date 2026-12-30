"""Composable dependent translations and camera-neutral causal evidence."""
import math
from cinematic import number
from visual_contract import parts

def validate_checks(scene):
    checks=scene.get("causal_checks")
    if not isinstance(checks,list):raise ValueError("Declare causal checks (empty only where not applicable)")
    known=parts(scene); tracks={t["subject"]:t for t in scene["behaviors"]}; followers=set()
    clauses={c["id"] for c in scene["semantic_plan"]["clauses"]}
    for c in checks:
        if c.get("clause") not in clauses or c.get("a") not in known or c.get("b") not in known or c["a"]==c["b"]:raise ValueError("Invalid causal entities")
        if c["a"] not in scene["entity_parts"].values() or c["b"] not in scene["entity_parts"].values():raise ValueError("Causal evidence must reference semantic entities")
        number(c.get("tolerance"),.001,.08)
        if c.get("kind")=="coupled":
            if c["a"] not in tracks or tracks[c["a"]]["kind"] not in ("translate","settle") or tracks[c["a"]]["clause"]!=c["clause"]:raise ValueError("Coupling needs a translated driver in clause")
            if c["b"] in tracks or c["b"] in followers or c["a"].split(":")[0]!=c["b"].split(":")[0]:raise ValueError("Follower must be untracked part in same coordinate space")
            a,b=known[c["a"]],known[c["b"]]
            if b.tag.split("}")[-1]!="g" or a in list(b.iter()) or b in list(a.iter()):raise ValueError("Coupled parts must be independent groups")
            ratio=number(c.get("ratio"),-100,100)
            if not c["ratio"]:raise ValueError("Nonzero coupling ratio")
            if "area_ratio" in c:
                number(c["area_ratio"],.01,100)
                if not math.isclose(abs(c["ratio"])*c["area_ratio"],1,rel_tol=.001):raise ValueError("Ideal incompressible displacement contradicts area ratio")
            followers.add(c["b"])
        elif c.get("kind")=="coupled_rotation":
            if scene.get("style")!="flat_v2_3_9":raise ValueError("Coupled rotation requires stabilized V2.3.9")
            if c["a"] not in tracks or tracks[c["a"]]["kind"]!="rotate" or tracks[c["a"]]["clause"]!=c["clause"]:raise ValueError("Coupled rotation needs a rotating driver")
            if c["b"] in tracks or c["b"] in followers:raise ValueError("Rotation follower must be independent and untracked")
            a,b=known[c["a"]],known[c["b"]]
            if b.tag.split("}")[-1]!="g" or a in list(b.iter()) or b in list(a.iter()):raise ValueError("Rotation follower needs independent group")
            if not isinstance(c.get("pivot"),list) or len(c["pivot"])!=2:raise ValueError("Follower pivot must use its own SVG coordinates")
            for v in c["pivot"]:number(v,-500,500)
            number(c.get("ratio"),-8,8)
            if not c["ratio"] or abs(c["ratio"]*tracks[c["a"]]["parameters"]["degrees"])>360:raise ValueError("Unsupported follower angular sweep")
            followers.add(c["b"])
        elif c.get("kind") not in ("contact","containment","fixed_orientation"):
            raise ValueError("Unknown causal check")
    if followers & {x["reference"] for x in scene["behaviors"]}:raise ValueError("Moving follower cannot be stationary reference")

def dependent_tracks(scene,t,schedule):
    tracks={x["subject"]:x for x in scene.get("behaviors",[])};out=[]
    for c in scene.get("causal_checks",[]):
        if c["kind"] not in ("coupled","coupled_rotation"):continue
        tr=tracks[c["a"]];a,b=schedule[tr["event"]];u=max(0,min(1,(t-a)/(b-a)));p=tr["parameters"];r=c["ratio"]
        if c["kind"]=="coupled_rotation":
            x,y=c["pivot"];transform=f"rotate({p['degrees']*u*r} {x} {y})"
        else:transform=f"translate({p['dx']*u*r} {p['dy']*u*r})"
        out.append({"part":c["b"],"transform":transform,"opacity":None})
    return out

def evidence(scene,samples,schedule,w,h):
    out=[];short=min(w,h);tracks={x["subject"]:x for x in scene["behaviors"]}
    def center(v):b=v["neutral"];return ((b[0]+b[2])/2,(b[1]+b[3])/2)
    for c in scene.get("causal_checks",[]):
        try:
            k=c["kind"];tol=c["tolerance"]*short
            seq=samples
            if k in ("coupled","coupled_rotation"):
                start,end=schedule[tracks[c["a"]]["event"]]
                seq=[x for x in seq if start-1e-8<=x["progress"]<=end+1e-8]
            if len(seq)<2:raise ValueError("Missing causal samples")
            a0,b0=(seq[0]["parts"][c[x]] for x in ("a","b"))
            if k=="coupled_rotation":
                def sweep(ref):
                    angles=[math.atan2(v["matrix"][1],v["matrix"][0]) for v in (z["parts"][ref] for z in seq)]
                    return sum(math.remainder(y-x,math.tau) for x,y in zip(angles,angles[1:]))
                expected=math.radians(tracks[c["a"]]["parameters"]["degrees"])*c["ratio"]
                if abs(sweep(c["b"])-expected)>math.radians(3) or abs(sweep(c["b"])-sweep(c["a"])*c["ratio"])>math.radians(3):
                    raise ValueError("Rendered follower rotation contradicts ratio")
            for sample in seq:
                a,b=(sample["parts"][c[x]] for x in ("a","b"))
                if not a["visible"] or not b["visible"]:raise ValueError("Invisible causal entity")
                A,B=a["neutral"],b["neutral"]
                if k=="coupled":
                    d=[x-y for x,y in zip(center(a),center(a0))];e=[x-y for x,y in zip(center(b),center(b0))]
                    if math.dist(e,[c["ratio"]*x for x in d])>tol:raise ValueError("Rendered follower displacement contradicts driver")
                elif k=="contact":
                    gap=math.hypot(max(0,A[0]-B[2],B[0]-A[2]),max(0,A[1]-B[3],B[1]-A[3]))
                    if gap>tol:raise ValueError("Contact lost")
                elif k=="containment" and (A[0]<B[0]-tol or A[1]<B[1]-tol or A[2]>B[2]+tol or A[3]>B[3]+tol):raise ValueError("Containment lost")
                elif k=="fixed_orientation":
                    angle=lambda x:math.atan2(x["matrix"][1],x["matrix"][0])
                    if abs(math.remainder(angle(a)-angle(a0),math.tau))>c["tolerance"]:raise ValueError("Orientation changed")
        except (KeyError,TypeError,ValueError) as e:out.append(c["clause"]+": "+str(e))
    return out
