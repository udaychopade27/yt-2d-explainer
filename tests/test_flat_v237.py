"""Topic-independent action/authoring/QA regressions; never produce approval artifacts."""
import copy,os,tempfile,unittest,zipfile
from pathlib import Path
from test_flat_v236 import specimen
from episode_schema import digest
from test_flat_v22 import audio_fixture,words_for
from creative_v237 import bind,validate_scene,validate_episode,rendered_issues,repetition_issues
from cinematic import validate_scene as full_validate
from behavior_validation import track_values,evidence_issues
from voice_timing import schedules
from authoring_v237 import compile_spec
from asset_library import make_layer
from thumbnail_history_v235 import archive_gaps,collect

def fixture(aspect="9:16"):
    b=specimen(aspect);s=b["scene"];s["style"]="flat_v2_3_7"
    row={"clauses":{"c":{"family":"transport","trigger":"settle","before":"Particle near vessel top","after":"Particle descends toward base","representation":"diagram","context":"","timing":{"mode":"spoken","tail":.25,"reason":"Show descent across spoken verb"},"relationships":[]}},
         "claims":{c:{"source_url":"https://example.org/fixture","locator":"Fixture only","support":"Sediment descends in example","limitations":"Synthetic regression data only"} for c in b["claim_ids"]},"grounding":{},"shot_purpose":"Demonstrate particle descent within vessel"}
    bind({"beats":[b]},{"action_intent":{"script_sha256":digest([(b["id"],b["text"],b["claim_ids"])]),"beats":{b["id"]:row}}})
    return b
def rehash(b):
    s=b["scene"];s["action_intent_sha256"]=digest(s["action_intent"])
def author_spec(b):
    s=b["scene"];return {"episode":{"schema_version":2,"topic":"Particle motion","format":"short","target_seconds":50,"aspect":s["aspect"],"beats":[{k:v for k,v in b.items() if k!="scene"}]},
       "semantic_author":"fixture author","direction":s["creative_direction"],"story":s["narrative_story"],"beats":{b["id"]:{
       "semantic":s["semantic_plan"],"creative":s["creative_plan"],"editorial":s["editorial_shot"],"visual_story":s["visual_story"],"narrative":s["narrative_shot"],"intent":s["action_intent"],"scene":s}}}
class V237(unittest.TestCase):
    def test_full_contract_and_compiler(self):
        b=fixture();full_validate(b);spec=author_spec(b);a,e=compile_spec(spec)
        self.assertEqual(e["visual_standard"],"flat_v2_3_7");self.assertEqual((a,e),compile_spec(spec))
        del spec["beats"][b["id"]]["intent"]
        with self.assertRaises(ValueError):compile_spec(spec)
    def test_stale_and_wrong_action(self):
        b=fixture();r=b["scene"]["action_intent"]["clauses"]["c"];r["family"]="compression"
        with self.assertRaisesRegex(ValueError,"stale"):validate_scene(b)
        rehash(b)
        with self.assertRaisesRegex(ValueError,"incompatible"):validate_scene(b)
    def test_lexical_conflict_and_claims(self):
        b=fixture();b["scene"]["semantic_plan"]["clauses"][0]["phrase"]="Particles settle and rotate"
        with self.assertRaisesRegex(ValueError,"contextual"):validate_scene(b)
        b=fixture();b["scene"]["action_intent"]["claims"]={};rehash(b)
        with self.assertRaisesRegex(ValueError,"claim"):validate_scene(b)
    def test_spoken_duration_and_hold(self):
        b=fixture();w,_=schedules([b],words_for(b),[2]);self.assertAlmostEqual(w[0]["e"][0],.1);self.assertAlmostEqual(w[0]["e"][1],.3)
        with self.assertRaisesRegex(ValueError,"comprehension hold"):schedules([b],words_for(b),[6])
        b["scene"]["narrative_shot"]["hold_reason"]="Inspect settled particles before next concept"
        schedules([b],words_for(b),[6])
    def test_deform_transform_and_direction(self):
        b=fixture();s=b["scene"];t=s["behaviors"][0];t.update(kind="deform",parameters={"pivot":[50,25],"factors":[.55,1]})
        s["semantic_plan"]["clauses"][0]["behavior"]="deform";s["semantic_plan_sha256"]=digest(s["semantic_plan"])
        s["action_intent"]["clauses"]["c"]["family"]="compression";rehash(b)
        validate_scene(b);self.assertIn("scale(0.55 1)",track_values(s,1,{"e":[0,1]})[0]["transform"])
        t["parameters"]["factors"]=[1.5,1]
        with self.assertRaisesRegex(ValueError,"direction"):validate_scene(b)
    def test_relationship_evidence(self):
        b=fixture();r=b["scene"]["action_intent"]["clauses"]["c"];r["relationships"]=[{"a":"assembly:particle","b":"assembly:container","anchor_a":[0,0],"anchor_b":[0,0],"kind":"contact","when":"end","tolerance":.01}]
        part=lambda x:{"matrix":[1,0,0,1,x,0],"neutral":[x,0,x+10,10],"visible":True}
        data={"height":100,"width":100,"samples":[{"progress":1,"parts":{"assembly:particle":part(0),"assembly:container":part(0)}}]}
        self.assertFalse(rendered_issues(b,data,{"e":[0,1]}));data["samples"][0]["parts"]["assembly:particle"]=part(10)
        self.assertTrue(rendered_issues(b,data,{"e":[0,1]}))
    def test_cycle_and_reuse(self):
        b=fixture();c=copy.deepcopy(b);c["scene"]["behaviors"][0]["parameters"]["dy"]=35;c["id"]="other"
        self.assertTrue(repetition_issues([b,c]*3))
        with self.assertRaisesRegex(ValueError,"repeated"):validate_episode({"beats":[b,b]})
    def test_native_support(self):
        from xml.etree import ElementTree as ET
        from render_safety import validate_svg
        for aspect,ratio in (("9:16",9/16),("16:9",16/9)):
            l=make_layer({"category":"prop","asset":"native_support","id":"ground","role":"subject","box":[12,74,76,5]},aspect,"flat_v2_3_7")
            validate_svg(l["svg"]);vb=list(map(float,ET.fromstring(l["svg"]).get("viewBox").split()));self.assertAlmostEqual(vb[2]/vb[3],76/5*ratio)
    def test_incomplete_archive_diagnostic_not_approval(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);z=p/"old.zip"
            with zipfile.ZipFile(z,"w") as f:f.writestr("old/growth_v2/packaging.json",'[{"images":["assets/missing.png"]}]')
            self.assertEqual(len(archive_gaps(z)),1)
            with self.assertRaises(ValueError):collect([], [z],p/"new")
    @unittest.skipUnless(os.environ.get("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_actual_v237_both_formats(self):
        from render_2d import render_preview_frames
        from visual_quality import geometry_evidence
        for aspect in ("9:16","16:9"):
            b=fixture(aspect)
            with tempfile.TemporaryDirectory() as td:
                p=Path(td);audio_fixture(p,b,2);render_preview_frames([b],p,p/"frames",aspect,durations=[2])
                w,_=schedules([b],words_for(b),[2]);_,issues=geometry_evidence([b],p/"frames",w);self.assertFalse(issues,issues)
