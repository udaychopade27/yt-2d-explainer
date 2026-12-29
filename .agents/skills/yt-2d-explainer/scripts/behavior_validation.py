"""Typed part behavior and camera-neutral rendered evidence for V2.3.2."""
import math
from episode_schema import digest, required_text
from semantic_plan import validate_plan, BEHAVIORS
from visual_contract import parts
from cinematic import number
from scene_graph import sample

def validate_behavior(beat):
    s=beat["scene"]; p=validate_plan(beat,s.get("semantic_plan"))
    if s.get("semantic_plan_sha256")!=digest(p): raise ValueError("Semantic plan hash mismatch")
    available=parts(s); bindings=s.get("entity_parts")
    if not isinstance(bindings,dict) or set(bindings)!=set(p["entities"]) or len(set(bindings.values()))!=len(bindings) or any(x not in available for x in bindings.values()):
        raise ValueError("Bind each essential semantic entity to distinct painted part")
    used={v for a in s["visual_contract"]["assemblies"] for v in a["parts"].values()}
    if not set(bindings.values())<=used: raise ValueError("Semantic entity lacks assembly evidence")
    graph=s["graph"]; events={e["id"]:e for e in graph.get("events",[])}
    layers={l["id"]:l for l in s["layers"]}
    clauses={c["id"]:c for c in p["clauses"] if c["behavior"]!="static"}
    tracks=s.get("behaviors"); handled=set(); targets=set(); event_ids=set()
    if not isinstance(tracks,list): raise ValueError("Require behavior tracks")
    for t in tracks:
        if not isinstance(t,dict) or set(t)!={"clause","event","kind","subject","reference","parameters"}: raise ValueError("Invalid behavior track")
        c=clauses.get(t["clause"]);e=events.get(t["event"]);kind=t["kind"];q=t["parameters"]
        if not c or t["clause"] in handled or not e or kind!=c["behavior"] or t["subject"]!=bindings[c["subject"]] or t["reference"]!=bindings[c["reference"]]:
            raise ValueError("Behavior must match script-first clause and correct entities")
        if t["subject"].split(":")[0] not in e["layers"]: raise ValueError("Event does not drive behavior subject")
        # Exact triggering words must belong to the relevant narration clause.
        from visual_intent import quote
        quote(c["phrase"],e["phrase"])
        if not isinstance(q,dict): raise ValueError("Invalid behavior parameters")
        a,r=t["subject"],t["reference"]; al,rl=a.split(":")[0],r.split(":")[0]
        if (al,a) in targets: raise ValueError("Overlapping behavior tracks on same part; use a single track or separate parts")
        handled.add(t["clause"]); targets.add((al,a)); event_ids.add(t["event"])
        # Keep reference stationary for actions whose evidence is relative motion.
        if kind!="model":
            if any(sample(layers[rl]["keyframes"],u)!=sample(layers[rl]["keyframes"],0) for u in (.25,.5,.75,1)):
                raise ValueError("Behavior reference must remain stationary")
            if any(z["child"]==rl for z in graph.get("relations",[])): raise ValueError("Behavior reference cannot be attached")
            walking=s.get("style") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and kind=="act" and q.get("gesture")=="walk" and al!=rl
            if not walking and any(sample(layers[al]["keyframes"],u)!=sample(layers[al]["keyframes"],0) for u in (.25,.5,.75,1)):
                raise ValueError("Use part behavior, not entire layer motion")
            if kind!="act" and layers[al].get("rig") and layers[al]["rig"]!="hold": raise ValueError("Part behavior conflicts with active rig")
            # Transform only a tagged group with independent geometry; parent/child
            # references cannot be treated as separate actors.
            node=available[a]
            if node.tag.split("}")[-1]!="g": raise ValueError("Animated part requires SVG group")
            if available[r] in list(node.iter()) or node in list(available[r].iter()):
                raise ValueError("Subject and stationary reference cannot contain one another")
        if kind in ("translate","settle"):
            if set(q)!={"dx","dy","min_fraction"}: raise ValueError("Translation requires vector and observable minimum")
            number(q["dx"],-500,500);number(q["dy"],-500,500);number(q["min_fraction"],.01,1)
            if not (q["dx"] or q["dy"]): raise ValueError("Zero motion")
            if kind=="settle" and (q["dy"]<=0 or abs(q["dx"])>q["dy"]): raise ValueError("Settling must descend relative to container")
        elif kind=="route":
            if set(q)!={"waypoints","nodes","tolerance"} or not isinstance(q["waypoints"],list) or not 2<=len(q["waypoints"])<=12 or len(q["nodes"])!=len(q["waypoints"]) or (len(set(q["nodes"]))!=len(q["nodes"]) and not (s.get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and len(q["nodes"])>=4 and q["nodes"][0]==q["nodes"][-1] and len(set(q["nodes"][:-1]))==len(q["nodes"])-1)): raise ValueError("Route requires distinct waypoint nodes")
            for v in q["waypoints"]:
                if not isinstance(v,list) or len(v)!=2: raise ValueError("Invalid route waypoint")
                for x in v:number(x,-500,500)
            if q["waypoints"][0]!=[0,0] or (len({tuple(x) for x in q["waypoints"]})!=len(q["waypoints"]) and not (s.get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and q["nodes"][0]==q["nodes"][-1] and q["waypoints"][0]==q["waypoints"][-1] and len({tuple(x) for x in q["waypoints"][:-1]})==len(q["waypoints"])-1)): raise ValueError("Route starts at origin and visits distinct locations")
            if any(x not in bindings.values() or x==a for x in q["nodes"]): raise ValueError("Route nodes must be essential visual entities")
            if any(any(sample(layers[x.split(":")[0]]["keyframes"],u)!=sample(layers[x.split(":")[0]]["keyframes"],0) for u in (.25,.5,.75,1)) for x in q["nodes"]): raise ValueError("Route nodes must stay stationary")
            number(q["tolerance"],.01,.15)
        elif kind in ("rotate","oscillate"):
            fields={"pivot","degrees"}|({"cycles"} if kind=="oscillate" else set())
            if set(q)!=fields or not isinstance(q["pivot"],list) or len(q["pivot"])!=2: raise ValueError("Rotation requires explicit SVG pivot")
            for x in q["pivot"]:number(x,-500,500)
            number(abs(q["degrees"]),5,360 if kind=="rotate" else 90)
            if kind=="oscillate" and (type(q["cycles"]) is not int or not 1<=q["cycles"]<=8): raise ValueError("Oscillation requires 1..8 complete cycles")
        elif kind=="deform":
            if s.get("style") not in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") or set(q)!={"pivot","factors"} or not isinstance(q["pivot"],list) or len(q["pivot"])!=2 or not isinstance(q["factors"],list) or len(q["factors"])!=2:raise ValueError("Deform requires V2.3.7 pivot and two axis factors")
            for x in q["pivot"]:number(x,-500,500)
            for x in q["factors"]:number(x,.15,4)
            if max(abs(x-1) for x in q["factors"])<.05:raise ValueError("Insufficient deformation")
        elif kind=="scale":
            if set(q)!={"pivot","factor"} or not isinstance(q["pivot"],list) or len(q["pivot"])!=2: raise ValueError("Scale requires pivot and factor")
            for x in q["pivot"]:number(x,-500,500)
            number(q["factor"],.15,4)
            if abs(q["factor"]-1)<.05: raise ValueError("Insufficient state change")
        elif kind=="reveal":
            if q!={"from":0,"to":1}: raise ValueError("Reveal requires hidden-to-visible state")
        elif kind=="act":
            if s.get("style") not in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") or set(q)!={"gesture","min_fraction"} or q["gesture"] not in {"walk","reach","react"} or layers[al].get("rig")!=q["gesture"] or "character_identity" not in layers[al] or not node.get("data-rig-joint"):
                raise ValueError("Act requires a registered actor joint and authored gesture")
            number(q["min_fraction"],.005,.5)
            if s.get("style") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and q["gesture"]=="walk":
                if not any(x in node.get("data-rig-joint","") for x in ("hip","knee")) or al==rl:
                    raise ValueError("Walking requires independent grounded leg and world reference")
                if sample(layers[al]["keyframes"],0)==sample(layers[al]["keyframes"],1):raise ValueError("Walking requires actual travel")
        elif kind=="conceal":
            if s.get("style") not in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") or q!={"from":1,"to":0}: raise ValueError("Conceal requires V2.3.4 visible-to-hidden state")
        elif kind=="model":
            if set(q)!={"index","channel","min_fraction"} or type(q["index"]) is not int or not 0<=q["index"]<len(graph.get("models",[])): raise ValueError("Bind actual typed model")
            m=graph["models"][q["index"]]
            if m["kind"] not in ("lever","pulley","chain","gear","orbit") or al not in m.values() or rl not in m.values() or al==rl or q["channel"] not in ("distance","angle","y","x"): raise ValueError("Generic model is not evidence of behavior")
            number(q["min_fraction"],.01,1)
    if handled!=set(clauses) or event_ids!=set(events): raise ValueError("Every dynamic clause and event needs a typed behavior")
    if any(t["reference"] in {a for _,a in targets} for t in tracks if t["kind"]!="model"): raise ValueError("Stationary reference cannot be independently animated")
    for tr in tracks:
        if tr["kind"]=="model":continue
        node=available[tr["subject"]]
        for other in tracks:
            if other is not tr and (available[other["subject"]] in list(node.iter()) or node in list(available[other["subject"]].iter())):
                raise ValueError("Nested animated subjects require a separate typed model")
        if tr["kind"]=="route" and set(tr["parameters"]["nodes"]) & {a for _,a in targets}:
            raise ValueError("Route nodes must not be animated")
    quantities=s.get("quantity_evidence")
    if not isinstance(quantities,list) or len(quantities)!=len(p["quantities"]): raise ValueError("Every declared quantity needs evidence")
    for q,b in zip(p["quantities"],quantities):
        if not isinstance(b,dict) or set(b)!={"kind","index","field","reason"}: raise ValueError("Invalid quantity evidence")
        if s.get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and b["kind"]=="orbit_elapsed":
            if type(b["index"]) is not int or not 0<=b["index"]<len(graph.get("models",[])):raise ValueError("Invalid orbital model index")
            m=graph["models"][b["index"]]
            if m["kind"]!="orbit" or m.get("period_unit")!=q["unit"] or b["field"]!="period" or not math.isclose(abs(m["sweep"])*m["period"]/360,q["value"],rel_tol=.001): raise ValueError("Elapsed time contradicts orbit sweep")
            continue
        if s.get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and q["unit"] in ("months","years","days","hours","seconds") and any(m["kind"]=="orbit" for m in graph.get("models",[])):
            raise ValueError("Orbital elapsed quantity must bind orbit_elapsed")
        if b["kind"]=="review":
            required_text(b,"reason")
            if b["index"] is not None or b["field"] is not None: raise ValueError("Review omission must not claim measured proof")
            continue
        sources={"model":graph.get("models",[]),"geometry":s["visual_contract"]["checks"],"behavior":[t["parameters"] for t in tracks]}
        if b["kind"] not in sources or type(b["index"]) is not int or not 0<=b["index"]<len(sources[b["kind"]]): raise ValueError("Missing quantitative model")
        value=sources[b["kind"]][b["index"]].get(b["field"])
        if type(value) not in (float,int) or not math.isclose(value,q["value"],rel_tol=1e-8,abs_tol=1e-8): raise ValueError("Quantity contradicts visual model")
    return tracks

def track_values(scene,t,schedule):
    out=[]
    for tr in scene.get("behaviors",[]):
        k=tr["kind"];q=tr["parameters"]
        if k in ("model","act"):continue
        a,b=schedule[tr["event"]]; u=max(0,min(1,(t-a)/(b-a)))
        value="";opacity=None
        if k in ("translate","settle"): value=f"translate({q['dx']*u} {q['dy']*u})"
        elif k=="route":
            points=q["waypoints"]; z=u*(len(points)-1);i=min(len(points)-2,int(z));f=z-i
            x,y=[p+(r-p)*f for p,r in zip(points[i],points[i+1])]; value=f"translate({x} {y})"
        elif k in ("rotate","oscillate"):
            angle=q["degrees"]*(u if k=="rotate" else math.sin(math.tau*q["cycles"]*u))
            x,y=q["pivot"];value=f"rotate({angle} {x} {y})"
        elif k=="deform":
            x,y=q["pivot"]; fx,fy=(1+(f-1)*u for f in q["factors"]);value=f"translate({x} {y}) scale({fx} {fy}) translate({-x} {-y})"
        elif k=="scale":
            x,y=q["pivot"];f=1+(q["factor"]-1)*u;value=f"translate({x} {y}) scale({f}) translate({-x} {-y})"
        elif k=="reveal":opacity=u
        elif k=="conceal":opacity=1-u
        out.append({"part":tr["subject"],"transform":value,"opacity":opacity})
    if scene.get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from causal_models import dependent_tracks
        out.extend(dependent_tracks(scene,t,schedule))
    return out

def extra_times(scene,schedule):
    times=set()
    for t in scene.get("behaviors",[]):
        a,b=schedule[t["event"]];q=t["parameters"]
        n=q["cycles"]*8 if t["kind"]=="oscillate" else len(q["waypoints"])-1 if t["kind"]=="route" else 8
        times.update(a+(b-a)*i/n for i in range(n+1))
    return times

def evidence_issues(scene,samples,schedule,width,height):
    """Verify actual camera-neutral rendered parts. Geometry proxies, not image semantics."""
    issues=[]; short=min(width,height); eps=short*.005
    def center(b):return ((b[0]+b[2])/2,(b[1]+b[3])/2)
    def angle(p):return math.atan2(p["matrix"][1],p["matrix"][0])
    def diff_angle(a,b):return math.atan2(math.sin(b-a),math.cos(b-a))
    def get(t,part):return min(samples,key=lambda v:abs(v["progress"]-t))["parts"][part]
    for tr in scene.get("behaviors",[]):
        k=tr["kind"];q=tr["parameters"];a,b=schedule[tr["event"]];subject,ref=tr["subject"],tr["reference"]
        def at(u,part=subject):return get(a+(b-a)*u,part)
        try:
            start,end=at(0),at(1)
            r0,r1=at(0,ref),at(1,ref)
            if (k!="conceal" and not end["visible"]) or not r0["visible"] or not r1["visible"]: raise ValueError("Invisible outcome/reference")
            if k!="reveal" and not start["visible"]:raise ValueError("Invisible action subject")
            # Relative to camera-free coordinates, reference must not move in internal behaviors.
            if k!="model" and any(math.dist(center(r0["neutral"]),center(x["parts"][ref]["neutral"]))>eps for x in samples if a<=x["progress"]<=b):
                raise ValueError("Reference moved with subject")
            x0,y0=center(start["neutral"]); x1,y1=center(end["neutral"]);dx,dy=x1-x0,y1-y0
            if k in ("translate","settle"):
                expected=(q["dx"],q["dy"]);length=math.hypot(*expected)
                if (dx*expected[0]+dy*expected[1])/length<q["min_fraction"]*short or (k=="settle" and dy<=0): raise ValueError("Required relative displacement absent")
            elif k=="route":
                for i,node in enumerate(q["nodes"]):
                    u=i/(len(q["nodes"])-1)
                    if math.dist(center(at(u)["neutral"]),center(at(u,node)["neutral"]))>q["tolerance"]*short: raise ValueError("Subject missed route node")
                    if math.dist(center(at(0,node)["neutral"]),center(at(1,node)["neutral"]))>eps:raise ValueError("Route node moved")
            elif k=="oscillate":
                base=angle(start);n=q["cycles"]*4;tol=math.radians(2)
                for i in range(n+1):
                    expected=math.radians(q["degrees"])*math.sin(math.tau*q["cycles"]*i/n)
                    if abs(diff_angle(base,angle(at(i/n)))-expected)>tol:raise ValueError("Required oscillation cycle not rendered")
            elif k=="rotate":
                # Sample increments to allow complete turns without angle wrapping.
                angles=[angle(at(i/8)) for i in range(9)]
                if scene.get("style") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
                    px,py=q["pivot"]
                    def screen(v):
                        aa,bb,cc,dd,ee,ff=v["matrix"];return (aa*px+cc*py+ee,bb*px+dd*py+ff)
                    anchor=screen(start);x,y=anchor
                    if not any(box[0]-eps<=x<=box[2]+eps and box[1]-eps<=y<=box[3]+eps for box in (start["neutral"],r0["neutral"])):raise ValueError("Rotation pivot is outside subject and reference")
                    if any(math.dist(anchor,screen(at(i/8)))>eps for i in range(9)):raise ValueError("Rotation pivot drifts")
                if abs(sum(diff_angle(x,y) for x,y in zip(angles,angles[1:]))-math.radians(q["degrees"]))>math.radians(3):raise ValueError("Rotation not rendered")
            elif k=="deform":
                def mags(p):return [math.hypot(*p["matrix"][:2]),math.hypot(*p["matrix"][2:4])]
                if any(abs(e/s-f)>.04 for e,s,f in zip(mags(end),mags(start),q["factors"])):raise ValueError("Deformation not rendered")
                x,y=q["pivot"]
                def projected(p):
                    a,b,c,d,e,f=p["matrix"];return (a*x+c*y+e,b*x+d*y+f)
                if math.dist(projected(start),projected(end))>eps:raise ValueError("Deformation pivot drifts")
            elif k=="scale":
                def mag(p):return math.hypot(*p["matrix"][:2])
                if abs(mag(end)/mag(start)-q["factor"])>.04:raise ValueError("Scale state change not rendered")
            elif k=="reveal":
                if start["visible"] or not end["visible"]:raise ValueError("Reveal state absent")
            elif k=="act":
                moved=max(math.dist(center(start["neutral"]),center(at(i/8)["neutral"])) for i in range(9))/short
                if moved<q["min_fraction"]:raise ValueError("Actor gesture lacks visible joint movement")
                if scene.get("style") in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and q["gesture"]=="walk":
                    if math.hypot(dx,dy)/short<q["min_fraction"]:raise ValueError("Walking does not travel relative to world")
            elif k=="conceal":
                if not start["visible"] or end["visible"]:raise ValueError("Conceal state absent")
            elif k=="model":
                d0=center(r0["neutral"]);d1=center(r1["neutral"])
                relx=dx-(d1[0]-d0[0]);rely=dy-(d1[1]-d0[1])
                value={"distance":math.hypot(relx,rely)/short,"x":abs(relx)/short,"y":abs(rely)/short,"angle":abs(diff_angle(angle(start),angle(end)))/math.pi}[q["channel"]]
                if value<q["min_fraction"]:raise ValueError("Typed model has no observed relative change")
        except (KeyError,ValueError,TypeError,ZeroDivisionError) as exc:
            issues.append(f"{tr['clause']}: {exc}")
    if scene.get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from causal_models import evidence
        issues.extend(evidence(scene,samples,schedule,width,height))
    return issues
