"""Opt-in director execution contracts. No NLP, taste inference or auto-approval.

Independent semantic authoring precedes scene authoring. The compiler enforces
declared coverage, binds real parts and measures observable outcomes. Qualitative
recognition and factual/visual entailment still require independent review.
"""
import copy
import math
from episode_schema import digest
from visual_intent import tokens

VERSION = "2.4.1"
KINDS = {"presence","recognition","movement","destination","contact","attachment",
         "ground","transformation","comparison","cause_effect","environment","acting","payoff"}
QUALITATIVE = {"recognition","transformation","comparison","cause_effect","environment","acting","payoff"}
SHOT_MAP = {"wide":"establishing","medium":"character","close":"closeup","macro":"closeup",
            "overhead":"establishing","cutaway":"cutaway","comparison":"comparison",
            "pov":"character","diagram":"mechanism","reveal":"reveal"}
VIEWS = set(SHOT_MAP)

def exact(value, keys, label):
    if not isinstance(value, dict) or set(value) != set(keys.split()):
        raise ValueError(label + " requires " + keys)

def description(value):
    if not isinstance(value,str) or len(tokens(value)) < 3:
        raise ValueError("Concrete visual description required")
    return value

def num(v, lo, hi):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError("Out-of-range execution parameter")
    return v

def script_lock(ep):
    return digest([(b["id"],b["text"],b["claim_ids"]) for b in ep["beats"]])

def verify_meaning(ep, analysis, meaning):
    exact(meaning,"version script_sha256 reviewer beats","Independent execution meaning")
    if meaning["version"]!=VERSION or meaning["script_sha256"]!=script_lock(ep):
        raise ValueError("Stale independent execution meaning")
    if not isinstance(meaning["reviewer"],str) or not meaning["reviewer"].strip():
        raise ValueError("Independent semantic reviewer required")
    if set(meaning["beats"])!={b["id"] for b in ep["beats"]}:
        raise ValueError("Independent meaning must cover every beat")
    for b in ep["beats"]:
        bid=b["id"]; rows=meaning["beats"][bid]
        base={r["id"]:r for r in analysis["beats"][bid]["obligations"]}
        if not isinstance(rows,list) or not rows: raise ValueError("Missing visual requirements")
        ids=set(); covered={k:set() for k in base}; words={k:set() for k in base}; kinds={k:set() for k in base}
        for r in rows:
            exact(r,"id obligation kind entities performer target phrase outcome critical representation","Meaning requirement")
            if not isinstance(r["id"],str) or not r["id"] or r["id"] in ids or r["obligation"] not in base or r["kind"] not in KINDS:
                raise ValueError("Unknown/duplicate visual requirement")
            ids.add(r["id"])
            es=r["entities"]
            if not isinstance(es,list) or not es or len(es)!=len(set(es)) or not set(es)<=set(base[r["obligation"]]["entities"]):
                raise ValueError("Requirements must map independent entities")
            if r["performer"] not in es or r["target"] not in ["",*es]:
                raise ValueError("Explicit performer/target must bind semantic entities")
            if r["kind"] in {"destination","contact","attachment","ground","cause_effect","comparison"} and (not r["target"] or r["performer"]==r["target"]):
                raise ValueError("Relationship requires distinct target")
            phrase=tokens(r["phrase"]); source=tokens(base[r["obligation"]]["phrase"])
            if not phrase or not any(source[i:i+len(phrase)]==phrase for i in range(len(source))):
                raise ValueError("Requirement phrase absent from locked obligation")
            for i in range(len(source)):
                if source[i:i+len(phrase)]==phrase:words[r["obligation"]].update(range(i,i+len(phrase)))
            kinds[r["obligation"]].add(r["kind"])
            description(r["outcome"])
            if type(r["critical"]) is not bool or r["representation"] not in {"literal","diagram","analogy","implicit"}:
                raise ValueError("Invalid requirement criticality/representation")
            if r["critical"] and r["representation"]=="implicit":
                raise ValueError("Critical meaning cannot remain implicit")
            covered[r["obligation"]].update(es)
        if any(covered[k]!=set(v["entities"]) for k,v in base.items()):
            raise ValueError("Missing independently narrated entity coverage")
        for k,v in base.items():
            if words[k]!=set(range(len(tokens(v["phrase"])))):raise ValueError("Uncovered locked clause words")
            if v["kind"]=="action" and not kinds[k]&{"movement","destination","contact","attachment","transformation","acting","cause_effect"}:raise ValueError("Action obligation needs an observable action")
    return True

def attach_intervals(scene, schedule):
    """Intervals are word-event edges, or scene boundaries; no frame-history state."""
    doc=scene.get("execution_v241")
    if not doc:
        return [(a,schedule[a["event"]][0],1) for a in scene.get("direction_v238",{}).get("attachments",[])]
    def edge(v):
        if v=="start":return 0
        if v=="end":return 1
        event,side=v.split(":")
        return schedule[event][0 if side=="start" else 1]
    rows=[]
    for a in doc["attachments"]:
        lo,hi=edge(a["from"]),edge(a["until"])
        if hi<=lo:raise ValueError("Attachment interval is empty/reversed")
        rows.append((a,lo,hi))
    for i,(a,lo,hi) in enumerate(rows):
        if any(a["child"]==b["child"] and min(hi,z)>max(lo,x)+1e-8 for b,x,z in rows[:i]):
            raise ValueError("Overlapping attachment parents")
    return rows

def active_attachments(scene,t,schedule):
    rows=attach_intervals(scene,schedule)
    return [a for a,lo,hi in rows if lo<=t and (t<hi or hi==1 and t==1)]

def verify_scene(beat, row, requirements, director):
    from visual_contract import parts
    from cinematic import keyframes
    s=beat["scene"]; available=parts(s); entities=s["entity_parts"]
    exact(row,"viewpoint camera transition mappings attachments style grounding travel","Execution shot")
    if row["viewpoint"]!=director["viewpoint"] or row["viewpoint"] not in VIEWS:
        raise ValueError("Execution viewpoint differs from director")
    if row["camera"]!=s["camera"] or row["transition"]!=s["transition"] or s["shot"]!=SHOT_MAP[row["viewpoint"]]:
        raise ValueError("Director execution camera/shot/transition mismatch")
    keyframes(row["camera"])
    if row["transition"] not in {"cut","fade"}:raise ValueError("Unsupported transition")
    exact(row["style"],"palette contrast depth context","Execution style")
    if not isinstance(row["style"]["palette"],list) or not 4<=len(set(row["style"]["palette"]))<=8:
        raise ValueError("Require four to eight distinct palette colors")
    import re
    if any(not re.fullmatch(r"#[0-9a-fA-F]{6}",x) for x in row["style"]["palette"]):raise ValueError("Invalid palette")
    for k in ("contrast","depth","context"):description(row["style"][k])
    req={r["id"]:r for r in requirements}
    if set(row["mappings"])!=set(req):raise ValueError("Every independent visual requirement must map")
    events={e["id"] for e in s["graph"]["events"]}
    for rid,m in row["mappings"].items():
        r=req[rid];exact(m,"parts event evidence tolerance direction minimum","Visual mapping")
        if set(m["parts"])!=set(r["entities"]):raise ValueError("Mapping misses independent entity")
        for e,refs in m["parts"].items():
            if not isinstance(refs,list) or not refs or len(refs)!=len(set(refs)) or any(p not in available or p.split(":")[0]!=entities[e].split(":")[0] for p in refs):
                raise ValueError("Visual mapping requires actual entity geometry")
        if r["kind"]=="recognition" and len(set(m["parts"][r["performer"]]))<2:
            raise ValueError("Recognition requires separate identifying features")
        if m["event"] not in ["",*events]:raise ValueError("Unknown requirement event")
        obligation=next(o for o in s["direction_v239"]["analysis"]["obligations"] if o["id"]==r["obligation"])
        if m["event"] and not any(t["clause"]==obligation["clause"] and t["event"]==m["event"] for t in s["behaviors"]):raise ValueError("Mapped action is not bound to its locked clause")
        if r["kind"] in {"movement","destination","transformation","acting","cause_effect"} and not m["event"]:
            raise ValueError("Observable action requires a timed event")
        if m["direction"] not in {"any","left","right","up","down"}:raise ValueError("Invalid direction")
        num(m["minimum"],0,1);num(m["tolerance"],.001,.05);description(m["evidence"])
        if r["kind"] in {"movement","destination"} and m["minimum"]<.02:raise ValueError("Travel must exceed two percent of short dimension")
    for a in row["attachments"]:
        exact(a,"child parent child_anchor parent_anchor from until tolerance","Stateful attachment")
        if a["child"] not in available or a["parent"] not in available or a["child"].split(":")[0]==a["parent"].split(":")[0]:
            raise ValueError("Attachment requires distinct actual parts")
        if available[a["child"]].tag.split("}")[-1]!="g":raise ValueError("Attachment child requires SVG group")
        for k in ("from","until"):
            if a[k] not in {"start","end"} and a[k] not in {f"{e}:{edge}" for e in events for edge in ("start","end")}:
                raise ValueError("Attachment requires explicit event boundary")
        for k in ("child_anchor","parent_anchor"):
            if not isinstance(a[k],list) or len(a[k])!=2:raise ValueError("Invalid anchor")
            for v in a[k]:num(v,-10000,10000)
        num(a["tolerance"],.001,.03)
        parent_layer=next(l for l in s["layers"] if l["id"]==a["parent"].split(":")[0])
        if parent_layer.get("character_identity"):
            p=available[a["parent"]]
            if a["parent"].split(":")[1] not in {"left_hand","right_hand"} or p.tag.split("}")[-1]!="ellipse" or a["parent_anchor"]!=[float(p.get("cx")),float(p.get("cy"))]:
                raise ValueError("Attachment must use actual hand anchor")
    if {a["child"] for a in row["attachments"]} & {a["parent"] for a in row["attachments"]}:
        raise ValueError("Chained attachment unsupported")
    legacy={a["child"] for a in s["direction_v238"]["attachments"]}
    if not legacy<={a["child"] for a in row["attachments"]}:raise ValueError("Every legacy attachment needs explicit lifecycle")
    for a in row["grounding"]:
        exact(a,"actor support from until tolerance","Grounding interval")
        if not any(l["id"]==a["actor"] and l.get("character_identity") for l in s["layers"]) or a["support"] not in available:
            raise ValueError("Grounding requires actual actor and support")
        if a["actor"]==a["support"].split(":")[0]:raise ValueError("Actor cannot support itself")
        num(a["from"],0,1);num(a["until"],0,1);num(a["tolerance"],.001,.02)
        if a["from"]>=a["until"]:raise ValueError("Invalid grounding interval")
    for i,a in enumerate(row["grounding"]):
        if any(a["actor"]==b["actor"] and min(a["until"],b["until"])>max(a["from"],b["from"]) for b in row["grounding"][:i]):raise ValueError("Overlapping actor grounding intervals")
    grounded={p.split(":")[0] for p in s["editorial_shot"]["grounded"]}
    if not grounded<={a["actor"] for a in row["grounding"]}:raise ValueError("Every grounded actor requires sole contact evidence")
    for a in row["travel"]:
        exact(a,"actor event waypoints","Actor travel")
        if a["event"] not in events or not any(l["id"]==a["actor"] and l.get("character_identity") for l in s["layers"]):
            raise ValueError("Travel requires timed actor")
        if not isinstance(a["waypoints"],list) or len(a["waypoints"])<2:raise ValueError("Travel needs start and destination")
        for p in a["waypoints"]:
            if not isinstance(p,list) or len(p)!=2:raise ValueError("Travel waypoints are normalized layer translation pairs")
            for x in p:num(x,-100,100)
        if math.dist(a["waypoints"][0],a["waypoints"][-1])<2:raise ValueError("Travel cannot walk in place")
        if not any(r["kind"]=="destination" and row["mappings"][r["id"]]["event"]==a["event"] and row["mappings"][r["id"]]["parts"][r["performer"]][0]==a["actor"]+":torso" for r in requirements):
            raise ValueError("Actor travel must bind destination obligation")
    if len({a["actor"] for a in row["travel"]})!=len(row["travel"]):raise ValueError("One travel path per actor per beat")

def verify_compiled(ep):
    marker=ep["director_v241"]
    exact(marker,"meaning execution sha256","V2.4.1 marker")
    if marker["sha256"]!=digest([marker["meaning"],marker["execution"]]):raise ValueError("Stale execution contract")
    if ep.get("visual_standard")!="flat_v2_3_9" or "director_v24" not in ep:
        raise ValueError("V2.4.1 requires V2.4 director and connected renderer")
    e=marker["execution"]; m=marker["meaning"]
    exact(e,"version meaning_sha256 author beats","Execution document")
    if e["version"]!=VERSION or e["meaning_sha256"]!=digest(m) or not isinstance(e["author"],str) or not e["author"].strip() or e["author"].strip().casefold()==m["reviewer"].strip().casefold():
        raise ValueError("Execution must bind separately authored meaning")
    analysis={"beats":{b["id"]:b["scene"]["direction_v239"]["analysis"] for b in ep["beats"]}}
    verify_meaning(ep,analysis,m)
    if set(e["beats"])!={b["id"] for b in ep["beats"]}:raise ValueError("Missing execution beat")
    for b in ep["beats"]:
        bid=b["id"];s=b["scene"];row=e["beats"][bid]
        if s.get("execution_v241")!=row or s.get("meaning_v241")!=m["beats"][bid]:raise ValueError("Compiled execution differs from locked plan")
        plan=ep["director_v24"]["plan"]
        chosen=next(c for c in plan["candidates"] if c["id"]==plan["selected"])
        if row["style"]["palette"]!=chosen["style"]["palette"]:raise ValueError("Execution palette differs from selected art direction")
        verify_scene(b,row,m["beats"][bid],plan["shots"][bid])
    return True

def compile_project(spec,analysis,director,meaning,execution):
    from director_v24 import compile_project as compile24
    spec=copy.deepcopy(spec);verify_meaning(spec["episode"],analysis,meaning)
    if execution.get("meaning_sha256")!=digest(meaning):raise ValueError("Stale meaning lock")
    spec["episode"]["director_v241"]={"meaning":copy.deepcopy(meaning),"execution":copy.deepcopy(execution),"sha256":digest([meaning,execution])}
    for b in spec["episode"]["beats"]:
        bid=b["id"];r=execution["beats"][bid];s=spec["shots"][bid]["scene"]
        s.update(camera=copy.deepcopy(r["camera"]),shot=SHOT_MAP[r["viewpoint"]],transition=r["transition"],
                 execution_v241=copy.deepcopy(r),meaning_v241=copy.deepcopy(meaning["beats"][bid]))
    return compile24(spec,analysis,director)

def rendered_issues(beat,data,schedule):
    """Measured evidence only; recognition/acting/etc additionally need review."""
    s=beat["scene"]
    if "execution_v241" not in s:return []
    row=s["execution_v241"];samples=data["samples"];short=min(data["width"],data["height"]);issues=[]
    def visible(p):return p.get("visible") is True and p.get("paint_hits",0)>0
    def mid(p):a,b,c,d=p["neutral"];return ((a+c)/2,(b+d)/2)
    def gap(a,b):
        x,y,X,Y=a["neutral"];p,q,P,Q=b["neutral"]
        return math.hypot(max(0,x-P,p-X),max(0,y-Q,q-Y))
    def anchor(p,xy):
        a,b,c,d,e,f=p["matrix"];x,y=xy;return (a*x+c*y+e,b*x+d*y+f)
    for r in s["meaning_v241"]:
        m=row["mappings"][r["id"]]; lo,hi=schedule[m["event"]] if m["event"] else (0,1)
        seq=[x for x in samples if lo-1e-8<=x["progress"]<=hi+1e-8]
        label=r["id"]+": "
        if not seq:issues.append(label+"missing event samples");continue
        refs=[p for p in m["parts"][r["performer"]]]
        target=m["parts"].get(r["target"],[])
        try:
            if r["representation"]!="implicit":
                for ref in {p for v in m["parts"].values() for p in v}:
                    if not any(visible(x["parts"].get(ref,{})) for x in seq):
                        issues.append(label+"required feature has no visible paint "+ref)
            kind=r["kind"]
            if kind in {"movement","destination"}:
                a,z=(mid(seq[i]["parts"][refs[0]]) for i in (0,-1));delta=(z[0]-a[0],z[1]-a[1])
                distance=math.hypot(*delta);d={"right":delta[0],"left":-delta[0],"down":delta[1],"up":-delta[1],"any":distance}[m["direction"]]
                if d<m["minimum"]*short:issues.append(label+"intended world travel missing")
                if kind=="destination" and gap(seq[-1]["parts"][refs[0]],seq[-1]["parts"][target[0]])>m["tolerance"]*short:
                    issues.append(label+"destination not reached")
            elif kind=="contact":
                if not any(gap(x["parts"][refs[0]],x["parts"][target[0]])<=m["tolerance"]*short and visible(x["parts"][refs[0]]) and visible(x["parts"][target[0]]) for x in seq):
                    issues.append(label+"contact not demonstrated")
            elif kind=="attachment":
                if not any(a["child"] in refs and a["parent"] in target for a in row["attachments"]):issues.append(label+"no matching attachment lifecycle")
            elif kind=="ground":
                if not any(a["actor"]==refs[0].split(":")[0] and a["support"] in target for a in row["grounding"]):issues.append(label+"no matching grounding interval")
        except (KeyError,IndexError,TypeError,ValueError):issues.append(label+"incomplete rendered geometry")
    for a,lo,hi in attach_intervals(s,schedule):
        seq=[x for x in samples if lo<=x["progress"] and (x["progress"]<hi or hi==1 and x["progress"]==1)]
        if len(seq)<2:issues.append("Attachment lacks lifecycle samples");continue
        for x in seq:
            try:
                child,parent=(x["parts"][a[k]] for k in ("child","parent"))
                if not all(visible(p) for p in (child,parent)) or math.dist(anchor(child,a["child_anchor"]),anchor(parent,a["parent_anchor"]))>a["tolerance"]*short:
                    issues.append(a["child"]+": attachment lifecycle contact/paint lost");break
            except (KeyError,TypeError,ValueError):issues.append(a["child"]+": missing attachment geometry");break
        # Require the authored release pose to meet the last held position. No
        # implicit teleport: actual arbitrary-seek boundary samples must agree.
        if hi<1:
            before=min(samples,key=lambda x:abs(x["progress"]-(hi-1e-6)))
            after=min(samples,key=lambda x:abs(x["progress"]-hi))
            if abs(before["progress"]-(hi-1e-6))>1e-8 or abs(after["progress"]-hi)>1e-8:
                issues.append(a["child"]+": missing release boundary evidence")
            else:
                try:
                    if math.dist(anchor(before["parts"][a["child"]],a["child_anchor"]),anchor(after["parts"][a["child"]],a["child_anchor"]))>a["tolerance"]*short:
                        issues.append(a["child"]+": release/transfer discontinuity")
                except (KeyError,TypeError,ValueError):issues.append(a["child"]+": incomplete release geometry")
    for a in row["grounding"]:
        seq=[x for x in samples if a["from"]<=x["progress"]<=a["until"]]
        if not seq:issues.append(a["actor"]+": missing ground samples")
        for x in seq:
            p=x["parts"];floor=p.get(a["support"],{}); feet=[p.get(a["actor"]+":"+side+"_shin",{}) for side in ("left","right")]
            if not visible(floor) or not all("sole" in f for f in feet):
                issues.append(a["actor"]+": missing visible foot/support");break
            X,Y,Z,_=floor["neutral"];tol=a["tolerance"]*short
            if not any(X-tol<=f["sole"][0]<=Z+tol and abs(f["sole"][1]-Y)<=tol for f in feet) or any(f["sole"][1]>Y+tol for f in feet):
                issues.append(a["actor"]+": actual sole not grounded on support");break
    # Generate a real visual size check rather than trusting 'close' in metadata.
    if row["viewpoint"] in {"close","macro"}:
        from part_quality import focal_geometry
        sizes=[focal_geometry(s,x,s["editorial_shot"]["focal"]) or {} for x in samples]
        if not any(visible(p) and max(p["box"][2]-p["box"][0],p["box"][3]-p["box"][1])>=short*(.55 if row["viewpoint"]=="macro" else .35) for p in sizes):
            issues.append("Declared close/macro framing not visible")
    return sorted(set(issues))
