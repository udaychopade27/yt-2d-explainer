"""Author-defined, aspect-aware connected scenes. No semantic inference or physics solver."""
import math
from xml.etree import ElementTree as ET
from functools import lru_cache

DEFAULT={"x":0,"y":0,"scale":1,"rotation":0,"opacity":1}
RELATIONS={"attach","ground","hand","load"}
MODELS={"lever","pulley","gear","flow","interaction","custom","chain","orbit"}

def finite(value,lo,hi):
    if type(value) not in (int,float) or not math.isfinite(value) or not lo<=value<=hi:
        raise ValueError(f"Expected finite value in {lo}..{hi}")
    return value

def point(p):
    if not isinstance(p,list) or len(p)!=2: raise ValueError("Anchor must have two coordinates")
    return [finite(x,0,100) for x in p]

def sample(frames,t):
    a,b=next((a,b) for a,b in zip(frames,frames[1:]) if b["t"]>=t)
    u=max(0,min(1,(t-a["t"])/(b["t"]-a["t"]))); u=u*u*(3-2*u)
    return {k:a.get(k,d)+(b.get(k,d)-a.get(k,d))*u for k,d in DEFAULT.items()}

def validate_graph(beat, *, artwork=False):
    s=beat["scene"]; g=s.get("graph")
    if not isinstance(g,dict): raise ValueError("V2.2 graph required")
    if set(g)-{"entities","events","relations","connectors","models","static_reason"}: raise ValueError("Unknown graph field")
    layers={l["id"]:l for l in s["layers"]}
    for l in layers.values():
        if l["kind"]=="svg": viewbox(l["svg"])
    entities=g.get("entities")
    if not isinstance(entities,dict) or not entities: raise ValueError("Declare required entities")
    for lid,meaning in entities.items():
        if lid not in layers or layers[lid]["role"]!="subject" or not isinstance(meaning,str) or not meaning.strip(): raise ValueError("Required entity must name a subject layer and its meaning")
    events=g.get("events",[])
    if not isinstance(events,list) or len(events)>24: raise ValueError("Invalid events")
    seen=set()
    from words import norm
    narration=[norm(w) for w in beat.get("text","").split() if norm(w)]
    driven=set()
    for e in events:
        if not isinstance(e,dict) or set(e)!={"id","phrase","action","result","layers","seconds"}: raise ValueError("Invalid event fields")
        if not all(isinstance(e[k],str) and e[k].strip() for k in ("id","phrase","action","result")) or e["id"] in seen: raise ValueError("Invalid/duplicate event")
        seen.add(e["id"])
        tokens=[norm(w) for w in e["phrase"].split() if norm(w)]
        if not artwork and (not tokens or sum(narration[i:i+len(tokens)]==tokens for i in range(len(narration)))!=1): raise ValueError("Event phrase must occur exactly once in beat narration")
        finite(e["seconds"],.08,60)
        if not isinstance(e["layers"],list) or not e["layers"] or len(set(e["layers"]))!=len(e["layers"]) or any(l not in layers or (l in driven and s.get("style") not in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9")) for l in e["layers"]): raise ValueError("Event requires unique existing driven layers")
        if s.get("style") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and any(l in driven and any(sample(layers[l]["keyframes"],t)!=sample(layers[l]["keyframes"],0) for t in (.25,.5,.75,1)) for l in e["layers"]): raise ValueError("Outer transform cannot be driven by multiple events")
        driven.update(e["layers"])
        if not any(l in entities for l in e["layers"]): raise ValueError("Event must drive a required entity")
        if not any(any(sample(layers[l]["keyframes"],t)!=sample(layers[l]["keyframes"],0) for t in (.25,.5,.75,1)) for l in e["layers"]) and not (s.get("style") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and any(tr.get("event")==e["id"] and tr.get("kind")!="model" for tr in s.get("behaviors",[]))): raise ValueError("Event has no animated transform")
    if not events and not artwork and (not isinstance(g.get("static_reason"),str) or not g["static_reason"].strip()): raise ValueError("Explain intentionally static beat")
    if not events and not artwork and any(any(sample(layers[l]["keyframes"],t)!=sample(layers[l]["keyframes"],0) for t in (.25,.5,.75,1)) for l in entities): raise ValueError("Animated required entities need narration events")
    rels=g.get("relations",[])
    if not isinstance(rels,list) or len(rels)>12: raise ValueError("Invalid relations")
    links={}
    for r in rels:
        if not isinstance(r,dict) or set(r)!={"kind","child","parent","child_anchor","parent_anchor","inherit_rotation"}: raise ValueError("Invalid attachment")
        c,p=r["child"],r["parent"]
        if r["kind"] not in RELATIONS or c==p or c not in layers or p not in layers or c in links or type(r["inherit_rotation"]) is not bool: raise ValueError("Invalid attachment endpoints")
        if layers[c]["role"]=="background": raise ValueError("Background cannot be attached")
        point(r["child_anchor"]);point(r["parent_anchor"])
        if any(layers[i]["kind"]!="svg" for i in (c,p)): raise ValueError("Connected anchors require SVG artwork with known viewBox")
        # Anchors on the outer layer rectangle are author-supplied, not detected artwork.
        if r["kind"]=="hand" and layers[c].get("rig") not in (None,"hold"): raise ValueError("Hand contact requires fixed hold pose or custom static SVG")
        if r["kind"]=="ground" and layers[c].get("rig") not in (None,"hold","idle"): raise ValueError("Ground contact requires static/idle feet")
        if any(f.get("x",0)!=0 or f.get("y",0)!=0 for f in layers[c]["keyframes"]): raise ValueError("Attached child cannot have independent translation")
        links[c]=p
    for c in links:
        seenpath=set()
        while c in links:
            if c in seenpath: raise ValueError("Attachment cycle")
            seenpath.add(c);c=links[c]
    if not artwork:
        for lid in entities:
            l=layers[lid]
            if all(f.get("opacity",1)<.05 for f in l["keyframes"]): raise ValueError("Required entity never visible")
            if lid not in driven and lid not in links and any(sample(l["keyframes"],t)!=sample(l["keyframes"],0) for t in (.25,.5,.75,1)): raise ValueError("Required moving entity has no event or attachment")
    connectors=g.get("connectors",[])
    if not isinstance(connectors,list) or len(connectors)>12: raise ValueError("Invalid connectors")
    for c in connectors:
        if not isinstance(c,dict) or set(c)!={"kind","points"} or c["kind"] not in ("rope","line","flow") or not isinstance(c["points"],list) or not 2<=len(c["points"])<=12: raise ValueError("Invalid connector")
        for p in c["points"]:
            if not isinstance(p,dict) or set(p)!={"layer","anchor"} or p["layer"] not in layers: raise ValueError("Invalid connector endpoint")
            point(p["anchor"])
            if layers[p["layer"]]["kind"]!="svg": raise ValueError("Connector anchors require SVG artwork")
    models=g.get("models",[])
    if not isinstance(models,list) or len(models)>8: raise ValueError("Invalid mechanism models")
    for m in models:
        if not isinstance(m,dict) or m.get("kind") not in MODELS: raise ValueError("Unknown mechanism")
        kind=m["kind"]
        if kind=="lever":
            if set(m)!={"kind","beam","load","effort","ratio"} or any(m[k] not in entities for k in ("beam","load","effort")): raise ValueError("Invalid lever")
            beam=layers[m["beam"]]; pivot=beam.get("pivot",[50,50])
            if beam["id"] not in driven or len({f.get("rotation",0) for f in beam["keyframes"]})<2: raise ValueError("Lever beam must rotate on its narrated event")
            if beam["id"] in links:
                support=layers[links[beam["id"]]]
                if (support["id"] in links and s.get("style") not in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9")) or any(sample(support["keyframes"],t)!=sample(support["keyframes"],0) for t in (.25,.5,.75,1)): raise ValueError("Lever support must remain fixed during demonstration")
                if s.get("style") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
                    ancestor=support["id"]
                    while ancestor in links:
                        ancestor=links[ancestor]
                        if any(sample(layers[ancestor]["keyframes"],t)!=sample(layers[ancestor]["keyframes"],0) for t in (.25,.5,.75,1)):
                            raise ValueError("Lever grounding ancestor must remain fixed")
                r=next(r for r in rels if r["child"]==beam["id"])
                if r["child_anchor"]!=pivot or r["inherit_rotation"]: raise ValueError("Lever support must attach at its pivot without inherited rotation")
            attachments={r["child"]:r for r in rels if r["parent"]==m["beam"]}
            if any(k not in attachments for k in (m["load"],m["effort"])): raise ValueError("Lever load and effort must attach to beam")
            a,b=(attachments[m[k]]["parent_anchor"] for k in ("load","effort"))
            d1,d2=a[0]-pivot[0],b[0]-pivot[0]
            if abs(a[1]-pivot[1])>1e-6 or abs(b[1]-pivot[1])>1e-6 or d1*d2>=0 or abs(abs(d2/d1)-finite(m["ratio"],.1,100))>1e-5: raise ValueError("Lever anchors must straddle pivot at declared arm ratio")
            if any(f.get("x",0) or f.get("y",0) or f.get("scale",1)!=1 for f in beam["keyframes"]): raise ValueError("Lever demo requires fixed pivot and scale")
        elif kind=="orbit":
            if s.get("style") not in ("flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") or (set(m)-({"fixed_angle","period","period_unit"} if s.get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") else set()))!={"kind","center","body","light","radius","start_angle","sweep"} or (m["body"] in (m["center"],m["light"]) or (m["center"]==m["light"] and s.get("style") not in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"))) or any(m[k] not in entities for k in ("center","body","light")): raise ValueError("Invalid lit orbit")
            finite(m["radius"],1,45);finite(m["start_angle"],-360,360);finite(m["sweep"],-360,360)
            if "fixed_angle" in m: finite(m["fixed_angle"],-360,360)
            if "period" in m or "period_unit" in m:
                finite(m["period"],.001,1e9)
                if m["period_unit"] not in ("days","months","years","seconds","hours"): raise ValueError("Invalid orbital period unit")
            body=layers[m["body"]]
            if not m["sweep"] or body["id"] not in driven or any(layers[m[k]]["id"] in links for k in ("center","body","light")): raise ValueError("Orbit requires independent driven body")
            if any(sample(layers[m[k]]["keyframes"],t)!=sample(layers[m[k]]["keyframes"],0) for k in ("center","light") for t in (.25,.5,.75,1)): raise ValueError("Orbit center and light must stay fixed")
            if any(f.get("x",0) or f.get("y",0) or f.get("scale",1)!=1 for f in body["keyframes"]): raise ValueError("Orbit uses angle track, not free translation")
            if body["keyframes"][0].get("rotation",0)!=0 or body["keyframes"][-1].get("rotation",0)!=m["sweep"]: raise ValueError("Orbit angle track must match sweep")
            expected="prop/planet_axis" if s.get("style") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and "fixed_angle" in m else "prop/lit_sphere"
            if body.get("library_asset")!=expected: raise ValueError("Orbit requires matching lit sphere or fixed-axis planet asset")
        elif kind in ("pulley","gear","chain"):
            if set(m)!=({"kind","driver","follower","ratio","driver_teeth","follower_teeth"} if kind=="chain" else {"kind","driver","follower","ratio"}) or any(m[k] not in entities for k in ("driver","follower")) or m["driver"]==m["follower"]: raise ValueError("Invalid coupled mechanism")
            ratio=finite(m["ratio"],-100,100)
            if not ratio: raise ValueError("Nonzero ratio required")
            a,b=(layers[m[k]] for k in ("driver","follower"))
            channel="y" if kind=="pulley" else "rotation"
            if a["id"] in links or b["id"] in links: raise ValueError("Coupled tracks must be independent roots")
            if kind=="pulley" and not any(c["kind"]=="rope" and {a["id"],b["id"]}<={p["layer"] for p in c["points"]} for c in connectors): raise ValueError("Pulley requires rope connecting effort and load")
            ea=[e["id"] for e in events if a["id"] in e["layers"]]; eb=[e["id"] for e in events if b["id"] in e["layers"]]
            if ea!=eb or not ea: raise ValueError("Coupled tracks must share narration event")
            if [f["t"] for f in a["keyframes"]]!=[f["t"] for f in b["keyframes"]]: raise ValueError("Coupled tracks require identical keyframe times")
            if kind=="chain":
                if s.get("style") not in ("flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") or ratio<=0: raise ValueError("Uncrossed chain requires positive ratio")
                na,nb=m["driver_teeth"],m["follower_teeth"]
                if any(type(n) is not int or not 8<=n<=80 for n in (na,nb)) or abs(ratio-na/nb)>1e-6: raise ValueError("Chain ratio must match tooth counts")
                from svg_factory import prop
                from asset_library import tagged_svg
                if any(l.get("svg") not in ((prop("sprocket",teeth=n),tagged_svg(prop("sprocket",teeth=n),"prop","sprocket")) if s.get("style") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") else (prop("sprocket",teeth=n),)) for l,n in ((a,na),(b,nb))): raise ValueError("Chain requires tooth-count-specific sprocket art")
                radius_a,radius_b=(_chain_radius(l,stage_size(s["aspect"])) for l in (a,b))
                if abs(radius_a/radius_b-ratio)>.005: raise ValueError("Sprocket pitch radii must match tooth ratio")
                if any(f.get("x",0) or f.get("y",0) or f.get("scale",1)!=1 for l in (a,b) for f in l["keyframes"]): raise ValueError("Chain axes must remain fixed")
                chain_points(a,b,DEFAULT,DEFAULT,stage_size(s["aspect"]))
            if kind=="gear" and ratio>=0: raise ValueError("External gear pair requires opposite rotation")
            if len({f.get(channel,0) for f in a["keyframes"]})<2: raise ValueError("Coupled model must move in its declared channel")
            times=sorted({f["t"] for l in (a,b) for f in l["keyframes"]})
            for t in times+[(x+y)/2 for x,y in zip(times,times[1:])]:
                da=sample(a["keyframes"],t)[channel]-sample(a["keyframes"],0)[channel]
                db=sample(b["keyframes"],t)[channel]-sample(b["keyframes"],0)[channel]
                if abs(db-da*ratio)>1e-5: raise ValueError("Coupled motion violates declared ratio")
        else:
            if set(m)!={"kind","description"} or not isinstance(m["description"],str) or not m["description"].strip(): raise ValueError("Custom model needs a reviewable description")
    # Constant rope length for the declared idealized pulley routing.
    for m in models:
        if m["kind"]!="pulley": continue
        pairs={m["driver"],m["follower"]}
        indices=[i for i,c in enumerate(connectors) if c["kind"]=="rope" and pairs<={p["layer"] for p in c["points"]}]
        def lengths(t):
            data=evaluate(s,t,{e["id"]:[0,1] for e in events})
            return [sum(math.dist(a,b) for a,b in zip(data["connectors"][i]["points"],data["connectors"][i]["points"][1:])) for i in indices]
        initial=lengths(0)
        for t in [i/20 for i in range(1,21)]:
            if any(abs(a-b)>max(2,a*.005) for a,b in zip(initial,lengths(t))): raise ValueError("Pulley rope length changes; correct routing or motion ratio")
    return g

def stage_size(aspect):
    return (1080,1920) if aspect=="9:16" else (1920,1080)

@lru_cache(maxsize=256)
def viewbox(svg):
    root=ET.fromstring(svg)
    if root.get("preserveAspectRatio","xMidYMid meet") not in ("xMidYMid","xMidYMid meet"): raise ValueError("Connected SVG requires centered contain aspect")
    _,_,vw,vh=map(float,root.get("viewBox").split())
    if not all(math.isfinite(x) and x>0 for x in (vw,vh)): raise ValueError("Invalid SVG viewBox")
    return vw,vh

def art_box(layer,size):
    W,H=size;x,y,w,h=layer["box"];w*=W/100;h*=H/100
    if layer.get("kind")=="svg":
        vw,vh=viewbox(layer["svg"])
        scale=min(w/vw,h/vh);aw,ah=vw*scale,vh*scale
        return ((w-aw)/2,(h-ah)/2,aw,ah,w,h)
    return (0,0,w,h,w,h)

def pivot_css(layer,size):
    ax,ay,aw,ah,w,h=art_box(layer,size);px,py=layer.get("pivot",[50,50])
    return [(ax+aw*px/100)*100/w,(ay+ah*py/100)*100/h]

def pose_point(layer,v,anchor,size,outer=False):
    W,H=size;x,y,w,h=layer["box"]; ax,ay,aw,ah,bw,bh=art_box(layer,size)
    if outer: ax,ay,aw,ah=0,0,bw,bh
    px,py=pivot_css(layer,size);ox=x*W/100+bw*px/100;oy=y*H/100+bh*py/100
    dx=(ax+aw*anchor[0]/100-bw*px/100)*v["scale"]
    dy=(ay+ah*anchor[1]/100-bh*py/100)*v["scale"]
    a=math.radians(v["rotation"])
    return (ox+v["x"]*W/100+dx*math.cos(a)-dy*math.sin(a),oy+v["y"]*H/100+dx*math.sin(a)+dy*math.cos(a))

def _chain_radius(layer,size):
    return art_box(layer,size)[2]*.40

def chain_points(a,b,av,bv,size):
    # Tangent runs and wrapped arcs of an ideal uncrossed chain.
    ca=pose_point(a,av,[50,50],size);cb=pose_point(b,bv,[50,50],size)
    ra,rb=_chain_radius(a,size),_chain_radius(b,size)
    d=math.dist(ca,cb)
    if d<=ra+rb: raise ValueError("Chain sprockets overlap")
    theta=math.atan2(cb[1]-ca[1],cb[0]-ca[0]);alpha=math.acos((ra-rb)/d)
    def arc(c,r,lo,hi):
        return [(c[0]+r*math.cos(lo+(hi-lo)*i/24),c[1]+r*math.sin(lo+(hi-lo)*i/24)) for i in range(25)]
    pts=arc(ca,ra,theta+alpha,theta+2*math.pi-alpha)+arc(cb,rb,theta-alpha,theta+alpha)
    return pts+[pts[0]]

def evaluate(scene,t,schedule):
    size=stage_size(scene["aspect"]); W,H=size
    layers={l["id"]:l for l in scene["layers"]};g=scene["graph"]
    windows={lid:schedule[e["id"]] for e in g.get("events",[]) for lid in e["layers"]}
    rels={r["child"]:r for r in g.get("relations",[])}
    values={}
    def visit(lid):
        if lid in values:return values[lid]
        l=layers[lid];u=t
        if lid in windows:
            a,b=windows[lid];u=max(0,min(1,(t-a)/(b-a)))
        v=sample(l["keyframes"],u)
        if lid in rels:
            r=rels[lid];p=layers[r["parent"]];pv=visit(p["id"])
            if r["inherit_rotation"]:v["rotation"]+=pv["rotation"]
            a=pose_point(l,v,r["child_anchor"],size);b=pose_point(p,pv,r["parent_anchor"],size)
            v["x"]+=(b[0]-a[0])*100/W;v["y"]+=(b[1]-a[1])*100/H
        if scene.get("style") in ("flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): v["rig_progress"]=u
        if scene.get("style") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and "pan_depth" in l:
            cam=sample(scene["camera"],t)
            v["x"]+=(l["pan_depth"]-1)*cam["x"];v["y"]+=(l["pan_depth"]-1)*cam["y"]
        v["origin"]=pivot_css(l,size)
        values[lid]=v;return v
    for lid in layers:visit(lid)
    if "execution_v241" in scene:
        for travel in scene["execution_v241"]["travel"]:
            a,b=schedule[travel["event"]]; u=max(0,min(1,(t-a)/(b-a)))
            path=travel["waypoints"]; step=u*(len(path)-1); i=min(len(path)-2,int(step)); f=step-i
            values[travel["actor"]].update(x=path[i][0]+f*(path[i+1][0]-path[i][0]),
                                           y=path[i][1]+f*(path[i+1][1]-path[i][1]),rig_progress=u)
    for m in g.get("models",[]):
        if m["kind"]!="orbit": continue
        lid=m["body"]; body=layers[lid];v=values[lid]
        center=pose_point(layers[m["center"]],values[m["center"]],[50,50],size)
        light=pose_point(layers[m["light"]],values[m["light"]],[50,50],size)
        angle=math.radians(m["start_angle"]+v["rotation"]);radius=m["radius"]*min(size)/100
        target=(center[0]+radius*math.cos(angle),center[1]+radius*math.sin(angle))
        v["rotation"]=m.get("fixed_angle",math.degrees(math.atan2(light[1]-target[1],light[0]-target[0]))-180)
        actual=pose_point(body,v,[50,50],size)
        v["x"]+=(target[0]-actual[0])*100/W;v["y"]+=(target[1]-actual[1])*100/H
    connectors=[{"kind":c["kind"],"points":[pose_point(layers[p["layer"]],values[p["layer"]],p["anchor"],size) for p in c["points"]]} for c in g.get("connectors",[])]
    for m in g.get("models",[]):
        if m["kind"]=="orbit" and scene.get("style") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            c=pose_point(layers[m["center"]],values[m["center"]],[50,50],size)
            r=m["radius"]*min(size)/100
            connectors.append({"kind":"orbit","points":[[c[0]+r*math.cos(i*math.tau/96),c[1]+r*math.sin(i*math.tau/96)] for i in range(97)]})
        if m["kind"]=="chain":
            a,b=m["driver"],m["follower"]
            connectors.append({"kind":"chain","points":chain_points(layers[a],layers[b],values[a],values[b],size),
                "phase":values[a]["rotation"]*math.pi/180*_chain_radius(layers[a],size)})
    result={"values":values,"connectors":connectors,"progress":t}
    if scene.get("style") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from behavior_validation import track_values
        result["parts"]=track_values(scene,t,schedule)
    if scene.get("style") in ("flat_v2_3_8","flat_v2_3_9"):
        result["attachments"]=[a for a in scene.get("direction_v238",{}).get("attachments",[]) if schedule[a["event"]][0]<=t]
    if "execution_v241" in scene:
        from execution_v241 import active_attachments
        result["attachments"]=active_attachments(scene,t,schedule)
    if scene.get("style")=="flat_v2_3_9":
        result["routes"]=[]
        for track in scene.get("behaviors",[]):
            if track["kind"]=="route":
                a,b=schedule[track["event"]]
                result["routes"].append({"part":track["subject"],"nodes":track["parameters"]["nodes"],
                                         "u":max(0,min(1,(t-a)/(b-a)))})
    return result

def subject_bounds(scene,t,schedule):
    size=stage_size(scene["aspect"]); W,H=size
    values=evaluate(scene,t,schedule)["values"]; cam=sample(scene["camera"],t)
    camera={"box":[0,0,100,100]}
    result={}
    for l in scene["layers"]:
        if l["id"] not in scene["graph"]["entities"] or values[l["id"]]["opacity"]<.05:continue
        points=[pose_point(l,values[l["id"]],p,size,outer=True) for p in ([0,0],[0,100],[100,0],[100,100])]
        pts=[pose_point(camera,cam,[x*100/W,y*100/H],size) for x,y in points]
        result[l["id"]]=[min(x for x,y in pts)/W,min(y for x,y in pts)/H,max(x for x,y in pts)/W,max(y for x,y in pts)/H]
    return result
