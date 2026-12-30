"""Fast regression gates: director, provenance, evidence, and rendered invariants."""
import copy, os, tempfile, unittest, zipfile
from pathlib import Path
from test_flat_v239 import source
from test_flat_v238 import one
from episode_schema import digest, validate
from director_v24 import compile_project, verify, board, text_lock
from fasttrack_v24 import pack, reusable, stamp
from creative_v239 import validate_scene
from authoring_v239 import compile_spec
from words import retry_line

def fixture(aspect="9:16"):
    spec,analysis=source(aspect);r=one(spec);sh=r["shot"];b=r.pop("storyboard")
    style={"palette":["#101820","#FEE715","#F4F4F4","#44AABB"],"background":"Dark plain field isolates the object","depth":"Vessel behind particle and subtle base shadow","contrast":"Bright particle contrasts against muted vessel","recognition":"Transparent walls reveal the solid base"}
    cs=[]
    for i, (mode,premise,hook) in enumerate([
        ("literal","Show one particle falling inside a transparent vessel","Suspend a bright particle above the base"),
        ("analogy","Show a bead descending inside a narrow glass tube","Hold bead above a clearly visible floor"),
        ("comparison","Compare a supported particle with an unsupported particle","Display two contrasting particle positions")]):
        cs.append(dict(id=str(i),mode=mode,premise=premise,hook=hook,payoff="Show the resting particle against the base",visual_motif="Bright particle and solid base",style=style,risk="Avoid exaggerated or misleading spatial relationships",score=dict(clarity=9,originality=9-i,appeal=9,feasibility=9,continuity=9),rationale="The visible geometry supports the narrated particle motion"))
    bid=spec["episode"]["beats"][0]["id"]
    p=dict(version="2.4",script_sha256=text_lock(spec["episode"]),audience="Curious students learning basic particle motion",question="What happens when the particle settles?",visual_thesis="A transparent vessel exposes the particle trajectory",candidates=cs,selected="0",selection_reason="Literal motion is clearest for the narrated process",shots={bid:dict(start=b["start"],change=b["change"],end=b["end"],focal=b["focus"],viewpoint="close",camera_reason=b["reason"],viewer_before=sh["viewer_before"],viewer_after=sh["viewer_after"],transition=sh["transition"],continuity="Keep vessel base fixed while particle descends",acting="No character appears in the particle demonstration",detail="Keep the particle outline recognizable through movement",hold_reason=sh["hold_reason"],feature_parts=b["feature_parts"])})
    return spec,analysis,p

class V24(unittest.TestCase):
    def test_director_compile_and_stale_lock(self):
        for aspect in ("9:16","16:9"):
            s,a,p=fixture(aspect);_,ep=compile_project(s,a,p)
            validate(ep)
            self.assertEqual(ep,compile_project(s,a,p)[1])
            ep["director_v24"]["plan"]["question"]="Altered independent question"
            with self.assertRaises(ValueError):validate(ep)
    def test_three_distinct_concepts(self):
        s,a,p=fixture();p["candidates"][1]["mode"]="literal"
        with self.assertRaises(ValueError):verify(p,s["episode"])
    def test_ineligible_winner(self):
        s,a,p=fixture();p["selected"]="2"
        with self.assertRaises(ValueError):verify(p,s["episode"])
    def test_wrong_style(self):
        s,a=source();b=compile_spec(s,a)[1]["beats"][0];b["scene"]["style"]="flat_v2_3_8"
        with self.assertRaises(ValueError):validate_scene(b)
    def test_archive_limit_and_provenance(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);root=p/"review";root.mkdir()
            (root/"a.json").write_text('{"status":"draft"}');(root/"b.json").write_bytes((root/"a.json").read_bytes())
            (root/"narration.wav").write_bytes(b"audio")
            result=pack(root,p/"ok.zip")
            import json
            with zipfile.ZipFile(p/"ok.zip") as z:
                self.assertIsNone(z.testzip());m=json.loads(z.read("__review_manifest__.json"))
                self.assertEqual(len(m["files"]),2);self.assertEqual(len(m["original_audio"]),1)
                self.assertEqual(len(z.namelist()),2)
            self.assertLess(result["bytes"],100_000_000)
            with self.assertRaises(ValueError):pack(root,p/"large.zip",limit=10)
            self.assertFalse((p/"large.zip").exists())
    def test_cache_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"audio").write_bytes(b"a")
            stamp(p,p/"cache.json","key",["audio"])
            self.assertTrue(reusable(p,p/"cache.json","key",["audio"]))
            self.assertFalse(reusable(p,p/"cache.json","changed",["audio"]))
            (p/"audio").write_bytes(b"b")
            self.assertFalse(reusable(p,p/"cache.json","key",["audio"]))
    def test_retry_no_estimated_promotion(self):
        self.assertIsNone(retry_line(["tip"],[],0,1,["estimated"]))
        self.assertEqual(retry_line(["tip"],[("tip",.2,.4)],0,1,["estimated"])[1][0],"matched")
    @unittest.skipUnless(os.getenv("RUN_RENDER_SMOKE")=="1","Explicit browser smoke")
    def test_director_board(self):
        with tempfile.TemporaryDirectory() as d:
            s,a,p=fixture();_,ep=compile_project(s,a,p)
            out=Path(d)/"board";self.assertEqual(len(board(ep,out)),1)
            self.assertTrue((out/"board_manifest.json").exists())
    def test_background_support_is_not_semantic_exemption(self):
        from part_quality import extended_support, issues_for_sample, focal_geometry
        s={"style":"flat_v2_3_9","layers":[{"id":"ground","role":"background"},{"id":"actor","character_identity":{}}],
           "entity_parts":{"person":"actor:left_shin"},"editorial_shot":{"kind":"wide"},
           "visual_contract":{"assemblies":[{"parts":{"floor":"ground:support"}}],"checks":[{"kind":"ground","a":"actor:left_shin","b":"ground:support"}]}}
        def part(box):return {"visible":True,"paint_hits":2,"box":box}
        pieces={"ground:support":part([-10,80,110,100]),"actor:left_shin":part([40,55,48,80]),"actor:head":part([35,10,53,25])}
        self.assertTrue(extended_support(s,"ground:support"))
        self.assertFalse(issues_for_sample(s,pieces,100,100,[0,.81,1,1]))
        self.assertEqual(focal_geometry(s,{"parts":pieces},"actor:left_shin")["box"],[35,10,53,80])
        s["entity_parts"]["floor"]="ground:support"
        self.assertTrue(issues_for_sample(s,pieces,100,100,[0,.81,1,1]))
    def test_signed_coupling_and_wrong_direction(self):
        import math
        from causal_models import dependent_tracks, evidence
        s={"behaviors":[{"subject":"a:wheel","event":"e","parameters":{"degrees":90}}],"causal_checks":[{"kind":"coupled_rotation","a":"a:wheel","b":"b:wheel","ratio":-2,"pivot":[50,50],"tolerance":.01,"clause":"c"}]}
        self.assertIn("rotate(-90.0 ",dependent_tracks(s,.5,{"e":[0,1]})[0]["transform"])
        def part(deg):
            a=math.radians(deg);return {"visible":True,"matrix":[math.cos(a),math.sin(a),-math.sin(a),math.cos(a),0,0],"neutral":[0,0,10,10]}
        def samples(sign):
            return [{"progress":t,"parts":{"a:wheel":part(90*t),"b:wheel":part(sign*180*t)}} for t in (0,.25,.5,.75,1)]
        self.assertFalse(evidence(s,samples(-1),{"e":[0,1]},100,100))
        self.assertTrue(evidence(s,samples(1),{"e":[0,1]},100,100))
    @unittest.skipUnless(os.getenv("RUN_RENDER_SMOKE")=="1","Explicit browser smoke")
    def test_rendered_route_nodes_in_both_aspects(self):
        from playwright.sync_api import sync_playwright
        from render_2d import TEMPLATE_HTML
        from PIL import Image
        import io
        def layer(id, box):
            return {"id":id,"box":box,"kind":"svg","role":"subject","keyframes":[{"t":0},{"t":1}],
                    "svg":f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g data-visual-part="subject"><circle cx="50" cy="50" r="30" fill="{("#ffcc00" if id=="packet" else "#44aaff")}"/></g></svg>'}
        ids=("packet","one","two","three")
        layers=[layer(id,box) for id,box in zip(ids,([5,5,10,10],[15,20,10,10],[50,35,10,10],[75,55,10,10]))]
        scene={"style":"flat_v2_3_9","camera":[{"t":0},{"t":1}],"layers":layers[1:]+layers[:1]}
        z={id:{"x":0,"y":0,"scale":1,"rotation":0,"opacity":1} for id in ids}
        graph={"values":z,"progress":0,"parts":[{"part":"packet:subject","transform":"translate(0 0)","opacity":None}],"connectors":[],"routes":[{"part":"packet:subject","nodes":[id+":subject" for id in ids[1:]],"u":0}]}
        with sync_playwright() as p:
            browser=p.chromium.launch(**({"executable_path":os.environ["YT_CHROMIUM_EXECUTABLE"]} if os.getenv("YT_CHROMIUM_EXECUTABLE") else {}))
            for w,h in ((540,960),(960,540)):
                page=browser.new_page(viewport={"width":w,"height":h});page.goto(TEMPLATE_HTML.with_name("scene_cinematic.html").as_uri())
                page.evaluate("([s,g])=>window.renderBeat({scene:s},{graph:g,progress:0})",[scene,graph])
                for t,index in ((0,1),(.5,2),(1,3),(0,1)):
                    graph["routes"][0]["u"]=t
                    page.evaluate("g=>window.setProgress(g.routes[0].u,g)",graph)
                    gap=page.evaluate("i=>{let a=boxCenter(taggedPart('packet:subject')),b=boxCenter(taggedPart(['','one:subject','two:subject','three:subject'][i]));return Math.hypot(a.x-b.x,a.y-b.y)}",index)
                    self.assertLess(gap,.5)
                    xy=page.evaluate("()=>{const a=boxCenter(taggedPart('packet:subject'));return [Math.round(a.x),Math.round(a.y)]}")
                    im=Image.open(io.BytesIO(page.screenshot())).convert("RGB")
                    self.assertEqual(im.getpixel(tuple(xy)),(255,204,0))
                page.close()
            browser.close()
