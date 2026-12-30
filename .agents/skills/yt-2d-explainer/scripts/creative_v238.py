"""Semantic obligations and rendered evidence for V2.3.8.
Lexical candidates are conservative guardrails, never a substitute for a
reviewer who understands the narration and watches the actual output.
"""
import math
import re
from episode_schema import digest
from visual_contract import parts
from visual_intent import tokens, quote
from creative_v237 import description

STANDARD="flat_v2_3_8"
# Deliberately narrow patterns: independent reviewers cover paraphrases.
CUES={
    "equal_rotation":r"\b(?:same|equal|identical)\s+(?:angular\s+(?:speed|rate)|rotation(?:al)?\s*(?:speed|rate)?)\b|\b(?:rotat\w*|spin\w*)\s+at\s+(?:the\s+)?(?:same|equal)\s+(?:speed|rate)\b",
    "unequal_rotation":r"\b(?:rotat\w*|spin\w*)\s+(?:faster|slower)\b",
    "up":r"\b(?:lift|lifts|lifting|raises|raising|rises|rising)\b",
    "down":r"\b(?:descend\w*|sink\w*|settle\w*|lowering)\b",
    "conceal":r"\b(?:vanish\w*|disappear\w*|fade\s+(?:out|away)|fades?\s+quickly)\b",
    "scrub":r"\b(?:scrub\w*|drag\w*)\b",
}
RELATIONS={"equal_rotation","unequal_rotation","up","down","conceal","scrub","contact","separation","ground","containment","equal_travel","unequal_travel"}
def concrete(text,label):
    value=description(text,label)
    if re.search(r"\b(?:visible update|visible movement|standard box state|initial state|updated state)\b",value) and not re.search(r"\b(?:from|toward|into|against|above|below|through)\b",value):
        raise ValueError(label+": generic state is not observable visual information")
    return value

def validate_scene(beat):
    s=beat["scene"]; doc=s.get("direction_v238")
    if not isinstance(doc,dict) or set(doc)!={"clauses","shot","art","attachments"} or digest(doc)!=s.get("direction_v238_sha256"):raise ValueError("Missing/stale V2.3.8 direction")
    semantic=s["semantic_plan"]; clauses={c["id"]:c for c in semantic["clauses"]}; avail=parts(s)
    if set(doc["clauses"])!=set(clauses):raise ValueError("Every clause needs a semantic obligation")
    shot=doc["shot"]
    if set(shot)!={"viewer_before","viewer_after","camera_reason","stage","reuse"} or shot["stage"] not in {"hook","setup","progression","reveal","payoff","recap","transition"}:raise ValueError("Invalid shot progression")
    for k in ("viewer_before","viewer_after","camera_reason"):concrete(shot[k],k)
    if shot["stage"]!="transition" and tokens(shot["viewer_before"])==tokens(shot["viewer_after"]):raise ValueError("Shot must communicate new information")
    if not isinstance(shot["reuse"],str):raise ValueError("Invalid reuse explanation")
    art=doc["art"]
    if set(art)!=set(semantic["entities"]):raise ValueError("Art direction must account for each semantic entity")
    for key,a in art.items():
        if set(a)!={"identity","role","reference_reason","features"} or a["role"] not in {"subject","context","reference"}:raise ValueError("Invalid semantic art role")
        if not isinstance(a["identity"],str) or not a["identity"].strip() or tokens(a["identity"])!=tokens(semantic["entities"][key]):raise ValueError("Art identity differs from narrated entity")
        if not isinstance(a["features"],list) or not a["features"] or any(not isinstance(x,str) or not x.strip() for x in a["features"]):raise ValueError("Declare recognizable features")
        if a["role"]=="reference":concrete(a["reference_reason"],"Physical reference reason")
        elif a["reference_reason"]!="":raise ValueError("Reference reason reserved for support/reference")
    tracks={t["clause"]:t for t in s["behaviors"]}
    for cid,c in clauses.items():
        row=doc["clauses"][cid]
        if set(row)!={"cue","representation_reason","constraints","critical"} or type(row["critical"]) is not bool or not isinstance(row["constraints"],list):raise ValueError("Invalid obligation")
        quote(c["phrase"],row["cue"])
        intent=s["action_intent"]["clauses"][cid]; t=tracks.get(cid)
        if t and tokens(row["cue"])!=tokens(intent["trigger"]):raise ValueError("Obligation cue must equal actual event trigger")
        if intent["representation"]!="literal":concrete(row["representation_reason"],"Abstraction rationale")
        elif row["representation_reason"]:raise ValueError("Literal representation cannot claim abstraction")
        if t and art[c["subject"]]["role"]!="subject":raise ValueError("Action must target narrated subject, not reference")
        for field in ("initial","result"):concrete(c[field],field)
        # Generic full-object tracks cannot represent a part action by relabeling
        # a support pin; the actual subject/reference must bind visible parts.
        required={kind for kind,p in CUES.items() if re.search(p,c["phrase"],re.I)}
        found=set()
        for q in row["constraints"]:
            if not isinstance(q,dict) or set(q)!={"kind","a","b","tolerance"} or q["kind"] not in RELATIONS:raise ValueError("Invalid semantic constraint")
            kind=q["kind"];found.add(kind)
            if q["a"] not in c["entities"] or q["b"] not in c["entities"] or q["a"]==q["b"]:raise ValueError("Constraint requires distinct clause entities")
            if type(q["tolerance"]) not in (float,int) or not .001<=q["tolerance"]<=.05:raise ValueError("Invalid semantic tolerance")
            if t and kind in ("up","down","conceal","scrub") and q["a"]!=c["subject"]:raise ValueError("Constraint must bind acting subject")
            if kind in ("equal_rotation","unequal_rotation","equal_travel","unequal_travel") and any(art[x]["role"]=="reference" for x in (q["a"],q["b"])):raise ValueError("Comparison needs two actual compared subjects")
            if kind=="conceal" and (not t or t["kind"]!="conceal"):raise ValueError("Disappearance requires conceal")
            if kind in ("up","down") and t and t["kind"] in ("translate","settle") and (t["parameters"]["dy"]>=0 if kind=="up" else t["parameters"]["dy"]<=0):raise ValueError("Motion contradicts narrated direction")
            if kind=="scrub" and (not t or t["kind"] not in ("translate","deform","model")):raise ValueError("Scrubbing requires movement/contact, not unrelated rotation")
        if required-found:raise ValueError(cid+": missing measurable semantic constraint "+",".join(sorted(required-found)))
        if required and not row["critical"]:raise ValueError("Narrated physical comparison/action is critical")
    validate_attachments(s,avail)
    return doc

def validate_attachments(s,available=None):
    available=available or parts(s)
    seen=set();drivers=set(); tracks={t["subject"] for t in s.get("behaviors",[])}
    for obj in s["direction_v238"]["attachments"]:
        if set(obj)!={"child","parent","child_anchor","parent_anchor","event","tolerance"}:raise ValueError("Invalid attachment")
        a,b=obj["child"],obj["parent"]
        if a in seen or any(x.split(":")[0]==a.split(":")[0] for x in tracks) or a==b or a not in available or b not in available:raise ValueError("Invalid attachment parts")
        if a.split(":")[0]==b.split(":")[0] or available[a].tag.split("}")[-1]!="g":raise ValueError("Attachment needs separate SVG group")
        if a not in s["entity_parts"].values():raise ValueError("Attachment child must be semantic entity")
        # Attach only to actor hand or other independently tagged moving part.
        if obj["event"] not in {e["id"] for e in s["graph"]["events"]}:raise ValueError("Attachment requires valid event")
        for key in ("child_anchor","parent_anchor"):
            v=obj[key]
            if not isinstance(v,list) or len(v)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>10000 for x in v):raise ValueError("Invalid attachment anchor")
        if type(obj["tolerance"]) not in (int,float) or not .001<=obj["tolerance"]<=.03:raise ValueError("Invalid attachment tolerance")
        seen.add(a);drivers.add(b)
    if seen&drivers:raise ValueError("Chained attachments not supported")

def rendered_issues(b,data,schedule):
    s=b["scene"];doc=s["direction_v238"]; bindings=s["entity_parts"];tracks={t["clause"]:t for t in s["behaviors"]}
    short=min(data["width"],data["height"]); issues=[]
    def center(p):
        x,y,X,Y=p["neutral"];return ((x+X)/2,(y+Y)/2)
    def angle(p):return math.atan2(p["matrix"][1],p["matrix"][0])
    def gap(a,b):
        A,B=a["neutral"],b["neutral"];return math.hypot(max(0,A[0]-B[2],B[0]-A[2]),max(0,A[1]-B[3],B[1]-A[3]))
    def point(d,p):
        a,b,c,e,f,g=d["matrix"];x,y=p;return (a*x+c*y+f,b*x+e*y+g)
    for cid,row in doc["clauses"].items():
        start,end=schedule[tracks[cid]["event"]] if cid in tracks else (0,1)
        seq=[x for x in data["samples"] if start-1e-8<=x["progress"]<=end+1e-8]
        for q in row["constraints"]:
            kind=q["kind"];tol=q["tolerance"]
            try:
                if len(seq)<2:raise ValueError("Missing action interval geometry")
                a,z=([x["parts"][bindings[q[k]]] for x in seq] for k in ("a","b"))
                if kind!="conceal" and not all(p["visible"] for p in a+z):raise ValueError("Invisible semantic constraint subject")
                if kind in ("equal_rotation","unequal_rotation"):
                    # Accumulate shortest incremental angles, rather than subtracting
                    # endpoints (which aliases entire revolutions).
                    def sweep(ps):return sum(abs(math.remainder(angle(y)-angle(x),math.tau)) for x,y in zip(ps,ps[1:]))
                    v,w=sweep(a),sweep(z)
                    if max(v,w)<.08 or (kind=="equal_rotation" and (min(v,w)<.08 or abs(v-w)>tol*max(v,w))) or (kind=="unequal_rotation" and abs(v-w)<=tol*max(v,w)):raise ValueError("Rendered angular relationship contradicts narration")
                elif kind in ("equal_travel","unequal_travel"):
                    v,w=(sum(math.dist(center(x),center(y)) for x,y in zip(ps,ps[1:])) for ps in (a,z))
                    if max(v,w)<short*.01 or (kind=="equal_travel" and (min(v,w)<short*.01 or abs(v-w)>tol*max(v,w))) or (kind=="unequal_travel" and abs(v-w)<=tol*max(v,w)):raise ValueError("Rendered travel relationship contradicts narration")
                elif kind in ("up","down"):
                    delta=(center(a[-1])[1]-center(z[-1])[1])-(center(a[0])[1]-center(z[0])[1])
                    if (delta if kind=="down" else -delta)<tol*short:raise ValueError("Rendered direction contradicts narration")
                elif kind=="conceal" and (not a[0]["visible"] or a[-1]["visible"]):raise ValueError("Rendered subject fails disappearance")
                elif kind in ("contact","scrub","ground") and any(gap(p,q)>tol*short for p,q in zip(a,z)):raise ValueError("Rendered contact lost")
                elif kind=="separation" and gap(a[-1],z[-1])<tol*short:raise ValueError("Rendered separation missing")
                elif kind=="containment":
                    for p,q in zip(a,z):
                        A,B=p["neutral"],q["neutral"]
                        if A[0]<B[0]-tol*short or A[1]<B[1]-tol*short or A[2]>B[2]+tol*short or A[3]>B[3]+tol*short:raise ValueError("Rendered containment lost")
            except (KeyError,ValueError,IndexError,TypeError) as exc:issues.append(cid+": "+str(exc))
    for a in ([] if "execution_v241" in s else doc["attachments"]):
        start,_=schedule[a["event"]]
        seq=[x for x in data["samples"] if start-1e-8<=x["progress"]<=1]
        if len(seq)<2:issues.append("Missing attachment samples");continue
        for sample in seq:
            c,p=(sample["parts"][a[k]] for k in ("child","parent"))
            anchors=[point(c,a["child_anchor"]),point(p,a["parent_anchor"])]
            margin=short*a["tolerance"]
            def in_bounds(part,xy):
                x,y,X,Y=part["neutral"];return x-margin<=xy[0]<=X+margin and y-margin<=xy[1]<=Y+margin
            if not c["visible"] or not p["visible"] or not all(in_bounds(part,xy) for part,xy in zip((c,p),anchors)) or math.dist(*anchors)>margin:
                issues.append(a["child"]+": rendered attachment lost");break
    focal=s["editorial_shot"]["focal"]
    from part_quality import focal_geometry
    visible=[focal_geometry(s,x,focal) or {} for x in data["samples"]]
    if not any(p.get("visible") and p.get("paint_hits",0)>0 and max(p["box"][2]-p["box"][0],p["box"][3]-p["box"][1])>=short*.12 for p in visible):
        issues.append("Focal subject lacks legible dominant rendered evidence")
    return issues

def validate_episode(ep):
    for b in ep["beats"]:validate_scene(b)
    if len(ep["beats"])>1:
        if ep["beats"][0]["scene"]["direction_v238"]["shot"]["stage"] not in ("hook","setup"):raise ValueError("First shot must establish premise")
        if ep["beats"][-1]["scene"]["direction_v238"]["shot"]["stage"] not in ("payoff","recap"):raise ValueError("Final shot must resolve premise")
