"""Reusable semantic behavior fixtures, not production videos."""
import copy, io, os, tempfile, unittest
from pathlib import Path
from test_flat_v22 import base, audio_fixture
from test_flat_v231 import contract, assembly
from episode_schema import digest
from cinematic import validate_scene
from behavior_validation import track_values, evidence_issues
from semantic_plan import validate_plan, lock_plan
from creative_review import reuse_issues, correction
from render_cache import capture, replay, key

def specimen(aspect="9:16",kind="settle"):
    svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g data-visual-part="container"><path d="M5 5H95V95H5Z" fill="#35596b"/></g><g data-visual-part="particle"><ellipse cx="50" cy="25" rx="8" ry="8" fill="#ffbc63"/></g></svg>'
    b=base(aspect,[{"id":"assembly","kind":"svg","svg":svg,"role":"subject","box":[20,15,60,55],"keyframes":[{"t":0},{"t":1}]}],{"entities":{"assembly":"Container and contents"},"events":[{"id":"e","phrase":"settle","action":"Descend","result":"Lower particle","layers":["assembly"],"seconds":.4}]})
    b["text"]="Particles settle in the vessel."
    b=contract(b,[assembly("custom",{"reference":"assembly:container","actor":"assembly:particle"})])
    s=b["scene"];s["style"]="flat_v2_3_2"
    p={"narration_sha256":digest(b["text"]),"claim_ids":b["claim_ids"],"entities":{"particle":"Sediment particles","vessel":"Container"},"clauses":[{"id":"c","phrase":b["text"],"entities":["particle","vessel"],"behavior":kind,"subject":"particle","reference":"vessel","initial":"Particle above bottom","result":"Particle moves inside vessel"}],"quantities":[],"purpose":"mechanism","new_information":"Relative motion","continuity":"Same vessel","reuse_reason":""}
    s.update(semantic_plan=p,semantic_plan_sha256=digest(p),entity_parts={"particle":"assembly:particle","vessel":"assembly:container"},behaviors=[{"clause":"c","event":"e","kind":kind,"subject":"assembly:particle","reference":"assembly:container","parameters":{"dx":0,"dy":48,"min_fraction":.05}}],quantity_evidence=[])
    return b

class V232(unittest.TestCase):
    def test_script_first(self):
        b=specimen();validate_scene(b)
        p=b["scene"]["semantic_plan"]
        self.assertEqual(lock_plan([b],{"script_sha256":digest([(b["id"],b["text"],b["claim_ids"])]),"beats":{b["id"]:p}})[b["id"]],p)
        q=copy.deepcopy(p);q["clauses"][0]["phrase"]="Particles settle"
        with self.assertRaises(ValueError):validate_plan(b,q)
        q=copy.deepcopy(p);b["text"]="Two "+b["text"];q["narration_sha256"]=digest(b["text"]);q["clauses"][0]["phrase"]=b["text"]
        with self.assertRaisesRegex(ValueError,"quantitative"):validate_plan(b,q)
    def test_container_motion_rejected(self):
        b=specimen();b["scene"]["layers"][-1]["keyframes"][-1]["y"]=15
        with self.assertRaisesRegex(ValueError,"stationary|entire"):validate_scene(b)
    def test_stationary_and_reuse(self):
        b=specimen();c=copy.deepcopy(b);c["id"]="other"
        self.assertTrue(reuse_issues([b,c]))
        c["scene"]["semantic_plan"]["reuse_reason"]="Same vessel to compare outcomes."
        self.assertFalse(reuse_issues([b,c]))
        self.assertAlmostEqual(float(track_values(b["scene"],.4,{"e":[.2,.6]})[0]["transform"].split()[1][:-1]),24)
    def test_bad_render_evidence(self):
        b=specimen();s=b["scene"]
        def shape(box):return {"visible":True,"neutral":box,"matrix":[1,0,0,1,0,0]}
        samples=[{"progress":t,"parts":{"assembly:particle":shape([20,20+48*t,30,30+48*t]),"assembly:container":shape([0,0,100,100])}} for t in (0,1)]
        self.assertFalse(evidence_issues(s,samples,{"e":[0,1]},100,100))
        samples[1]["parts"]["assembly:container"]["neutral"]=[0,48,100,148]
        self.assertTrue(evidence_issues(s,samples,{"e":[0,1]},100,100))
    def test_cache_and_correction(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);sink=io.BytesIO();k=key("beat",{},100,100,12,2,0,0,1,0,1,"browser")
            capture(p,k,2,[b"a",b"b"],sink);out=io.BytesIO()
            self.assertTrue(replay(p,k,2,out));self.assertEqual(out.getvalue(),b"ab")
            (p/f"{k}.mjpeg").write_bytes(b"bad");self.assertFalse(replay(p,k,2,io.BytesIO()))
        b=specimen();e={"beats":[b]};c=copy.deepcopy(e);c["beats"][0]["scene"]["subject"]="New art"
        self.assertEqual(correction(e,c,1)["affected"],[b["id"]])
        with self.assertRaises(ValueError):correction(e,c,4)
    @unittest.skipUnless(os.environ.get("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_browser_relative_behavior(self):
        from render_2d import render_preview_frames
        from visual_quality import geometry_evidence
        from voice_timing import schedules
        from test_flat_v22 import words_for
        for aspect in ("9:16","16:9"):
            b=specimen(aspect);validate_scene(b)
            with tempfile.TemporaryDirectory() as td:
                p=Path(td);audio_fixture(p,b,2)
                render_preview_frames([b],p,p/"frames",aspect,durations=[2])
                windows,_=schedules([b],words_for(b),[2])
                _,blocked=geometry_evidence([b],p/"frames",windows)
                self.assertFalse(blocked,blocked)

    def test_route_and_oscillation(self):
        b=specimen(kind="oscillate");s=b["scene"]
        s["behaviors"][0]["parameters"]={"pivot":[50,25],"degrees":30,"cycles":2}
        validate_scene(b)
        self.assertIn("30.0",track_values(s,.125,{"e":[0,1]})[0]["transform"])
        self.assertIn("-30.0",track_values(s,.375,{"e":[0,1]})[0]["transform"])
        from behavior_validation import extra_times
        self.assertEqual(len(extra_times(s,{"e":[0,1]})),17)
        b=specimen(kind="route");s=b["scene"];s["behaviors"][0]["parameters"]={"waypoints":[[0,0],[0,48]],"nodes":["assembly:container","assembly:particle"],"tolerance":.05}
        with self.assertRaisesRegex(ValueError,"Route nodes"):validate_scene(b)

    def test_quantity_and_event_time(self):
        from voice_timing import event_schedule
        from test_flat_v22 import words_for
        b=specimen();p=b["scene"]["semantic_plan"];b["text"]="Particles settle two units in the vessel."
        p["narration_sha256"]=digest(b["text"]);p["clauses"][0]["phrase"]=b["text"]
        for row in b["scene"]["visual_contract"]["coverage"]:row["phrase"]=b["text"]
        p["quantities"]=[{"phrase":"two units","value":2,"unit":"units","explanation":"Illustrative movement"}]
        b["scene"]["semantic_plan_sha256"]=digest(p)
        b["scene"]["quantity_evidence"]=[{"kind":"behavior","index":0,"field":"dy","reason":"Distance"}]
        with self.assertRaisesRegex(ValueError,"contradicts"):validate_scene(b)
        b=specimen();ws=words_for(b);b["scene"]["graph"]["events"][0]["seconds"]=.77
        with self.assertRaisesRegex(ValueError,"result hold"):event_schedule(b,0,ws,0,1)

    def test_new_catalog_components(self):
        from asset_library import make_layer
        from cinematic import svg_subject
        from visual_contract import parts
        for name in ("vessel","particle_cluster","packet","node","pendulum"):
            layer=make_layer({"id":"a","category":"prop","asset":name,"role":"subject","box":[10,10,50,50]},"9:16","flat_v2_3_2")
            svg_subject(layer["svg"]);self.assertTrue(parts({"layers":[layer]}))
