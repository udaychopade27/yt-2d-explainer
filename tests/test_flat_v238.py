"""Reusable V2.3.8 positive/negative fixtures. No approval or publication."""
import copy, math, os, tempfile, unittest
from pathlib import Path
from test_flat_v237 import fixture, author_spec
from episode_schema import digest
from cinematic import validate_scene,svg_subject
from asset_library import make_layer
from authoring_v238 import compile_spec
from creative_v238 import validate_scene as validate_semantics,rendered_issues
from voice_timing import schedules
from test_flat_v22 import words_for,audio_fixture
from sequence_v238 import compare,issues as repetition
from creative_audit_v238 import issues as review_issues

def spec238(aspect="9:16"):
    old=author_spec(fixture(aspect));
    if aspect=="16:9":old["episode"].update(format="longform",target_seconds=330)
    bid=old["episode"]["beats"][0]["id"];r=old.pop("beats")[bid]
    s=copy.deepcopy(r["scene"]);semantic=r["semantic"];c=semantic["clauses"][0];i=r["intent"]["clauses"][c["id"]]
    shot=r["editorial"];n=r["narrative"];v=r["visual_story"]
    scene={k:v for k,v in s.items() if k not in ("entity_parts","behaviors") and not any(k.startswith(x) for x in ("semantic_plan","creative_plan","editorial_shot","visual_story","narrative_shot","narrative_story","action_intent","creative_direction","direction_sha256"))}
    ev=scene["graph"].pop("events")[0]
    es={}
    for k,identity in semantic["entities"].items():
        es[k]={"identity":identity,"part":s["entity_parts"][k],"art":r["creative"]["art"][k],"representation":"symbol","role":"subject" if k==c["subject"] else "reference","reference_reason":"" if k==c["subject"] else "Vessel base establishes stationary vertical reference","features":["Visible outline and interior"]}
    clause={**{k:c[k] for k in ("id","phrase","entities","subject","reference","behavior")},
            "parameters":s["behaviors"][0]["parameters"],"event":{k:ev[k] for k in ("id","seconds","layers")},
            **{k:i[k] for k in ("family","trigger","timing","before","after","representation","context","relationships") if k!="trigger"},
            "cue":i["trigger"],"action":v["clauses"][c["id"]]["observable_action"],"representation_reason":"Simplified dot identifies one particle within vessel","constraints":[{"kind":"down","a":"particle","b":"vessel","tolerance":.01}],"critical":True,"causal_review_reason":""}
    sh={k:shot[k] for k in ("kind","chapter","world","focal","depth","state_in","state_out","continuity_break","characters","grounded")}
    sh.update(purpose=semantic["purpose"],creative_kind=r["creative"]["shot"],continuity=semantic["continuity"],transition=shot["transition_reason"],composition=n["composition"],question=r["creative"]["visual_question"],gain=n["information_gain"],viewer_before="Particle suspended near vessel top",viewer_after="Particle descends toward solid base",start=n["start"],end=n["end"],hold_reason=n["hold_reason"],reuse="",stage="payoff",shot_parts=v["shot_parts"])
    return {**old,"shots":{bid:{"scene":scene,"entities":es,"clauses":[clause],"quantities":[],"claims":r["intent"]["claims"],"shot":sh,"grounding":{},"attachments":[]}}}

def one(spec):return next(iter(spec["shots"].values()))
def built(aspect="9:16"):return compile_spec(spec238(aspect))[1]["beats"][0]
def rehash(b):b["scene"]["direction_v238_sha256"]=digest(b["scene"]["direction_v238"])
class V238(unittest.TestCase):
    def test_unified_compile_both_aspects(self):
        for aspect in ("9:16","16:9"):
            s=spec238(aspect);a,e=compile_spec(s)
            self.assertEqual(e["visual_standard"],"flat_v2_3_8")
            self.assertEqual((a,e),compile_spec(s));validate_scene(e["beats"][0])
    def test_conflicting_compiled_data(self):
        s=spec238();one(s)["scene"]["semantic_plan"]={}
        with self.assertRaisesRegex(ValueError,"compiled"):compile_spec(s)
    def test_missing_clause(self):
        s=spec238();one(s)["clauses"]=[]
        with self.assertRaises(ValueError):compile_spec(s)
    def test_native_support_full_validator(self):
        for aspect in ("9:16","16:9"):
            b=built(aspect);s=b["scene"];l=make_layer({"category":"prop","asset":"native_support","id":"ground","role":"background","box":[12,74,76,5]},aspect,"flat_v2_3_8")
            s["layers"].insert(0,l)
            validate_scene(b)
            l["svg"]=l["svg"].replace('rx="5"','rx="6"')
            with self.assertRaisesRegex(ValueError,"support geometry"):validate_scene(b)
    def test_support_security(self):
        simple='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100"/></svg>'
        svg_subject(simple,supporting=True)
        with self.assertRaises(ValueError):svg_subject(simple)
        with self.assertRaises(ValueError):svg_subject(simple.replace("<rect","<script/><rect"),supporting=True)
    def test_critical_estimated_event_rejected(self):
        b=built();w=words_for(b)
        for x in w:x["alignment"]="estimated"
        with self.assertRaisesRegex(ValueError,"critical event"):schedules([b],w,[2])
        b["scene"]["direction_v238"]["clauses"]["c"]["critical"]=False
        _,warnings=schedules([b],w,[2]);self.assertTrue(warnings)
    def test_missing_direction_constraint(self):
        s=spec238();one(s)["clauses"][0]["constraints"]=[]
        with self.assertRaisesRegex(ValueError,"missing measurable"):compile_spec(s)
    def test_reference_instead_of_subject(self):
        s=spec238();one(s)["entities"]["particle"].update(role="reference",reference_reason="Generic arbitrary reference pin")
        with self.assertRaisesRegex(ValueError,"Action must target"):compile_spec(s)
    def test_direction_reversal(self):
        b=built();b["scene"]["behaviors"][0]["parameters"]["dy"]=-40
        with self.assertRaisesRegex(ValueError,"direction"):validate_semantics(b)
    def test_equal_rotation_contradiction_in_rendered_samples(self):
        b=built();s=b["scene"];d=s["direction_v238"]["clauses"]["c"];d["constraints"]=[{"kind":"equal_rotation","a":"particle","b":"vessel","tolerance":.03}]
        def p(deg):
            a=math.radians(deg)
            return {"matrix":[math.cos(a),math.sin(a),-math.sin(a),math.cos(a),0,0],"neutral":[10,10,60,60],"box":[10,10,60,60],"visible":True,"paint_hits":1}
        def data(n):return {"width":100,"height":100,"samples":[{"progress":t,"parts":{"assembly:particle":p(t*60),"assembly:container":p(t*n)}} for t in (0,.5,1)]}
        self.assertFalse(rendered_issues(b,data(60),{"e":[0,1]}))
        self.assertTrue(any("angular relationship" in x for x in rendered_issues(b,data(90),{"e":[0,1]})))
    def test_generic_state_rejected(self):
        s=spec238();one(s)["clauses"][0]["after"]="Updated standard box state after B00"
        with self.assertRaisesRegex(ValueError,"generic state"):compile_spec(s)
    def test_missing_review_matrix(self):
        e=compile_spec(spec238())[1]
        self.assertTrue(review_issues(e,{},Path("."),Path("."),{}))
    def test_no_fabricated_baseline(self):
        e=compile_spec(spec238())[1]
        self.assertIsNone(compare(None,e)["baseline"])
        self.assertEqual(compare(e,e)["baseline"],{"settle":1})
        f=copy.deepcopy(e);f["beats"][0]["text"]="Changed script"
        with self.assertRaisesRegex(ValueError,"identical"):compare(f,e)
    def test_periodic_geometry_not_bypassed_by_motion(self):
        a=built();b=copy.deepcopy(a); 
        # Change actual foreground shape, not colors or motion parameter.
        b["scene"]["layers"][0]["svg"]=b["scene"]["layers"][0]["svg"].replace('cx="50"','cx="51"')
        if b["scene"]["layers"][0]["svg"]==a["scene"]["layers"][0]["svg"]:
            b["scene"]["layers"][0]["svg"]=a["scene"]["layers"][0]["svg"].replace('</svg>','<circle cx="1" cy="1" r="1"/></svg>')
        self.assertTrue(repetition([a,b]*3))
    def test_new_environment_and_asset(self):
        from illustration_v238 import environment,artwork,ART
        from render_safety import validate_svg
        for aspect in ("9:16","16:9"):
            for name in ("residential_street","interior_hall","outdoor_path"):validate_svg(environment(name,aspect))
        for name in ART:svg_subject(artwork(name))
    def test_control_requires_same_audio(self):
        import json
        from sequence_v238 import compare_files
        e=compile_spec(spec238())[1]
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);ep=root/"episode.json";ep.write_text(json.dumps(e))
            a=root/"a.wav";b=root/"b.wav";a.write_bytes(b"fixture");b.write_bytes(b"different")
            with self.assertRaisesRegex(ValueError,"identical narration"):compare_files(ep,ep,a,b)
            b.write_bytes(a.read_bytes());self.assertEqual(compare_files(ep,ep,a,b)["status"],"comparable")
    def test_attachment_validates_actual_anchors(self):
        from creative_v238 import validate_attachments
        b=built();s=b["scene"];s["direction_v238"]["attachments"]=[{"child":"assembly:particle","parent":"assembly:container","child_anchor":[50,25],"parent_anchor":[50,25],"event":"e","tolerance":.01}]
        with self.assertRaises(ValueError):validate_attachments(s)
    def test_review_missing_or_malformed_record(self):
        from creative_v235 import CRITERIA
        e=compile_spec(spec238())[1]
        r={"v238_checks":{k:{"criterion":v,"status":"PASS","beat":e["beats"][0]["id"],"progress":.5,"expected":"Visible sediment particle descends","observed":None,"artifact":None,"sha256":"","reviewer_type":"independent_agent","severity":"none"} for k,v in CRITERIA.items()}}
        self.assertTrue(review_issues(e,r,Path("."),Path("."),{}))
    @unittest.skipUnless(os.environ.get("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_actual_v238_both_aspects(self):
        from render_2d import render_preview_frames
        from visual_quality import geometry_evidence
        for aspect in ("9:16","16:9"):
            b=built(aspect)
            with tempfile.TemporaryDirectory() as td:
                p=Path(td);audio_fixture(p,b,2);render_preview_frames([b],p,p/"frames",aspect,durations=[2])
                w,_=schedules([b],words_for(b),[2]);_,blocked=geometry_evidence([b],p/"frames",w)
                self.assertFalse(blocked,blocked)
