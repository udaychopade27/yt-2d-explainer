"""Model-independent creative treatment + storyboard compiler for the existing V2.3.9 renderer.
The agent authors the creative ideas; this tool checks provenance and binds them to actual scenes.
It does not simulate taste, human review, or independent approval.
"""
import argparse
import copy
import json
import os
from pathlib import Path
from episode_schema import digest, load, save, validate
from visual_intent import tokens
from creative_v238 import concrete
from authoring_v239 import compile_spec as compile239
from release_manifest import sha

MODES={"literal","analogy","discovery","comparison","character","cutaway","process"}
RUBRIC={"clarity":35,"originality":15,"appeal":20,"feasibility":20,"continuity":10}
FIELDS={"id","mode","premise","hook","payoff","visual_motif","style","risk","score","rationale"}
SHOT={"start","change","end","focal","viewpoint","camera_reason","viewer_before","viewer_after","transition","feature_parts","continuity","acting","detail","hold_reason"}
VIEWS={"wide","medium","close","macro","overhead","cutaway","comparison","pov","diagram","reveal"}
def require(obj,fields,label):
    if not isinstance(obj,dict) or set(obj)!=fields:raise ValueError(label+" fields must match "+", ".join(sorted(fields)))
def textual(value,label):
    if not isinstance(value,str) or not value.strip():raise ValueError(label+" requires description")
    return value
def text_lock(ep):
    return digest([(b["id"],b["text"],b["claim_ids"]) for b in ep["beats"]])
def score(candidate):
    row=candidate["score"]
    require(row,set(RUBRIC),"Candidate score")
    if any(type(v) not in (int,float) or not 0<=v<=10 for v in row.values()):raise ValueError("Candidate scores must be 0..10")
    return sum(row[k]*v for k,v in RUBRIC.items())/100
def verify(plan,ep):
    require(plan,{"version","script_sha256","audience","question","visual_thesis","candidates","selected","selection_reason","shots"},"Director plan")
    if plan["version"]!="2.4" or plan["script_sha256"]!=text_lock(ep):raise ValueError("Director script lock mismatch")
    for k in ("audience","question","visual_thesis","selection_reason"):concrete(plan[k],k)
    cs=plan["candidates"]
    if not isinstance(cs,list) or len(cs)<3:raise ValueError("Explore at least three treatments")
    for c in cs:
        require(c,FIELDS,"Treatment")
        if c["mode"] not in MODES:raise ValueError("Unknown treatment mode")
        for k in FIELDS-{"score","mode","style"}:textual(c[k],k)
        for k in ("premise","hook","payoff","risk","rationale"):concrete(c[k],k)
        style=c["style"];require(style,{"palette","background","depth","contrast","recognition"},"Art direction")
        import re
        if not isinstance(style["palette"],list) or not 4<=len(style["palette"])<=8 or len(set(style["palette"]))!=len(style["palette"]) or any(not re.fullmatch(r"#[0-9A-Fa-f]{6}",v) for v in style["palette"]):raise ValueError("Require 4–8 distinct hex palette roles")
        for k in ("background","depth","contrast","recognition"):concrete(style[k],k)
        score(c)
    if len({c["id"] for c in cs})!=len(cs) or len({c["mode"] for c in cs})<3 or len({tuple(tokens(c["premise"])) for c in cs})!=len(cs) or len({tuple(tokens(c["hook"])) for c in cs})<3:
        raise ValueError("Treatments must be distinct, not recolored copies")
    chosen=next((c for c in cs if c["id"]==plan["selected"]),None)
    if chosen is None:raise ValueError("Select actual treatment")
    if chosen["score"]["clarity"]<8 or chosen["score"]["feasibility"]<8:raise ValueError("Selected concept must be clear and locally feasible")
    if score(chosen)<max(score(c) for c in cs if c["score"]["clarity"]>=8 and c["score"]["feasibility"]>=8):raise ValueError("Selected treatment loses weighted comparison")
    if set(plan["shots"])!={b["id"] for b in ep["beats"]}:raise ValueError("Storyboard must cover every locked beat")
    gains=set()
    for b in ep["beats"]:
        r=plan["shots"][b["id"]];require(r,SHOT,"Shot "+b["id"])
        if r["viewpoint"] not in VIEWS:raise ValueError("Unknown shot viewpoint")
        for k in ("start","change","end","camera_reason","viewer_before","viewer_after","transition","continuity","acting","detail"):
            concrete(r[k],k)
        textual(r["focal"],"focal")
        if not isinstance(r["hold_reason"],str):raise ValueError("Hold rationale must be text")
        if tokens(r["start"])==tokens(r["end"]) or tokens(r["viewer_before"])==tokens(r["viewer_after"]):raise ValueError("Shot must change viewer or visual state")
        gain=tuple(tokens(r["viewer_after"]))
        if gain in gains:raise ValueError("Repetitive viewer information")
        gains.add(gain)
        if not isinstance(r["feature_parts"],dict) or not r["feature_parts"]:raise ValueError("Map visible art features to entities")
    return chosen

def compile_project(spec,analysis,plan):
    spec=copy.deepcopy(spec);ep=spec["episode"];verify(plan,ep)
    for b in ep["beats"]:
        r=spec["shots"][b["id"]];d=plan["shots"][b["id"]];sh=r["shot"]
        # Derive redundant storyboard and direction strings from the selected plan.
        board={k:d[k] for k in ("start","change","end","feature_parts")}
        board.update(focus=d["focal"],reason=d["camera_reason"])
        if "storyboard" in r and r["storyboard"]!=board:raise ValueError("Source storyboard conflicts with locked director plan")
        r["storyboard"]=board
        sh.update(focal=d["focal"],viewer_before=d["viewer_before"],viewer_after=d["viewer_after"],
                  start=d["start"],end=d["end"],gain=d["viewer_after"],transition=d["transition"],
                  continuity=d["continuity"],hold_reason=d["hold_reason"])
        sh["composition"]["framing"]=d["camera_reason"]
        if set(d["feature_parts"])!=set(r["entities"]):raise ValueError("Director art map and source entities differ")
    # Persist the exact plan in the episode so preview hashes and approval evidence bind direction.
    ep["director_v24"]={"plan":copy.deepcopy(plan),"sha256":digest(plan)}
    assignments,compiled=compile239(spec,analysis)
    verify_compiled(compiled)
    return assignments,compiled

def verify_compiled(ep):
    marker=ep.get("director_v24")
    require(marker,{"plan","sha256"},"Director marker")
    if ep.get("visual_standard")!="flat_v2_3_9" or marker["sha256"]!=digest(marker["plan"]):raise ValueError("Stale director plan/profile")
    plan=marker["plan"];verify(plan,ep)
    for beat in ep["beats"]:
        s=beat["scene"];d=plan["shots"][beat["id"]];board=s["direction_v239"]["storyboard"]
        if board!={**{k:d[k] for k in ("start","change","end","feature_parts")},"focus":d["focal"],"reason":d["camera_reason"]}:
            raise ValueError("Compiled shot differs from directed storyboard")
        if s["editorial_shot"]["focal"]!=d["focal"] or s["direction_v238"]["shot"]["viewer_after"]!=d["viewer_after"]:
            raise ValueError("Compiled shot differs from director focal/information")
    return True

def board(ep, output):
    """Low-cost visual storyboard; nominal (not narration-aligned) motion windows.
    Never use these frames as final timing/creative evidence.
    """
    from playwright.sync_api import sync_playwright
    from render_2d import TEMPLATE_HTML,capture_screenshot
    from scene_graph import evaluate
    from PIL import Image,ImageDraw
    import io
    validate(ep);verify_compiled(ep)
    w,h=(270,480) if ep["aspect"]=="9:16" else (480,270)
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    # Render at native coordinates before shrinking, since scene graph pivots use native dimensions.
    W,H=w*4,h*4
    sheets=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(**({"executable_path":os.environ["YT_CHROMIUM_EXECUTABLE"]} if os.getenv("YT_CHROMIUM_EXECUTABLE") else {}))
        page=browser.new_page(viewport={"width":W,"height":H})
        page.goto(TEMPLATE_HTML.with_name("scene_cinematic.html").as_uri())
        for start in range(0,len(ep["beats"]),6):
            block=ep["beats"][start:start+6]
            grid=Image.new("RGB",(3*w,len(block)*(h+24)),"#18212e");draw=ImageDraw.Draw(grid)
            for i,b in enumerate(block):
                s=b["scene"];events=s["graph"]["events"]
                # Preview only: distribute distinct actions in order, score actual voice timing later.
                windows={e["id"]:[j/max(1,len(events)),(j+1)/max(1,len(events))] for j,e in enumerate(events)}
                for j,u in enumerate((0,.5,1)):
                    graph=evaluate(s,u,windows)
                    page.evaluate("([b,g,u])=>window.renderBeat(b,{graph:g,progress:u})",[b,graph,u])
                    with Image.open(io.BytesIO(capture_screenshot(page))) as im:grid.paste(im.convert("RGB").resize((w,h)),(j*w,i*(h+24)+24))
                    draw.text((j*w+4,i*(h+24)+4),b["id"]+"  "+("START","CHANGE","END")[j],fill="white")
            path=output/f"board_{start//6:02d}.png";grid.save(path);sheets.append({"file":path.name,"sha256":sha(path)})
        browser.close()
    save(output/"board_manifest.json",{"episode_sha256":digest(ep),"nominal_timing":True,"creative_approved":False,"sheets":sheets})
    return sheets

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("compile");a.add_argument("spec",type=Path);a.add_argument("--analysis",type=Path,required=True);a.add_argument("--director",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    a=sub.add_parser("board");a.add_argument("episode",type=Path);a.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.cmd=="board":print(board(load(a.episode),a.out));return
    assignments,ep=compile_project(load(a.spec),load(a.analysis),load(a.director))
    a.out.mkdir(parents=True,exist_ok=False);save(a.out/"flat_assignments.json",assignments);save(a.out/"episode.json",ep)
    print("Directed draft compiled; independent storyboard/playback review pending.")
if __name__=="__main__":main()
