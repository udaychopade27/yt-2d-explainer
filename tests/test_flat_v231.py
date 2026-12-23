"""Regression tests for V2.3.1 geometry and authored intent (no external APIs)."""
import copy, os, tempfile, unittest
from pathlib import Path
from test_flat_v22 import base, layer, audio_fixture
from test_flat_v23 import intent, action, orbit
from cinematic import validate_scene
from episode_schema import digest, save, load
from visual_contract import inspect_sample, sample_times, PROFILES
from svg_factory import prop
from scene_graph import evaluate

def contract(b, assemblies, checks=()):
    s=b["scene"];s["style"]="flat_v2_3_1"
    s["visual_contract"]={"assemblies":assemblies,"checks":list(checks),
        "coverage":[{"claim_id":c,"phrase":b["text"],"evidence":"Visible geometry fixture","simplification":"Illustrative fixture"} for c in b["claim_ids"]],
        "direction":dict.fromkeys(("focal","viewpoint","staging","motion","continuity"),"Author reviewed fixture")}
    return b

def assembly(profile,parts):
    return {"profile":profile,"parts":parts,"description":"Original schematic test"}

def check(kind,a,b,value=0,tol=.01,when="all"):
    return {"kind":kind,"a":a,"b":b,"value":value,"tolerance":tol,"when":when}

def bike(aspect):
    b=base(aspect,[layer("bike","bicycle",[15,20,65,40])],{"entities":{"bike":"Complete bicycle"},"static_reason":"Show the complete vehicle."})
    intent(b,[])
    return contract(b,[assembly("bicycle",{p:"bike:"+p for p in PROFILES["bicycle"]})],
                    [check("separation","bike:front_wheel","bike:rear_wheel",.02)])

def sample(a,b):
    return {"a:part":{"box":a,"visible":True},"b:part":{"box":b,"visible":True}}

class V231(unittest.TestCase):
    def test_missing_bicycle_component_rejected(self):
        b=bike("16:9");validate_scene(b)
        c=copy.deepcopy(b);c["scene"]["layers"][1]["svg"]=c["scene"]["layers"][1]["svg"].replace('data-visual-part="front_wheel"','')
        with self.assertRaisesRegex(ValueError,"Missing tagged"):validate_scene(c)
        c=copy.deepcopy(b);del c["scene"]["visual_contract"]["assemblies"][0]["parts"]["front_wheel"]
        with self.assertRaisesRegex(ValueError,"Incomplete bicycle"):validate_scene(c)
    def test_grounding_and_overlap(self):
        s={"visual_contract":{"assemblies":[assembly("custom",{"a":"a:part","b":"b:part"})],"checks":[check("ground","a:part","b:part")]}}
        self.assertFalse(inspect_sample(s,sample([20,20,50,80],[10,80,90,100]),100,100,1))
        self.assertTrue(inspect_sample(s,sample([20,20,50,70],[10,80,90,100]),100,100,1))
        self.assertTrue(inspect_sample(s,sample([20,20,50,95],[10,80,90,100]),100,100,1))
        s["visual_contract"]["checks"]=[check("separation","a:part","b:part",.02)]
        self.assertTrue(inspect_sample(s,sample([20,20,50,95],[10,80,90,100]),100,100,1))
    def test_ice_fraction(self):
        s={"visual_contract":{"assemblies":[assembly("custom",{"a":"a:part","b":"b:part"})],"checks":[check("submersion","a:part","b:part",.9,.02,"end")]}}
        self.assertFalse(inspect_sample(s,sample([20,10,40,50],[0,14,99,14]),100,100,1))
        self.assertTrue(inspect_sample(s,sample([20,10,40,50],[0,35,99,35]),100,100,1))
    def test_orbit_generated_from_model(self):
        b=orbit("9:16");s=b["scene"];s["style"]="flat_v2_3_1"
        data=evaluate(s,.5,{"action":[0,1]})
        ring=next(x for x in data["connectors"] if x["kind"]=="orbit")
        self.assertEqual(len(ring["points"]),97)
        import math
        self.assertAlmostEqual(math.dist(ring["points"][0],ring["points"][48]),432)
    def test_unseen_profiles(self):
        # Distinct authored subjects: completeness structure independent of topic.
        for profile in ("building","tank","process","comparison"):
            roles=sorted(PROFILES[profile])
            svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'+''.join(f'<path data-visual-part="{r}" d="M{i*12} 20h10v30h-10Z" fill="#45b8bd"/>' for i,r in enumerate(roles))+'</svg>'
            b=base("16:9",[{"id":"object","kind":"svg","svg":svg,"role":"subject","box":[20,20,60,50],"keyframes":[{"t":0},{"t":1}]}],{"entities":{"object":"Original subject"},"static_reason":"Show comparison."})
            intent(b,[]);contract(b,[assembly(profile,{r:"object:"+r for r in roles})]);validate_scene(b)
    def test_evidence_sampling(self):
        b=bike("9:16")
        self.assertEqual(sample_times(b["scene"],{}),[0,.15,.5,.9,1])
        c=copy.deepcopy(b);c["scene"]["visual_contract"]["coverage"]=[]
        with self.assertRaisesRegex(ValueError,"claim-to-visual"):validate_scene(c)
    @unittest.skipUnless(os.environ.get("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_actual_browser_geometry(self):
        from render_2d import render_preview_frames
        from visual_quality import geometry_evidence
        for aspect in ("9:16","16:9"):
            b=bike(aspect)
            with tempfile.TemporaryDirectory() as td:
                p=Path(td);audio_fixture(p,b)
                render_preview_frames([b],p,p/"frames",aspect,durations=[1])
                files,blocked=geometry_evidence([b],p/"frames",[{}])
                self.assertEqual(len(files),1);self.assertFalse(blocked)
                evidence=p/"frames/geometry_000.json";g=load(evidence);g["beat_sha256"]="bad";save(evidence,g)
                with self.assertRaisesRegex(ValueError,"Stale"):geometry_evidence([b],p/"frames",[{}])
