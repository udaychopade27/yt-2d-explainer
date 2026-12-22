"""Offline cinematic validation, previews, thumbnail regressions."""
import copy, os, sys, tempfile, unittest, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/".agents/skills/yt-2d-explainer/scripts"))
from cinematic import validate_scene, storyboard, asset_paths, TEMPLATE
from episode_schema import validate, digest, save, load
from render_safety import preview_key
from release_manifest import sha
from visual_quality import motion_report, write_motion, audit_visual
from thumbnail_quality import audit_sources, compose, audit_outputs
from packaging import render_variants, audit_exports

def fixture():
    svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path fill="#f2b23e" d="M5 55 L90 35 L95 50 L10 70 Z"/><polygon fill="#38bdf8" points="42,95 55,50 70,95"/></svg>'
    return {"id":"b001","text":"A lever pivots around a support.","visual_type":"CINEMATIC","claim_ids":["c"],
            "scene":{"subject":"Lever","environment":"Workshop","shot":"mechanism","action":"Lever rotates","visual_intent":"Show physical lever movement","continuity":"Same workshop","transition":"cut",
                     "camera":[{"t":0},{"t":1}],"layers":[{"id":"lever","role":"subject","kind":"svg","svg":svg,"box":[10,15,80,60],"keyframes":[{"t":0,"rotation":-20},{"t":1,"rotation":20,"x":8}]}]}}
def episode(b=None):
    return {"schema_version":2,"topic":"Levers","format":"short","target_seconds":45,"aspect":"9:16","render_profile":"cinematic_v2","beats":[b or fixture()]}
def artwork(path,kind):
    im=Image.new("RGB",(400,300),["#142a45","#3c1230","#163c26","#b37426"][kind])
    d=ImageDraw.Draw(im)
    if kind==0: d.polygon([(20,280),(120,20),(350,280)],fill="#f2b23e")
    elif kind==1: d.ellipse((30,30,250,260),fill="#38bdf8")
    elif kind==2: d.rectangle((160,30,380,270),fill="#f4f4fa")
    else: d.polygon([(5,10),(395,10),(200,280)],fill="#28496c")
    im.save(path)
class Cinematic(unittest.TestCase):
    def test_contract(self):
        e=episode(); self.assertEqual(validate(e),e)
        self.assertEqual(storyboard(e)["status"],"needs_editor_and_assets")
        for change in ("textcard","badtime","tiny","missing_subject"):
            b=fixture(); l=b["scene"]["layers"][0]
            if change=="textcard": l["svg"]='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10"/><text>Text</text></svg>'
            elif change=="badtime": l["keyframes"]=[{"t":1},{"t":0}]
            elif change=="tiny": l["box"]=[0,0,2,2]
            else: l["role"]="effect"
            with self.subTest(change=change),self.assertRaises(ValueError): validate(episode(b))
        e.pop("render_profile")
        with self.assertRaises(ValueError): validate(e)
    def test_particles_only_effects(self):
        b=fixture()
        layer={"id":"bubbles","kind":"particles","role":"effect","box":[0,0,100,100],"keyframes":[{"t":0},{"t":1}],
               "particles":{"count":12,"seed":42,"color":"#38bdf8","size":1,"dx":0,"dy":-40},"pivot":[20,50]}
        b["scene"]["layers"].append(layer); validate_scene(b)
        layer["particles"]["count"]=81
        with self.assertRaises(ValueError): validate_scene(b)
        layer["particles"]["count"]=12;layer["role"]="subject"
        with self.assertRaises(ValueError): validate_scene(b)
    def test_assets_and_fingerprints(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); b=fixture(); l=b["scene"]["layers"][0]; l.update(kind="image",asset="art.png"); l.pop("svg")
            with self.assertRaises(ValueError): validate_scene(b,p)
            artwork(p/"art.png",0); validate_scene(b,p)
            self.assertEqual(asset_paths([b]),{"art.png"})
            key=preview_key([b],p,"9:16",TEMPLATE)
            artwork(p/"art.png",1)
            self.assertNotEqual(key,preview_key([b],p,"9:16",TEMPLATE))
            l["asset"]="../outside.png"
            with self.assertRaises(ValueError): validate_scene(b,p)
    def test_motion_and_review_staleness(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); e=episode(); folder=p/"renders/beats_9x16"; folder.mkdir(parents=True)
            for i in range(3): artwork(folder/f"motion_000_{i}.png",i)
            report=write_motion(e["beats"],folder,"key")
            self.assertEqual(report["blocked"],[])
            review={k:True for k in ("approved","storytelling","meaningful_motion","caption_safe","continuity","factual_visuals","thumbnail_promise","mobile_readability")}
            save(p/"growth_v2/visual_review.json",{**review,"reviewer":"fixture","episode_sha256":digest(e),"motion_manifest_sha256":sha(folder/"motion_manifest.json")})
            self.assertEqual(audit_visual(e,p,"key"),[])
            artwork(folder/"motion_000_0.png",3)
            self.assertIn("Motion preview stale or changed",audit_visual(e,p,"key"))
            for i in range(3): Image.new("RGB",(400,300)).save(folder/f"motion_000_{i}.png")
            self.assertTrue(motion_report(e["beats"],folder)["blocked"])
    def test_thumbnail_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for i in range(4): artwork(p/f"{i}.png",i)
            vs=[{"title":f"Test {i}","concept":f"Concept {i}","promise":"Explain","thumbnail_text":f"LEVER {i}","layout":l,"images":a} for i,(l,a) in enumerate([("single",["0.png"]),("split",["1.png","2.png"]),("diagram",["3.png"])])]
            self.assertEqual(audit_sources(vs,p),[])
            import shutil
            font=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
            if font.exists():
                shutil.copyfile(font,p/"font.ttf")
                paths=render_variants(vs,p,p/"growth_v2/thumbnails",p/"font.ttf",cinematic=True)
                self.assertEqual(audit_exports(vs,p,cinematic=True),[])
                self.assertEqual(audit_outputs(paths),[])
            vs[1]["images"][1]="1.png"
            self.assertTrue(audit_sources(vs,p))

if __name__=="__main__": unittest.main()
