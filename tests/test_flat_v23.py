"""V2.3 contract rejection tests and cross-domain procedural scenes."""
import copy, math, os, tempfile, unittest
from pathlib import Path
from test_flat_v22 import base, layer, event, lever, audio_fixture, words_for
from cinematic import validate_scene
from episode_schema import digest
from flat_v2 import scene_from_spec
from scene_graph import evaluate, pose_point, stage_size
from visual_quality import event_samples

def intent(b,actions,parameters=(),distinct=(),contacts=()):
    b["scene"]["style"]="flat_v2_3"
    g=b["scene"]["graph"]
    b["scene"]["intent"]={"narration_sha256":digest(b["text"]),"claim_ids":b["claim_ids"],
        "entities":[{"phrase":b["text"],"layer":lid,"meaning":meaning} for lid,meaning in g["entities"].items()],
        "actions":actions,"parameters":list(parameters),"contacts":list(contacts),
        "distinct":list(distinct),"review_notes":"Fixture only; verify visible state and source."}
    return b

def action(lid,channel="rotation",direction="increase",delta=1):
    return {"phrase":"turns","event":"action","layer":lid,"channel":channel,"direction":direction,"delta_min":delta}

def chain(aspect):
    # Both physical pitch diameters are defined in stage pixels and use the
    # same tooth pitch; native portrait sizes are not landscape crops.
    aw,ah=map(int,aspect.split(":"));w=18
    layers=[layer("driver","sprocket",[12,29,w,w*aw/ah],options={"teeth":20},keyframes=[{"t":0},{"t":1,"rotation":80}]),
            layer("follower","sprocket",[45,23,2*w,2*w*aw/ah],options={"teeth":40},keyframes=[{"t":0},{"t":1,"rotation":40}])]
    b=base(aspect,layers,{"entities":{"driver":"Driver sprocket","follower":"Follower sprocket"},"events":[event(["driver","follower"])],
            "models":[{"kind":"chain","driver":"driver","follower":"follower","ratio":.5,"driver_teeth":20,"follower_teeth":40}]})
    return intent(b,[action("driver"),action("follower")],distinct=[["driver","follower"]])

def orbit(aspect):
    aw,ah=map(int,aspect.split(":"));w=32 if aspect=="9:16" else 20
    b=base(aspect,[layer("center","load",[45,38,w,w*aw/ah]),layer("light","brass_weight",[8,22,w,w*aw/ah]),
              layer("body","lit_sphere",[45,38,w,w*aw/ah],keyframes=[{"t":0},{"t":1,"rotation":90}])],
            {"entities":{"center":"Central body","light":"Light source","body":"Orbiting sphere"},
             "events":[event(["body"])],"models":[{"kind":"orbit","center":"center","light":"light","body":"body","radius":20,"start_angle":0,"sweep":90}]})
    return intent(b,[action("body","x","decrease")])

class V23(unittest.TestCase):
    def test_numeric_mismatch(self):
        b=lever("9:16");b["text"]="The lever turns with four times the force."
        p={"phrase":"four times","model_index":0,"field":"ratio","value":4}
        intent(b,[action("beam",direction="decrease")],[p])
        with self.assertRaisesRegex(ValueError,"contradicts"):validate_scene(b)
        b["scene"]["intent"]["parameters"][0]["value"]=3
        with self.assertRaisesRegex(ValueError,"contradicts"):validate_scene(b)
    def test_contract_and_missing_motion(self):
        b=chain("16:9");validate_scene(b)
        for defect in ("stale","missing","no_action","impossible","duplicate"):
            c=copy.deepcopy(b);i=c["scene"]["intent"]
            if defect=="stale":c["text"]+=" New."
            if defect=="missing":i["entities"].pop()
            if defect=="no_action":i["actions"]=[]
            if defect=="impossible":i["actions"][0]["delta_min"]=500
            if defect=="duplicate":i["distinct"]=[["driver","driver"]]
            with self.subTest(defect=defect),self.assertRaises(ValueError):validate_scene(c)
    def test_chain_geometry(self):
        for a in ("9:16","16:9"):
            b=chain(a);validate_scene(b)
            d=evaluate(b["scene"],.8,{"action":[.2,.7]})
            self.assertEqual(d["values"]["follower"]["rotation"],40)
            pts=d["connectors"][0]["points"];self.assertEqual(pts[0],pts[-1])
            self.assertGreater(d["connectors"][0]["phase"],0)
            c=copy.deepcopy(b);c["scene"]["graph"]["models"][0]["ratio"]=-.5
            with self.assertRaisesRegex(ValueError,"positive"):validate_scene(c)
    def test_orbit_distance_and_sun_direction(self):
        for aspect in ("9:16","16:9"):
            b=orbit(aspect);validate_scene(b);s=b["scene"];size=stage_size(aspect);ls={l["id"]:l for l in s["layers"]}
            for t in (0,.25,.5,.75,1):
                v=evaluate(s,t,{"action":[0,1]})["values"]
                c=pose_point(ls["center"],v["center"],[50,50],size);p=pose_point(ls["body"],v["body"],[50,50],size)
                sun=pose_point(ls["light"],v["light"],[50,50],size)
                self.assertAlmostEqual(math.dist(c,p),.2*min(size))
                lit=pose_point(ls["body"],v["body"],[10,50],size)
                self.assertGreater((lit[0]-p[0])*(sun[0]-p[0])+(lit[1]-p[1])*(sun[1]-p[1]),0)
    def test_event_samples(self):
        self.assertEqual([round(t,3) for _,t in event_samples(chain("16:9"),0,{"action":[.3,.6]})],[.285,.45,.615])
    def test_unseen_workflow(self):
        # Different subject domain: a valve opening to reveal liquid flow.
        b=base("16:9",[layer("valve","door",[35,20,30,40],keyframes=[{"t":0},{"t":1,"rotation":30}])],
               {"entities":{"valve":"Fluid-control valve"},"events":[event(["valve"])],"models":[{"kind":"custom","description":"Opening valve representation"}]})
        intent(b,[action("valve")]);validate_scene(b)
    @unittest.skipUnless(os.getenv("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_actual_v23_preview_and_full_fixture_animatic(self):
        from render_2d import render_preview_frames,render_animated_video,write_ass_captions
        from media_validation import probe
        from release_manifest import sha
        for aspect,factory in (("16:9",chain),("9:16",orbit)):
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp);b=factory(aspect);audio_fixture(p,b)
                folder=p/"preview";render_preview_frames([b],p,folder,aspect,durations=[1])
                self.assertNotEqual(sha(folder/"event_000_00_0.png"),sha(folder/"event_000_00_2.png"))
                ass=p/"captions.ass";write_ass_captions(words_for(b),ass,aspect,flat=True)
                out=p/"draft.mp4";render_animated_video([b],[1],p,p/"data/narration.wav",ass,out,aspect,12,draft_scale=.5)
                st=next(s for s in probe(out)["streams"] if s["codec_type"]=="video")
                self.assertEqual(st["avg_frame_rate"],"12/1")
