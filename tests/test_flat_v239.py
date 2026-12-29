"""Reusable V2.3.9 contracts and actual browser clipping regression."""
import copy, os, unittest
from pathlib import Path
from test_flat_v238 import spec238, one
from episode_schema import digest
from authoring_v239 import compile_spec
from creative_v239 import rendered_issues, sequence_issues, verify_analysis
from creative_audit_v239 import weighted,issues as review_issues,MINIMA
from validation_v239 import aggregate
from asset_library import make_layer
from cinematic import svg_subject

def source(aspect="9:16"):
    s=spec238(aspect); b=s["episode"]["beats"][0]; r=one(s); c=r["clauses"][0]
    a={"script_sha256":digest([(b["id"],b["text"],b["claim_ids"])]),"beats":{b["id"]:{"narration_sha256":digest(b["text"]),"obligations":[{"id":"independent","phrase":c["phrase"],"kind":"action","entities":c["entities"],"evidence":"Particle moves downward inside the visible vessel","clause":c["id"]}],"unsplit_reason":""}}}
    r["storyboard"]={"start":"Particle suspended near the top of the vessel","change":"Particle moves toward the stationary vessel base","end":"Particle now sits visibly closer to the vessel floor","focus":r["shot"]["focal"],"reason":"Keep the whole vessel and particle in clear view","feature_parts":{k:[v["part"]] for k,v in r["entities"].items()}}
    return s,a

class V239(unittest.TestCase):
    def test_compile_both_aspects(self):
        for aspect in ("9:16","16:9"):
            s,a=source(aspect);_,ep=compile_spec(s,a)
            self.assertEqual(ep["visual_standard"],"flat_v2_3_9")
            self.assertEqual(ep,compile_spec(s,a)[1])
    def test_missing_analysis(self):
        s,a=source();a["beats"]={}
        with self.assertRaises(ValueError):compile_spec(s,a)
    def test_mismatched_narration(self):
        s,a=source();next(iter(a["beats"].values()))["obligations"][0]["phrase"]="different narration"
        with self.assertRaises(ValueError):compile_spec(s,a)
    def test_unjustified_compound(self):
        words="A rises and B rotates"
        c={"id":"one","phrase":words,"entities":["a","b"]}
        a={"narration_sha256":digest(words),"obligations":[{"id":"1","kind":"action","phrase":words,"entities":["a","b"],"clause":"one","evidence":"Both objects appear within the same demonstration"}],"unsplit_reason":""}
        with self.assertRaises(ValueError):verify_analysis(words,a,[c])
    def test_split_compound(self):
        words="A rises and B rotates"
        c=[{"id":"one","phrase":"A rises","entities":["a"]},{"id":"two","phrase":"and B rotates","entities":["b"]}]
        a={"narration_sha256":digest(words),"obligations":[{**x,"id":str(i),"kind":"action","clause":x["id"],"evidence":"Separate visible geometric motion of the object"} for i,x in enumerate(c)],"unsplit_reason":""}
        verify_analysis(words,a,c)
    def test_unbound_art_feature(self):
        s,a=source();one(s)["storyboard"]["feature_parts"]["particle"]=["bad:part"]
        with self.assertRaises(ValueError):compile_spec(s,a)
    def test_gate_connected_blocker(self):
        self.assertEqual(aggregate({"connected":{"blocked":["lost prop"]}},{} )["status"],"FAIL")
    def test_gate_missing_not_pass(self):
        self.assertEqual(aggregate({}, {}, ["missing manifest"])["status"],"BLOCKED")
    def test_gate_freeze(self):
        self.assertEqual(aggregate({},{"issues":["Unexpected freeze"]})["status"],"FAIL")
    def test_gate_not_approval(self):
        self.assertFalse(aggregate({}, {})["creative_approved"])
        self.assertEqual(aggregate({"warnings":["repeat"]},{})["status"],"REVIEW_REQUIRED")
    def test_paint_loss(self):
        s,a=source();b=compile_spec(s,a)[1]["beats"][0];sc=b["scene"]
        t=sc["behaviors"][0];sc["direction_v238"]["attachments"]=[{"child":t["subject"],"event":t["event"]}]
        samples=[{"progress":p,"parts":{t["subject"]:{"visible":True,"paint_hits":0},t["reference"]:{"visible":True,"paint_hits":20}}} for p in (0,.5,1)]
        self.assertTrue(any("Attachment" in x for x in rendered_issues(b,{"width":540,"height":960,"samples":samples},{t["event"]:[0,1]})))
    def test_repeat_three_cycles(self):
        s,a=source();b=compile_spec(s,a)[1]["beats"][0]
        self.assertTrue(sequence_issues([b]*6))
    def test_exact_score(self):
        self.assertEqual(str(weighted({k:9 for k in MINIMA})),"9")
        with self.assertRaises(ValueError):weighted({"appeal":10})
    def test_region_evidence(self):
        from PIL import Image
        from encoded_evidence_v239 import regional_delta
        a=Image.new("RGB",(100,100),"black");b=a.copy()
        b.putpixel((80,80),(255,255,255))
        self.assertEqual(regional_delta([a,b],(0,0,50,50)),0)
        b.paste("white",(10,10,30,30))
        self.assertGreater(regional_delta([a,b],(0,0,50,50)),.1)
    def test_freeze_attribution(self):
        from validation_v239 import freeze_attribution
        self.assertEqual(freeze_attribution({"freeze":[[6,7.2]]},[{"id":"b"}],[{"e":[.2,.8]}],[[5,5]])[0]["event"],"e")
    def test_assets(self):
        from illustration_v239 import ART
        for name in ART:
            for aspect in ("9:16","16:9"):
                l=make_layer({"category":"prop","asset":name,"id":"object","role":"subject","box":[10,10,60,60]},aspect,"flat_v2_3_9")
                svg_subject(l["svg"])
                self.assertIn("data-visual-part",l["svg"])
    @unittest.skipUnless(os.getenv("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_attachment_visible_outside_original_viewbox(self):
        from playwright.sync_api import sync_playwright
        from visual_contract import BROWSER_SAMPLE
        from render_2d import TEMPLATE_HTML
        from PIL import Image
        import io
        def layer(id,box,color):
            return {"id":id,"kind":"svg","role":"subject","box":box,"keyframes":[{"t":0},{"t":1}],"svg":f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g data-visual-part="subject"><rect x="15" y="15" width="70" height="70" fill="{color}"/></g></svg>'}
        a={"child":"prop:subject","parent":"hand:subject","child_anchor":[50,50],"parent_anchor":[50,50]}
        sc={"style":"flat_v2_3_9","layers":[layer("hand",[65,45,15,15],"#44aaff"),layer("prop",[10,10,15,15],"#ffcc00")],"camera":[{"t":0},{"t":1}],"direction_v238":{"attachments":[a]}}
        with sync_playwright() as p:
            browser=p.chromium.launch(**({"executable_path":os.environ["YT_CHROMIUM_EXECUTABLE"]} if os.getenv("YT_CHROMIUM_EXECUTABLE") else {}))
            for w,h in ((540,960),(960,540)):
                page=browser.new_page(viewport={"width":w,"height":h})
                page.goto(TEMPLATE_HTML.with_name("scene_cinematic.html").as_uri())
                values={k:{"x":0,"y":0,"rotation":0,"scale":1,"opacity":1} for k in ("hand","prop")}
                graph={"values":values,"connectors":[],"progress":.5,"attachments":[a],"parts":[]}
                page.evaluate("([scene,g])=>window.renderBeat({scene},{progress:.5,graph:g})",[sc,graph])
                image=Image.open(io.BytesIO(page.screenshot())).convert("RGB")
                self.assertEqual(image.getpixel((int(w*.725),int(h*.525))),(255,204,0))
                self.assertGreater(page.evaluate(BROWSER_SAMPLE)["prop:subject"]["paint_hits"],0)
                # Re-seek to a prior frame and verify deterministic rest position.
                graph["attachments"]=[];page.evaluate("g=>window.setProgress(0,g)",graph)
                image=Image.open(io.BytesIO(page.screenshot())).convert("RGB")
                self.assertEqual(image.getpixel((int(w*.175),int(h*.175))),(255,204,0))
                page.close()
            browser.close()
