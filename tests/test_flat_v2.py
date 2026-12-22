"""Offline V2.1 scene construction, cost, crop and quality checks."""
import copy, tempfile, unittest
from pathlib import Path
from test_cinematic import episode, fixture, artwork
from episode_schema import digest, validate
from flat_v2 import build, scene_from_spec
from asset_library import catalog, make_layer
from cinematic import validate_scene
from flat_quality import structural_warnings, crop_issues
from asset_inventory import request_status

def spec():
    return {"subject":"Workshop presenter","environment":"Workshop","action":"Presenter points to lever","visual_intent":"Explain a physical model","continuity":"Same presenter","shot":"mechanism","transition":"cut","camera":[{"t":0},{"t":1}],"layers":[
        {"id":"room","category":"environment","asset":"workshop","role":"background","box":[0,0,100,100]},
        {"id":"person","category":"character","asset":"person","role":"subject","box":[8,16,38,48],"motion":"approach","rig":"reach","options":{"expression":"concerned","pose":"reach"}},
        {"id":"lever","category":"prop","asset":"lever","role":"subject","box":[47,25,50,45],"motion":"rotate","pivot":[50,71]},
        {"id":"wind","category":"effect","asset":"wind","role":"effect","box":[48,12,42,20],"motion":"flow"}]}
def flat_beat(aspect):
    return {**fixture(),"scene":scene_from_spec(spec(),aspect)}

class FlatV2(unittest.TestCase):
    def test_catalog_all_assets(self):
        for aspect in ("9:16","16:9"):
            for category,assets in catalog()["assets"].items():
                for name in assets:
                    with self.subTest(aspect=aspect,category=category,name=name):
                        s=spec()
                        role="background" if category=="environment" else "effect" if category=="effect" else "subject"
                        l=make_layer({"category":category,"asset":name,"id":"extra","role":role,"box":[0,0,100,100]},aspect)
                        s["layers"]=[spec()["layers"][1],l]
                        # materialized layer can coexist with author-controlled raw SVG.
                        validate_scene({"scene":scene_from_spec(s,aspect)})
    def test_build_preserves_narration_and_claims(self):
        original=episode(); before=copy.deepcopy(original)
        data=build(original,{"episode_sha256":digest(original),"beats":{original["beats"][0]["id"]:spec()}})
        self.assertEqual(original,before);self.assertEqual(data["visual_standard"],"flat_v2_1")
        self.assertEqual(data["beats"][0]["text"],original["beats"][0]["text"])
        self.assertEqual(data["beats"][0]["claim_ids"],original["beats"][0]["claim_ids"])
        self.assertEqual(validate(data),data)
        with self.assertRaises(ValueError): build(original,{"episode_sha256":"stale","beats":{}})
    def test_native_cropping(self):
        l={"role":"background","box":[0,0,100,100]}
        self.assertTrue(crop_issues(l,(1600,900),"9:16"))
        l["protected_box"]=[.4,.2,.2,.6]
        self.assertFalse(crop_issues(l,(1600,900),"9:16"))
        l["protected_box"]=[0,.2,.2,.6]
        self.assertTrue(crop_issues(l,(1600,900),"9:16"))
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);artwork(p/"art.png",0)
            b=flat_beat("9:16");b["scene"]["layers"][0]={"id":"bg","kind":"image","role":"background","asset":"art.png","box":[0,0,100,100],"keyframes":[{"t":0},{"t":1}]}
            with self.assertRaises(ValueError): validate_scene(b,p)
            b["scene"]["layers"][0]["fit"]="contain";validate_scene(b,p)
    def test_rig_integrity(self):
        b=flat_beat("9:16"); l=b["scene"]["layers"][1];l["svg"]=l["svg"].replace("data-part=\"head\"","data-part=\"fake\"")
        with self.assertRaises(ValueError): validate_scene(b)
    def test_warn_particle_only_motion_and_repetition(self):
        b=flat_beat("9:16"); b["scene"]["layers"][1]["rig"]="idle"
        for layer in b["scene"]["layers"]:
            if layer["role"]=="subject": layer["keyframes"]=[{"t":0},{"t":1}]
        warnings=structural_warnings([b,b,b])
        self.assertTrue(any("primary-subject" in w for w in warnings))
        self.assertTrue(any("repeated background" in w for w in warnings))
    def test_queue_resume_without_paid_calls(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); q=[{"path":"one.png"},{"path":"two.png"}]
            self.assertEqual(request_status(q,p)["pending"],2)
            artwork(p/"one.png",0)
            self.assertEqual(request_status(q,p)["pending"],1)
            self.assertEqual(request_status(q,p)["paid_provider_calls"],0)
            with self.assertRaises(ValueError): request_status([{"path":"one.png","paid_allowed":True}],p)
    def test_thumbnail_protected_crop(self):
        from thumbnail_quality import audit_sources
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); artwork(p/"one.png",0); artwork(p/"two.png",1)
            v={"images":["one.png","two.png"],"layout":"split","protected_boxes":[[0,.1,.2,.5],[.4,.2,.2,.4]]}
            self.assertTrue(any("clips protected" in i for i in audit_sources([v],p)))
    def test_caption_style(self):
        from render_2d import write_ass_captions
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"captions.ass"; write_ass_captions([{"line":0,"w":"Lever","s":0,"e":.4}],p,"9:16",flat=True)
            self.assertIn("Inter,82",p.read_text())
            self.assertIn(",1,6,0,2,",p.read_text())

if __name__=="__main__": unittest.main()
