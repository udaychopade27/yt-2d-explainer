"""Reusable positive and negative cases; no project assets or network."""
import copy,os,tempfile,unittest
from pathlib import Path
from test_flat_v232 import specimen
from test_flat_v22 import audio_fixture,words_for
from episode_schema import digest
from cinematic import validate_scene,svg_subject
from creative_v333 import duration_check
from words import align
from causal_models import dependent_tracks,evidence
from thumbnail_history import fingerprint,near

def specimen333(aspect="9:16"):
    b=specimen(aspect);s=b["scene"];s["style"]="flat_v2_3_3"
    p=s["semantic_plan"];p["entities"]["vessel"]="Vessel container";s["semantic_plan_sha256"]=digest(p)
    plan={"narration_sha256":digest(b["text"]),"shot":"demonstration","visual_question":"What settles?","visible_payoff":"Particle reaches bottom","mentions":{"vessel":{"entity":"vessel"}},"art":{k:{"form":"symbol","recognition_cue":k,"review_reason":"Simplified scientific diagram"} for k in p["entities"]},"outcomes":{"c":{"entities":["particle","vessel"],"observable_result":"Particle descends"}}}
    s.update(creative_plan=plan,creative_plan_sha256=digest(plan),causal_checks=[{"kind":"containment","clause":"c","a":"assembly:particle","b":"assembly:container","tolerance":.02}])
    return b

class V233(unittest.TestCase):
    def test_duration(self):
        ep={"format":"longform","target_seconds":300,"beats":[{"text":" ".join(["word"]*650)}]}
        duration_check(ep);duration_check(ep,310)
        with self.assertRaises(ValueError):duration_check(ep,24)
        ep["beats"][0]["text"]="A small script."
        with self.assertRaisesRegex(ValueError,"implausible"):duration_check(ep)
    def test_creative_brief_and_art(self):
        b=specimen333();validate_scene(b)
        s=b["scene"];s["creative_plan"]["mentions"]={};s["creative_plan_sha256"]=digest(s["creative_plan"])
        with self.assertRaisesRegex(ValueError,"entity candidate"):validate_scene(b)
        b=specimen333();s=b["scene"];s["creative_plan"]["art"]["particle"]["form"]="illustration";s["creative_plan_sha256"]=digest(s["creative_plan"])
        with self.assertRaisesRegex(ValueError,"Bare primitive"):validate_scene(b)
    def test_actual_cardinal_alignment(self):
        status={};times=align(["tilted","twenty","three","degrees"],[("tilted",0,.1),("23",.1,.7),("degrees",.7,1)],0,1,normalize_numbers=True,statuses=status)
        self.assertEqual(status,{0:"matched",1:"normalized",2:"normalized",3:"matched"})
        self.assertAlmostEqual(times[1][0],.1);self.assertAlmostEqual(times[2][1],.7)
        status={};align(["twenty","three"],[("24",0,1)],0,1,normalize_numbers=True,statuses=status);self.assertFalse(status)
        status={};align(["23"],[("twenty",0,.4),("three",.4,1)],0,1,normalize_numbers=True,statuses=status);self.assertEqual(status,{0:"normalized"})
    def test_coupled_evidence(self):
        scene={"behaviors":[{"subject":"a","event":"e","parameters":{"dx":0,"dy":10}}],"causal_checks":[{"kind":"coupled","clause":"c","a":"a","b":"b","ratio":-.25,"tolerance":.01}]}
        self.assertEqual(dependent_tracks(scene,1,{"e":[0,1]})[0]["transform"],"translate(-0.0 -2.5)")
        def shape(y):return {"visible":True,"neutral":[0,y,10,y+10]}
        samples=[{"progress":t,"parts":{"a":shape(10*t),"b":shape(-2.5*t)}} for t in (0,.5,1)]
        self.assertFalse(evidence(scene,samples,{"e":[0,1]},100,100))
        samples[-1]["parts"]["b"]=shape(0);self.assertTrue(evidence(scene,samples,{"e":[0,1]},100,100))
    def test_library(self):
        from asset_library import catalog,make_layer
        from visual_contract import parts
        for name in catalog()["v333_components"]:
            spec={"category":"prop","asset":name,"id":"a","role":"subject","box":[10,10,50,50]}
            layer=make_layer(spec,"16:9","flat_v2_3_3");svg_subject(layer["svg"]);self.assertTrue(parts({"layers":[layer]}))
            with self.assertRaises(ValueError):make_layer(spec,"16:9","flat_v2_3_2")
    def test_history(self):
        from PIL import Image,ImageDraw
        from thumbnail_history import audit
        from episode_schema import save
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);a=p/"a.png";b=p/"b.png"
            im=Image.new("RGB",(120,80),"navy");ImageDraw.Draw(im).rectangle((10,10,60,60),fill="orange");im.save(a);im.resize((240,160)).save(b)
            self.assertTrue(near(fingerprint(a),fingerprint(b)))
            save(p/"growth_v2/thumbnail_history.json",{"version":1,"scope":"fixture","sources":[fingerprint(a)]})
            self.assertTrue(audit([{"images":["b.png"]}],p))
    @unittest.skipUnless(os.environ.get("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_browser_both_aspects(self):
        from render_2d import render_preview_frames
        from visual_quality import geometry_evidence,motion_report
        from voice_timing import schedules
        for aspect in ("9:16","16:9"):
            b=specimen333(aspect);validate_scene(b)
            with tempfile.TemporaryDirectory() as td:
                p=Path(td);audio_fixture(p,b,2)
                render_preview_frames([b],p,p/"frames",aspect,durations=[2])
                windows,_=schedules([b],words_for(b),[2])
                _,blocked=geometry_evidence([b],p/"frames",windows)
                self.assertFalse(blocked,blocked);motion_report([b],p/"frames")

    def test_coincident_center_orbit_and_fixed_axis(self):
        from test_flat_v23 import orbit
        from scene_graph import validate_graph,evaluate
        from asset_library import make_layer
        b=orbit("16:9");s=b["scene"];s["style"]="flat_v2_3_3";m=s["graph"]["models"][0]
        s["graph"]["entities"].pop("light");s["layers"]=[l for l in s["layers"] if l["id"]!="light"]
        m.update(light="center",fixed_angle=23,period=12,period_unit="months",sweep=180)
        body=next(l for l in s["layers"] if l["id"]=="body")
        body.update(make_layer({"id":"body","role":"subject","category":"prop","asset":"planet_axis","box":body["box"],"keyframes":[{"t":0},{"t":1,"rotation":180}]},"16:9","flat_v2_3_3"))
        validate_graph(b)
        for t in (0,.25,.5,.75,1):
            self.assertEqual(evaluate(s,t,{"action":[0,1]})["values"]["body"]["rotation"],23)
        s["style"]="flat_v2_3_2"
        with self.assertRaises(ValueError):validate_graph(b)
