"""Cross-topic structural regressions and browser evidence for V2.3.5."""
import copy,io,os,tempfile,unittest,zipfile
from pathlib import Path
from PIL import Image
from test_flat_v234 import fixture,with_tether
from test_flat_v22 import audio_fixture,words_for
from episode_schema import digest,load
from creative_v235 import bind,validate_scene,rendered_issues,diversity_issues,review_issues,CRITERIA
from cinematic import validate_scene as validate_full
from visual_quality import distance
from thumbnail_history_v235 import fingerprint,duplicate,collect
from asset_library import catalog,make_layer
from tether import validate_tethers,evidence

def new_fixture(aspect="9:16"):
    b=fixture(aspect);s=b["scene"];s["style"]="flat_v2_3_5"
    c=s["semantic_plan"]["clauses"][0]
    ob={"phrase":c["phrase"],"depictions":{e:{"asset":"custom","recognition":e,"representation":"symbol"} for e in c["entities"]},"observable_action":"Particle settles","observable_result":"Particle lower in container","evidence_parts":list(s["entity_parts"].values())}
    row={"clauses":{c["id"]:ob},"shot_parts":[s["editorial_shot"]["focal"]],"reuse":""}
    bind({"beats":[b]},{"visual_story_plan":{"script_sha256":digest([(b["id"],b["text"],b["claim_ids"])]),"beats":{b["id"]:row}}})
    return b

class V235(unittest.TestCase):
    def test_obligations_and_stale_plan(self):
        b=new_fixture();validate_full(b)
        s=b["scene"];s["visual_story"]["clauses"]["c"]["evidence_parts"]=[]
        with self.assertRaisesRegex(ValueError,"stale"):validate_full(b)
        s["visual_story_sha256"]=digest(s["visual_story"])
        with self.assertRaisesRegex(ValueError,"Missing clause"):validate_full(b)
    def test_mismatching_catalog_proxy(self):
        b=new_fixture();s=b["scene"]
        row=s["visual_story"]["clauses"]["c"]
        next(iter(row["depictions"].values()))["asset"]="prop/pump"
        s["visual_story_sha256"]=digest(s["visual_story"])
        with self.assertRaisesRegex(ValueError,"asset does not match"):validate_full(b)
    def test_shot_requires_distinct_geometry(self):
        b=new_fixture();s=b["scene"];s["editorial_shot"]["kind"]="cutaway";s["editorial_shot_sha256"]=digest(s["editorial_shot"])
        with self.assertRaisesRegex(ValueError,"distinct visible parts"):validate_scene(b)
    def test_visible_evidence_at_event(self):
        b=new_fixture();s=b["scene"];p=s["entity_parts"];sample={x:{"visible":True,"painted":True,"box":[5,5,25,25]} for x in p.values()}
        data={"width":100,"height":100,"samples":[{"progress":.5,"parts":sample}]}
        self.assertEqual(rendered_issues(b,data,{"e":[.4,.6]}),[])
        sample[p["particle"]]["visible"]=False
        self.assertTrue(rendered_issues(b,data,{"e":[.4,.6]}))
    def test_four_cycle_and_static(self):
        b=new_fixture();beats=[{**b,"id":str(i)} for i in range(8)]
        frames=[Image.new("RGB",(32,32),c) for c in ("red","green","blue","white")]*2
        self.assertTrue(any("4-shot" in x for x in diversity_issues(beats,frames,distance)))
        self.assertTrue(any("consecutive" in x for x in diversity_issues(beats,[frames[0]]*8,distance)))
        self.assertFalse(diversity_issues(beats[:4],frames[:4],distance))
    def test_fixed_review_criteria(self):
        b=new_fixture();r={"checks":{k:{"criterion":v,"status":"PASS","observations":[{"project":"fixture","timestamp":"0s","finding":"fixture"}]} for k,v in CRITERIA.items()},"shot_reviews":{b["id"]:{"kind":"payoff","matches_intent":True,"no_proxy":True,"evidence":"fixture"}}}
        self.assertFalse(review_issues({"beats":[b]},r))
        r["checks"]["CR-11"]["criterion"]="thumbnail_clarity"
        self.assertTrue(review_issues({"beats":[b]},r))
    def test_native_environment_and_catalog(self):
        from render_safety import validate_svg
        from visual_contract import parts
        from illustration_v235 import PROFILES
        for name in catalog()["v235_illustrations"]:
            l=make_layer({"category":"prop","asset":name,"id":"x","role":"subject","box":[10,10,80,80]},"16:9","flat_v2_3_5")
            validate_svg(l["svg"]);self.assertTrue({f"x:{v}" for v in PROFILES[name]}<=parts({"layers":[l]}).keys())
        for aspect in ("9:16","16:9"):
            art=[make_layer({"category":"environment","asset":name,"id":"bg","role":"background","box":[0,0,100,100]},aspect,"flat_v2_3_5")["svg"] for name in catalog()["v235_environments"]]
            self.assertEqual(len(art),len(set(art)))
            for im in art:validate_svg(im)
    def test_archive_history_and_corrobation(self):
        data=io.BytesIO();Image.new("RGB",(64,64),"navy").save(data,format="PNG");raw=data.getvalue()
        a=fingerprint(raw);b={**a,"sha256":"0"*64,"foreground":"f"*16}
        self.assertTrue(duplicate(a,a));self.assertFalse(duplicate(a,b))
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);z=p/"old.zip"
            with zipfile.ZipFile(z,"w") as archive:
                archive.writestr("projects/old/growth_v2/packaging.json",'[{"images":["assets/a.png"]}]')
                archive.writestr("projects/old/assets/a.png",raw)
            doc=collect([], [z],p/"new")
            self.assertEqual(doc["sources"][0]["sha256"],a["sha256"])
    def test_tether_marker_evidence(self):
        b=with_tether(new_fixture());s=b["scene"];l=next(x for x in s["layers"] if x["id"]=="assembly")
        l["svg"]=l["svg"].replace("</svg>",'<circle data-visual-part="marker" cx="50" cy="25" r="3" fill="#fff"/></svg>')
        t=s["tethers"][0];t["markers"]={"b":"assembly:marker"};validate_tethers(s)
        sample={"assembly:cord":{"visible":True,"tether_ends":[[50,5],[50,25]]},"assembly:container":{"visible":True,"box":[5,5,95,95],"anchors":{"assembly:cord:a":[50,5]}},"assembly:particle":{"visible":True,"box":[40,15,60,35],"anchors":{"assembly:cord:b":[50,25]}},"assembly:marker":{"visible":True,"marker_center":[50,25]}}
        self.assertEqual(evidence(s,sample,100,100),[])
        sample["assembly:marker"]["marker_center"]=[25,25]
        self.assertTrue(evidence(s,sample,100,100))
    @unittest.skipUnless(os.environ.get("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_actual_v235_tether_marker_both_formats(self):
        from render_2d import render_preview_frames
        from visual_quality import geometry_evidence
        from voice_timing import schedules
        for aspect in ("9:16","16:9"):
            b=with_tether(new_fixture(aspect));s=b["scene"];l=next(x for x in s["layers"] if x["id"]=="assembly")
            l["svg"]=l["svg"].replace("</svg>",'<circle data-visual-part="marker" cx="50" cy="25" r="2" fill="#fff"/></svg>')
            s["tethers"][0]["markers"]={"b":"assembly:marker"};validate_full(b)
            with tempfile.TemporaryDirectory() as td:
                p=Path(td);audio_fixture(p,b,2);render_preview_frames([b],p,p/"frames",aspect,durations=[2])
                w,_=schedules([b],words_for(b),[2])
                g=load(p/"frames/geometry_000.json")
                self.assertNotEqual(g["samples"][0]["parts"]["assembly:marker"]["marker_center"],g["samples"][-1]["parts"]["assembly:marker"]["marker_center"])
                _,blocked=geometry_evidence([b],p/"frames",w);self.assertFalse(blocked,blocked)
