"""Independent topic fixtures for V2.2; deliberately no paid assets."""
import copy, tempfile, unittest, wave, math
from pathlib import Path
from test_cinematic import fixture, episode, artwork
from flat_v2 import scene_from_spec, build
from cinematic import validate_scene
from scene_graph import evaluate,pose_point,stage_size
from voice_timing import event_schedule
from episode_schema import digest,save
from connected_quality import report
from thumbnail_quality import audit_sources

def layer(id,asset,box,**kw):
    return {"id":id,"category":"prop","asset":asset,"role":"subject","box":box,**kw}
def event(ids):
    return {"id":"action","phrase":"turns","action":"Apply input","result":"Show connected response","layers":ids,"seconds":.4}
def relation(c,p,ca,pa,kind="attach",rotate=False):
    return {"kind":kind,"child":c,"parent":p,"child_anchor":ca,"parent_anchor":pa,"inherit_rotation":rotate}
def connector(kind,*points):
    return {"kind":kind,"points":[{"layer":l,"anchor":a} for l,a in points]}
def base(aspect,layers,graph):
    s={"subject":"Mechanism","environment":"Neutral workshop","action":"Connected cause and effect","visual_intent":"Show the effect","continuity":"Same device","shot":"mechanism","transition":"cut","camera":[{"t":0},{"t":1}],"layers":[{"id":"bg","category":"environment","asset":"workshop","role":"background","box":[0,0,100,100]}]+layers,"graph":graph}
    return {**fixture(),"text":"The mechanism turns.","scene":scene_from_spec(s,aspect,"flat_v2_2")}
def lever(aspect):
    layers=[layer("beam","beam",[15,30,60,15],pivot=[70,50],keyframes=[{"t":0},{"t":1,"rotation":-20}]),layer("load","load",[60,15,22,24]),layer("effort","load",[10,15,22,24]),layer("support","fulcrum",[45,35,20,25])]
    graph={"entities":{"beam":"Beam","load":"Load","effort":"Input","support":"Pivot support"},"events":[event(["beam"])],"relations":[relation("beam","support",[70,50],[50,8]),relation("load","beam",[50,92],[90,50],"load"),relation("effort","beam",[50,92],[10,50],"load")],"models":[{"kind":"lever","beam":"beam","load":"load","effort":"effort","ratio":3}]}
    return base(aspect,layers,graph)
def gears(aspect):
    layers=[layer("small","gear",[20,25,26,26],keyframes=[{"t":0},{"t":1,"rotation":60}]),layer("large","gear",[48,25,30,30],keyframes=[{"t":0},{"t":1,"rotation":-30}])]
    return base(aspect,layers,{"entities":{"small":"Driving gear","large":"Driven gear"},"events":[event(["small","large"])],"models":[{"kind":"gear","driver":"small","follower":"large","ratio":-.5}]})
def pulley(aspect):
    layers=[layer("wheel","wheel",[30,12,35,24]),layer("effort","load",[20,43,20,25],keyframes=[{"t":0},{"t":1,"y":10}]),layer("load","load",[55,43,20,25],keyframes=[{"t":0},{"t":1,"y":-10}])]
    # Native square wheel: anchor x positions match load center in physical space.
    aw,ah=map(int,aspect.split(":")); wheelw=26; wheelh=wheelw*aw/ah
    layers[0]["box"]=[37,5,wheelw,wheelh]
    layers[1]["box"][0]=29.86; layers[2]["box"][0]=50.14
    graph={"entities":{"wheel":"Fixed pulley","effort":"Effort","load":"Load"},"events":[event(["effort","load"])],"connectors":[connector("rope",("effort",[50,0]),("wheel",[11,50]),("wheel",[89,50]),("load",[50,0]))],"models":[{"kind":"pulley","driver":"effort","follower":"load","ratio":-1}]}
    return base(aspect,layers,graph)
def interaction(aspect):
    layers=[layer("door","door",[40,17,34,48],pivot=[17,50],keyframes=[{"t":0},{"t":1,"rotation":12}]),{"id":"person","category":"character","asset":"person","role":"subject","box":[18,25,28,33],"rig":"hold","options":{"pose":"reach"}}]
    return base(aspect,layers,{"entities":{"door":"Door","person":"Person"},"events":[event(["door"])],"relations":[relation("person","door",[79,66],[68,52],"hand")]})
def words_for(b):
    return [{"w":w,"s":i*.2,"e":i*.2+.15,"line":0,"alignment":"matched"} for i,w in enumerate(b["text"].split())]
def audio_fixture(p,b,d=1):
    (p/"data").mkdir(exist_ok=True)
    save(p/"data/words.json",words_for(b));save(p/"data/lines.json",{"lines":[{"text":b["text"],"start":0,"end":.8}]})
    with wave.open(str(p/"data/narration.wav"),"wb") as w:
        w.setparams((1,2,24000,0,"NONE","not compressed"));w.writeframes(b"\0\0"*int(24000*d))

class Connected(unittest.TestCase):
    def test_lever_contact(self):
        for aspect in ("9:16","16:9"):
            b=lever(aspect);validate_scene(b);s=b["scene"];ls={l["id"]:l for l in s["layers"]}
            for t in (0,.1,.4,.7,1):
                v=evaluate(s,t,{"action":[.2,.7]})["values"]
                for r in s["graph"]["relations"]:
                    a=pose_point(ls[r["child"]],v[r["child"]],r["child_anchor"],stage_size(aspect))
                    z=pose_point(ls[r["parent"]],v[r["parent"]],r["parent_anchor"],stage_size(aspect))
                    self.assertAlmostEqual(a[0],z[0]);self.assertAlmostEqual(a[1],z[1])
            self.assertEqual(v["beam"]["rotation"],-20)
    def test_unrelated_gear_and_door(self):
        for aspect in ("9:16","16:9"):
            for b in (gears(aspect),interaction(aspect)):
                validate_scene(b);v=evaluate(b["scene"],.8,{"action":[.2,.7]})["values"]
                if "small" in v:self.assertAlmostEqual(v["large"]["rotation"],-.5*v["small"]["rotation"])
                else:self.assertNotEqual(v["person"]["x"],0)
    def test_pulley_rope_and_ratio(self):
        for aspect in ("9:16","16:9"):
            b=pulley(aspect);validate_scene(b)
            lengths=[]
            for t in (0,.3,.6,1):
                pts=evaluate(b["scene"],t,{"action":[0,1]})["connectors"][0]["points"]
                lengths.append(sum(math.dist(a,z) for a,z in zip(pts,pts[1:])))
            self.assertAlmostEqual(max(lengths),min(lengths),places=5)
            b["scene"]["layers"][-1]["keyframes"][-1]["y"]=-8
            with self.assertRaisesRegex(ValueError,"ratio"):validate_scene(b)
    def test_bad_semantics_and_cycles(self):
        b=lever("16:9")
        for change in ("missing","phrase","cycle","ratio","motion","hand"):
            c=copy.deepcopy(b);g=c["scene"]["graph"]
            if change=="missing":g["entities"]["absent"]="Required"
            if change=="phrase":g["events"][0]["phrase"]="invented"
            if change=="cycle":g["relations"].append(relation("support","load",[50,50],[50,50]))
            if change=="ratio":g["models"][0]["ratio"]=4
            if change=="motion":g["events"][0]["layers"]=["support"]
            if change=="hand":
                g["relations"][1]["kind"]="hand";c["scene"]["layers"][2]["rig"]="reach"
            with self.subTest(change=change),self.assertRaises(ValueError):validate_scene(c)
    def test_timed_events_and_estimates(self):
        b=gears("16:9");ws=words_for(b)
        schedule,warnings=event_schedule(b,0,ws,0,1);self.assertEqual(schedule["action"],[.4,.8]);self.assertFalse(warnings)
        ws[-1]["alignment"]="estimated";self.assertTrue(event_schedule(b,0,ws,0,1)[1])
        self.assertEqual(evaluate(b["scene"],.2,schedule)["values"]["small"]["rotation"],0)
        self.assertEqual(evaluate(b["scene"],.9,schedule)["values"]["small"]["rotation"],60)
        with self.assertRaises(ValueError):event_schedule(b,0,ws,0,.6)
    def test_build_preserves_source(self):
        e=episode();e["beats"][0]["text"]="The mechanism turns."
        before=copy.deepcopy(e);s=gears(e["aspect"])["scene"]
        out=build(e,{"visual_standard":"flat_v2_2","episode_sha256":digest(e),"beats":{e["beats"][0]["id"]:s}})
        self.assertEqual(e,before);self.assertEqual(out["beats"][0]["claim_ids"],e["beats"][0]["claim_ids"])
    def test_actual_caption_overlap(self):
        b=gears("9:16")
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);audio_fixture(p,b)
            r=report([b],p,"9:16");self.assertGreater(r["caption_samples"],0);self.assertFalse(r["blocked"])
            b["scene"]["layers"][1]["box"]=[25,72,50,15]
            r=report([b],p,"9:16");self.assertTrue(any("caption" in x for x in r["blocked"]))
    def test_thumbnail_protected_required(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);artwork(p/"art.png",0)
            v={"images":["art.png"],"layout":"single"}
            self.assertTrue(any("required" in x for x in audit_sources([v],p,connected=True)))
    def test_editorial_asset_safe(self):
        b=interaction("9:16");validate_scene(b)
        self.assertIn("linearGradient",b["scene"]["layers"][0]["svg"])
    def test_top_caption_repositions(self):
        b=gears("9:16")
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);audio_fixture(p,b)
            b["scene"]["layers"][1]["box"]=[25,72,50,15]
            self.assertTrue(any("caption" in x for x in report([b],p,"9:16")["blocked"]))
            b["scene"]["caption_position"]="top"
            self.assertFalse(any("caption" in x for x in report([b],p,"9:16")["blocked"]))
    def test_flow_and_static_explanation(self):
        b=base("16:9",[layer("boat","boat",[20,30,32,25],keyframes=[{"t":0},{"t":1,"x":8}]),layer("tree","tree",[65,25,20,35])],
          {"entities":{"boat":"Moving subject","tree":"Reference landmark"},"events":[event(["boat"])],"connectors":[connector("flow",("tree",[50,50]),("boat",[50,50]))],"models":[{"kind":"flow","description":"Illustrative path only; not fluid simulation"}]})
        validate_scene(b)
        self.assertNotEqual(evaluate(b["scene"],0,{"action":[0,1]})["connectors"],evaluate(b["scene"],1,{"action":[0,1]})["connectors"])
        b["scene"]["graph"]["events"]=[]
        with self.assertRaises(ValueError):validate_scene(b)
    def test_invalid_viewbox(self):
        b=interaction("16:9")
        b["scene"]["layers"][1]["svg"]=b["scene"]["layers"][1]["svg"].replace('viewBox="0 0 100 100"','viewBox="0 0 0 100"')
        with self.assertRaises(ValueError):validate_scene(b)
    def test_thumbnail_crop_text_and_mobile_manifest(self):
        import shutil
        from packaging import render_variants,audit_exports
        from thumbnail_quality import compose
        import os
        candidates=[Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
                    Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts/arialbd.ttf",
                    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")]
        font=next((p for p in candidates if p.is_file()),candidates[0])
        if not font.exists(): self.skipTest("Fixture font unavailable")
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);shutil.copyfile(font,p/"font.ttf")
            for i in range(4):artwork(p/f"{i}.png",i)
            variants=[{"title":f"Example {i}","concept":f"Concept {i}","promise":"Explain","thumbnail_text":f"EXAMPLE {i}","layout":l,"images":a,"protected_boxes":[[.4,.2,.2,.3] for _ in a]} for i,(l,a) in enumerate([("single",["0.png"]),("split",["1.png","2.png"]),("diagram",["3.png"])])]
            self.assertFalse(audit_sources(variants,p,connected=True))
            output=p/"growth_v2/thumbnails"
            render_variants(variants,p,output,p/"font.ttf",cinematic=True,connected=True)
            self.assertFalse(audit_exports(variants,p,cinematic=True,connected=True))
            (output/"mobile_1.png").write_bytes((output/"mobile_2.png").read_bytes())
            self.assertTrue(audit_exports(variants,p,cinematic=True,connected=True))
            v=copy.deepcopy(variants[1]);v["protected_boxes"][0]=[0,.2,.1,.3]
            self.assertTrue(any("clip" in i for i in audit_sources([v],p,connected=True)))
            v=copy.deepcopy(variants[0]);v["protected_boxes"]=[[.35,.72,.3,.14]]
            with self.assertRaisesRegex(ValueError,"overlaps"):compose(v,p,p/"font.ttf",connected=True)
