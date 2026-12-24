"""Reusable positive/negative contracts and real browser checks, not pilots or approvals."""
import copy,os,tempfile,unittest
from pathlib import Path
from test_flat_v233 import specimen333
from test_flat_v22 import audio_fixture,words_for
from episode_schema import digest,load
from cinematic import validate_scene
from creative_v234 import bind,validate_episode,review_issues,repetition_issues,SCORES,CHECKS
from part_quality import issues_for_sample,check_beat,caption_progresses
from behavior_validation import track_values,evidence_issues
from asset_library import make_layer,catalog
from character_v234 import actor
from tether import validate_tethers,evidence
from PIL import Image

def fixture(aspect="9:16"):
    b=specimen333(aspect);s=b["scene"];s["style"]="flat_v2_3_4"
    d={"objective":"Show settling relative to the vessel","audience":"Curious learners","tone":"Calm","style":"Editorial cutaway","palette":["#123456","#234567","#ABCDEF","#FEDCBA"],"mode":"mechanism","hook":"What moves?","payoff":"Visible sediment","characters":{}}
    shot={"kind":"payoff","chapter":"settling","world":"vessel","focal":"assembly:particle","depth":"diagram","purpose":"Reveal density effect","new_information":"Particle lowers","transition_reason":"Show final state","state_in":{"particle":"above"},"state_out":{"particle":"below"},"continuity_break":"","composition_reason":"Only the vessel is relevant","characters":{},"grounded":[]}
    ep={"beats":[b]};bind(ep,{"direction_plan":{"script_sha256":digest([(b["id"],b["text"],b["claim_ids"])]),"direction":d,"shots":{b["id"]:shot}}})
    return b

def rehash(b):
    s=b["scene"]
    for k,h in (("semantic_plan","semantic_plan_sha256"),("creative_plan","creative_plan_sha256"),("editorial_shot","editorial_shot_sha256"),("creative_direction","direction_sha256")):
        s[h]=digest(s[k])

def with_tether(b):
    s=b["scene"];layer=next(l for l in s["layers"] if l["id"]=="assembly")
    layer["svg"]=layer["svg"].replace("</svg>",'<line data-visual-part="cord" x1="50" y1="5" x2="50" y2="25" stroke="#fff" stroke-width="2"/></svg>')
    s["tethers"]=[{"line":"assembly:cord","a":{"part":"assembly:container","point":[50,5]},"b":{"part":"assembly:particle","point":[50,25]},"tolerance":.005}]
    return b

class V234(unittest.TestCase):
    def test_phase1_real_part_bounds(self):
        s=fixture()["scene"];sample={p:{"visible":True,"box":[20,20,80,70]} for p in s["entity_parts"].values()}
        self.assertFalse(issues_for_sample(s,sample,100,100,[0,.8,1,1]))
        sample["assembly:container"]["box"]=[20,20,80,90]
        self.assertTrue(any("caption" in x for x in issues_for_sample(s,sample,100,100,[0,.8,1,1])))
        sample["assembly:container"]["box"]=[-10,20,80,90]
        self.assertTrue(any("viewport" in x for x in issues_for_sample(s,sample,100,100)))
        self.assertEqual(caption_progresses(.1,1),[.15,.4,.65,.9])
    def test_phase1_tether_contract(self):
        s=with_tether(fixture())["scene"];validate_tethers(s)
        sample={"assembly:cord":{"visible":True,"tether_ends":[[50,5],[50,25]]},
                "assembly:container":{"visible":True,"box":[5,5,95,95],"anchors":{"assembly:cord:a":[50,5]}},
                "assembly:particle":{"visible":True,"box":[40,15,60,35],"anchors":{"assembly:cord:b":[50,25]}}}
        self.assertFalse(evidence(s,sample,100,100))
        sample["assembly:cord"]["tether_ends"][1]=[50,70]
        self.assertTrue(evidence(s,sample,100,100))
        s["tethers"][0]["line"]="assembly:container"
        with self.assertRaises(ValueError):validate_tethers(s)
    def test_phase1_cli_exclusive(self):
        import subprocess,sys
        path=Path(__file__).resolve().parents[1]/".agents/skills/yt-2d-explainer/scripts/render_2d.py"
        p=subprocess.run([sys.executable,str(path),"missing","--sync-script","--preview-only"],capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0);self.assertIn("standalone",p.stderr)
    def test_phase2_direction_locked(self):
        b=fixture();validate_scene(b)
        b["scene"]["creative_direction"]["tone"]="changed"
        with self.assertRaisesRegex(ValueError,"stale"):validate_scene(b)
        b=fixture();b["scene"]["creative_direction"]["mode"]="character";rehash(b)
        with self.assertRaisesRegex(ValueError,"character bible"):validate_scene(b)
    def test_phase3_catalog(self):
        from visual_contract import parts
        from cinematic import svg_subject
        from illustration_v234 import PROFILES
        for name in catalog()["v234_illustrations"]:
            l=make_layer({"category":"prop","asset":name,"id":"a","role":"subject","box":[10,10,80,80]},"16:9","flat_v2_3_4")
            svg_subject(l["svg"]);self.assertTrue({f"a:{x}" for x in PROFILES[name]}<=parts({"layers":[l]}).keys())
    def test_phase3_reject_label_without_geometry(self):
        b=fixture();s=b["scene"]
        s["creative_plan"]["art"]["particle"].update(form="illustration",profile="computer",components={"screen":"assembly:container","keyboard":"assembly:particle"})
        rehash(b)
        with self.assertRaises(ValueError):validate_scene(b)
    def test_phase4_environment_and_composition(self):
        from xml.etree import ElementTree as ET
        for aspect in ("9:16","16:9"):
            for name in catalog()["v234_environments"]:
                l=make_layer({"category":"environment","asset":name,"id":"bg","role":"background","box":[0,0,100,100]},aspect,"flat_v2_3_4")
                vb=ET.fromstring(l["svg"]).get("viewBox").split();self.assertAlmostEqual(float(vb[2])/float(vb[3]),9/16 if aspect=="9:16" else 16/9)
        b=fixture();b["scene"]["editorial_shot"]["depth"]="layered";rehash(b)
        with self.assertRaisesRegex(ValueError,"Layered composition"):validate_scene(b)
        b=fixture();b["scene"]["editorial_shot"]["grounded"]=["assembly:particle"];rehash(b)
        with self.assertRaisesRegex(ValueError,"contact evidence"):validate_scene(b)
    def test_phase5_rig_and_identity(self):
        d={"id":"person","skin":"#A67551","hair":"#2A201A","shirt":"#338899","trousers":"#24334A","hair_style":"curly","proportion":"adult"}
        a=actor(d,"happy");b=actor(d,"concerned")
        self.assertNotEqual(a,b)
        from render_safety import validate_svg
        validate_svg(a);self.assertIn('data-rig-joint="left_elbow"',a)
        l=make_layer({"category":"character","asset":"actor","id":"actor","role":"subject","box":[10,10,80,80],"options":{"identity":d,"expression":"happy"}},"9:16","flat_v2_3_4")
        self.assertEqual(l["svg"],a);self.assertEqual(l["character_identity"],d)
        with self.assertRaises(ValueError):actor({**d,"skin":"url(evil)"})
    def test_phase6_disappearance(self):
        b=fixture();s=b["scene"]
        b["text"]="Particles disappear in the vessel."
        p=s["semantic_plan"];p["narration_sha256"]=digest(b["text"]);p["clauses"][0].update(phrase=b["text"],behavior="conceal",initial="Visible particles",result="Particle no longer visible")
        s["graph"]["events"][0]["phrase"]="disappear";s["visual_contract"]["coverage"][0]["phrase"]=b["text"]
        s["creative_plan"]["narration_sha256"]=digest(b["text"])
        s["behaviors"][0].update(kind="conceal",parameters={"from":1,"to":0})
        s["causal_checks"]=[];rehash(b);validate_scene(b)
        self.assertEqual(track_values(s,.2,{"e":[0,1]})[0]["opacity"],.8)
        def frame(visible):return {"visible":visible,"neutral":[5,5,10,10],"matrix":[1,0,0,1,0,0]}
        samples=[{"progress":t,"parts":{"assembly:particle":frame(t==0),"assembly:container":frame(True)}} for t in (0,1)]
        self.assertFalse(evidence_issues(s,samples,{"e":[0,1]},100,100))
        s["semantic_plan"]["clauses"][0]["behavior"]="reveal";s["behaviors"][0].update(kind="reveal",parameters={"from":0,"to":1});rehash(b)
        with self.assertRaisesRegex(ValueError,"Disappearance"):validate_scene(b)
    def test_phase7_recurrence_and_continuity(self):
        b=fixture();beats=[copy.deepcopy(b) for _ in range(4)]
        for i,v in enumerate(beats):v["id"]=str(i)
        from visual_quality import distance
        a=Image.new("RGB",(32,32),"red");c=Image.new("RGB",(32,32),"blue")
        self.assertTrue(repetition_issues(beats,[a,c,a,c],distance))
        self.assertFalse(repetition_issues(beats,[a,c,a,Image.new("RGB",(32,32),"green")],distance))
        p=copy.deepcopy(b);p["id"]="next";p["scene"]["editorial_shot"]["state_in"]={"particle":"above"};rehash(p)
        with self.assertRaisesRegex(ValueError,"discontinuity"):validate_episode({"beats":[b,p]})
    def test_phase9_creative_review_is_fail_closed(self):
        b=fixture();ep={"beats":[b]};self.assertTrue(review_issues(ep,{}))
        r={"checks":{k:{"status":"PASS","evidence":"fixture, not approval"} for k in CHECKS},"creative_scores":{k:10 for k in SCORES},"muted_review":True,"audio_review":True,"human_review":True,"high_severity_defects":[]}
        self.assertFalse(review_issues(ep,r));r["checks"]["CR-12"]["status"]="NOT_TESTED"
        self.assertTrue(review_issues(ep,r))
    @unittest.skipUnless(os.environ.get("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_phase10_actual_tethers_and_geometry_both_formats(self):
        from render_2d import render_preview_frames
        from visual_quality import geometry_evidence
        from voice_timing import schedules
        for aspect in ("9:16","16:9"):
            b=with_tether(fixture(aspect));validate_scene(b)
            with tempfile.TemporaryDirectory() as td:
                p=Path(td);audio_fixture(p,b,2)
                render_preview_frames([b],p,p/"frames",aspect,durations=[2])
                windows,_=schedules([b],words_for(b),[2])
                _,blocked=geometry_evidence([b],p/"frames",windows);self.assertFalse(blocked,blocked)
                g=load(p/"frames/geometry_000.json")
                self.assertNotEqual(g["samples"][0]["parts"]["assembly:cord"]["tether_ends"][1],g["samples"][-1]["parts"]["assembly:cord"]["tether_ends"][1])
                self.assertFalse(check_beat(b,g,0,2,[(0.25,[0,.9,1,1])],windows[0])[0])

    def test_phase8_thumbnail_protection(self):
        from thumbnail_quality import check_rendered_protection
        b=fixture();s=b["scene"]
        sample={"parts":{v:{"visible":True,"box":[100,150,700,800]} for v in s["entity_parts"].values()}}
        check_rendered_protection(s,sample,(1000,1000),[.05,.1,.7,.75])
        with self.assertRaisesRegex(ValueError,"omits actual"):
            check_rendered_protection(s,sample,(1000,1000),[.2,.2,.4,.4])

    def test_phase10_script_first_multiple_topics(self):
        from creative_v234 import brief
        for text in ("A kettle boils water.","A student practices a new habit.","A satellite transmits data."):
            b={"id":"b","text":text,"claim_ids":["C"]}
            r=brief({"beats":[b]});self.assertEqual(r["shots"][0]["narration"],text)
            self.assertEqual(r["script_sha256"],digest([("b",text,["C"])]))
            self.assertIn("character",r["modes"])

    def test_phase5_actor_scene_integrated(self):
        b=self.actor_fixture("9:16");validate_scene(b)
        b["scene"]["layers"][-1]["character_identity"]["shirt"]="#000000"
        with self.assertRaisesRegex(ValueError,"character design"):validate_scene(b)

    @staticmethod
    def actor_fixture(aspect):
        b=fixture(aspect);s=b["scene"];b["text"]="The learner reaches."
        d={"id":"learner","skin":"#A67551","hair":"#2A201A","shirt":"#338899","trousers":"#24334A","hair_style":"curly","proportion":"adult"}
        a=make_layer({"category":"character","asset":"actor","id":"learner","role":"subject","box":[20,10,60,62],"rig":"reach","options":{"identity":d,"expression":"concerned"}},aspect,"flat_v2_3_4")
        s["layers"]=[s["layers"][0],a]
        s["graph"]={"entities":{"learner":"The learner"},"events":[{"id":"e","phrase":"reaches","action":"Reach","result":"Extended arm","layers":["learner"],"seconds":.4}]}
        from visual_contract import PROFILES
        s["visual_contract"]["assemblies"]=[{"profile":"person","description":"Articulated learner","parts":{p:"learner:"+p for p in PROFILES["person"]}}]
        s["visual_contract"]["coverage"][0]["phrase"]=b["text"]
        p=s["semantic_plan"];p.update(narration_sha256=digest(b["text"]),entities={"arm":"Learner arm","torso":"Learner torso"},clauses=[{"id":"c","phrase":b["text"],"entities":["arm","torso"],"behavior":"act","subject":"arm","reference":"torso","initial":"Arm relaxed","result":"Arm extends"}])
        s["entity_parts"]={"arm":"learner:left_arm","torso":"learner:torso"}
        s["behaviors"]=[{"clause":"c","event":"e","kind":"act","subject":"learner:left_arm","reference":"learner:torso","parameters":{"gesture":"reach","min_fraction":.005}}];s["causal_checks"]=[]
        c=s["creative_plan"];c.update(narration_sha256=digest(b["text"]),mentions={"learner":{"entity":"arm"}},art={k:{"form":"symbol","recognition_cue":k,"review_reason":"Tagged part of canonical humanoid actor"} for k in p["entities"]},outcomes={"c":{"entities":["arm","torso"],"observable_result":"Arm extends"}})
        s["creative_direction"].update(mode="character",characters={"learner":d})
        s["editorial_shot"].update(focal="learner:left_arm",characters={"learner":{"emotion":"concerned","action":"Reach forward","gesture":"reach","phrase":"reaches"}})
        rehash(b);return b

    @unittest.skipUnless(os.environ.get("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_phase5_actor_rendered_gesture(self):
        from render_2d import render_preview_frames
        from visual_quality import geometry_evidence
        from voice_timing import schedules
        b=self.actor_fixture("9:16");validate_scene(b)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);audio_fixture(p,b,2)
            render_preview_frames([b],p,p/"frames","9:16",durations=[2])
            windows,_=schedules([b],words_for(b),[2])
            _,blocked=geometry_evidence([b],p/"frames",windows);self.assertFalse(blocked,blocked)
