"""General-purpose execution contracts and real local evidence regressions."""
import copy, math, os, tempfile, unittest
from pathlib import Path
from test_v24 import fixture
from episode_schema import digest,validate,save
from execution_v241 import compile_project,active_attachments,rendered_issues,verify_meaning
from review_excerpt_v241 import choose
from illustration_v241 import gear,dial,vessel,rain
from cinematic import svg_subject
from visual_contract import parts

def fixture241(aspect="9:16"):
    spec,a,p=fixture(aspect); bid=spec["episode"]["beats"][0]["id"]
    b=spec["episode"]["beats"][0];r=spec["shots"][bid];old=a["beats"][bid]["obligations"][0]
    m={"version":"2.4.1","script_sha256":a["script_sha256"],"reviewer":"independent-analysis","beats":{bid:[
        {"id":"move","obligation":old["id"],"kind":"movement","entities":old["entities"],"performer":"particle","target":"vessel","phrase":old["phrase"],"outcome":"Particle descends relative to stationary container","critical":True,"representation":"diagram"}]}}
    e={"version":"2.4.1","meaning_sha256":digest(m),"author":"visual-author","beats":{bid:{
        "viewpoint":p["shots"][bid]["viewpoint"],"camera":[{"t":0,"scale":1.05},{"t":1,"scale":1.1}],"transition":"cut",
        "mappings":{"move":{"parts":{k:[v["part"]] for k,v in r["entities"].items()},"event":r["clauses"][0]["event"]["id"],"evidence":"Visible particle moves downward relative to stationary vessel","tolerance":.02,"direction":"down","minimum":.05}},
        "attachments":[],"grounding":[],"travel":[],
        "style":{"palette":["#101820","#FEE715","#F4F4F4","#44AABB"],"contrast":"Bright particle against muted vessel","depth":"Vessel and particle occupy distinguishable planes","context":"Transparent vessel demonstrates downward motion"}}}}
    return spec,a,p,m,e

def row(ep):return ep["beats"][0]["scene"]["execution_v241"]

class V241(unittest.TestCase):
    def test_compile_and_rebuild_both_aspects(self):
        from flat_v2 import build
        for aspect in ("9:16","16:9"):
            x=fixture241(aspect); assignments,ep=compile_project(*x)
            self.assertEqual(ep["beats"][0]["scene"]["shot"],"closeup")
            self.assertEqual(ep["beats"][0]["scene"]["camera"],row(ep)["camera"])
            self.assertEqual(ep,compile_project(*x)[1])
            validate(ep)
            ep["beats"][0]["scene"]["camera"][1]["scale"]=1
            with self.assertRaises(ValueError):validate(ep)
    def test_wrong_viewpoint_or_marker(self):
        x=fixture241();next(iter(x[-1]["beats"].values()))["viewpoint"]="wide"
        with self.assertRaises(ValueError):compile_project(*x)
        ep=compile_project(*fixture241())[1];del ep["director_v241"]
        with self.assertRaises(ValueError):validate(ep)
    def test_all_independent_entities(self):
        x=fixture241();r=next(iter(x[-2]["beats"].values()))[0];r["entities"]=["particle"];r["target"]=""
        with self.assertRaisesRegex(ValueError,"coverage"):verify_meaning(x[0]["episode"],x[1],x[-2])
    def test_wrong_actor(self):
        x=fixture241();next(iter(x[-2]["beats"].values()))[0]["performer"]="missing"
        with self.assertRaisesRegex(ValueError,"performer"):verify_meaning(x[0]["episode"],x[1],x[-2])
    def test_missing_or_unbound_evidence(self):
        x=fixture241();next(iter(x[-1]["beats"].values()))["mappings"]={}
        with self.assertRaises(ValueError):compile_project(*x)
        x=fixture241();next(iter(x[-1]["beats"].values()))["mappings"]["move"]["parts"]["particle"]=["missing:part"]
        with self.assertRaises(ValueError):compile_project(*x)
    def test_stale_semantic_lock(self):
        x=fixture241();x[0]["episode"]["beats"][0]["text"]="Different narration"
        with self.assertRaises(ValueError):compile_project(*x)
    def test_independent_author(self):
        x=fixture241();x[-1]["author"]=x[-2]["reviewer"]
        with self.assertRaises(ValueError):compile_project(*x)
    def test_stateful_attachments(self):
        def a(parent,lo,hi):return {"child":"prop:main","parent":parent,"from":lo,"until":hi}
        s={"execution_v241":{"attachments":[a("a:hand","start","e:start"),a("b:hand","e:start","e:end")]}}
        schedule={"e":[.3,.7]}
        self.assertEqual(active_attachments(s,0,schedule)[0]["parent"],"a:hand")
        self.assertEqual(active_attachments(s,.3,schedule)[0]["parent"],"b:hand")
        self.assertFalse(active_attachments(s,.7,schedule))
        self.assertEqual(active_attachments(s,0,schedule)[0]["parent"],"a:hand")
        s["execution_v241"]["attachments"]=[a("a:hand","e:start","end")]
        self.assertFalse(active_attachments(s,0,schedule));self.assertTrue(active_attachments(s,1,schedule))
    def test_overlapping_attachment_rejected(self):
        s={"execution_v241":{"attachments":[{"child":"p","from":"start","until":"end"},{"child":"p","from":"e:start","until":"end"}]}}
        with self.assertRaises(ValueError):active_attachments(s,0,{"e":[.3,.7]})
    def test_camera_only_motion_and_destination(self):
        ep=compile_project(*fixture241())[1];b=ep["beats"][0];s=b["scene"];m=row(ep)["mappings"]["move"]
        req=s["meaning_v241"][0];req["kind"]="destination"; row(ep)["viewpoint"]="wide"
        p=m["parts"]["particle"][0];v=m["parts"]["vessel"][0]
        def box(x,y,visible=True):return {"box":[x,y,x+10,y+10],"neutral":[x,y,x+10,y+10],"visible":visible,"paint_hits":2 if visible else 0}
        def data(end,base=80,present=True):return {"width":100,"height":100,"samples":[
            {"progress":0,"parts":{p:box(10,10,present),v:box(10,base)}},
            {"progress":1,"parts":{p:box(10,end,present),v:box(10,base)}}]}
        w={m["event"]:[0,1]}
        self.assertFalse(rendered_issues(b,data(75),w))
        self.assertTrue(any("travel" in i for i in rendered_issues(b,data(10),w)))
        self.assertTrue(any("destination" in i for i in rendered_issues(b,data(30),w)))
        self.assertTrue(any("paint" in i for i in rendered_issues(b,data(75,present=False),w)))
    def test_ground_requires_actual_sole(self):
        ep=compile_project(*fixture241())[1];b=ep["beats"][0];r=row(ep);r["viewpoint"]="wide"
        b["scene"]["meaning_v241"]=[];r["grounding"]=[{"actor":"actor","support":"floor:top","from":0,"until":1,"tolerance":.01}]
        def data(y):
            floor={"neutral":[0,80,100,95],"visible":True,"paint_hits":10}
            foot={"sole":[40,y]}
            return {"width":100,"height":100,"samples":[{"progress":0,"parts":{"floor:top":floor,"actor:left_shin":foot,"actor:right_shin":foot}}]}
        self.assertFalse(rendered_issues(b,data(80),{}))
        self.assertTrue(rendered_issues(b,data(50),{}))
    def test_art_helpers_and_named_features(self):
        from xml.etree.ElementTree import fromstring
        for fn,expected in ((gear,{"teeth","bearing","spokes"}),(dial,{"hour_hand","minute_hand","ticks"}),(vessel,{"hull","port_bay","starboard_bay"}),(rain,{"rain"})):
            art=fn();self.assertEqual(art,fn());svg_subject(art,supporting=fn==rain)
            self.assertTrue(expected<={x.get("data-visual-part") for x in fromstring(art).iter()})
        self.assertNotEqual(gear(12),gear(24))
    def test_excerpt_scope_and_duration(self):
        lines=[{"start":i*5} for i in range(12)]
        self.assertEqual(choose(lines,60,2,6),(2,6,10,30))
        with self.assertRaises(ValueError):choose(lines,60,0,2)
        with self.assertRaises(ValueError):choose(lines,60,0,6)
    def test_partial_locked_phrase_rejected(self):
        x=fixture241();r=next(iter(x[-2]["beats"].values()))[0];r["phrase"]=r["phrase"].split()[0]
        with self.assertRaisesRegex(ValueError,"clause words"):verify_meaning(x[0]["episode"],x[1],x[-2])
    def test_palette_must_follow_selected_treatment(self):
        x=fixture241();next(iter(x[-1]["beats"].values()))["style"]["palette"][0]="#123456"
        with self.assertRaisesRegex(ValueError,"palette"):compile_project(*x)
    @unittest.skipUnless(__import__("shutil").which("ffmpeg"),"FFmpeg required")
    def test_actual_dark_content_and_black_caption_only(self):
        import subprocess
        from media_qa import dark_content
        with tempfile.TemporaryDirectory() as d:
            for name,draw,want in (("visible","drawbox=x=50:y=40:w=20:h=20:color=white:t=fill",True),
                ("caption_only","drawbox=x=20:y=145:w=100:h=10:color=white:t=fill",False),
                ("black","null",False)):
                path=Path(d)/(name+".mp4")
                subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=c=0x0B1220:s=160x160:r=12:d=1","-vf",draw,"-c:v","libx264","-threads","1",str(path)],check=True)
                self.assertEqual(dark_content(path,[0,.9]),want)
    @unittest.skipUnless(__import__("shutil").which("ffmpeg") and __import__("shutil").which("ffprobe"),"FFmpeg required")
    def test_actual_excerpt_slice_original_unchanged(self):
        import wave
        from review_excerpt_v241 import slice_inputs,source_hashes
        from media_validation import audio_duration
        ep={"beats":[{"id":str(i),"text":"Test audio fixture."} for i in range(6)]}
        with tempfile.TemporaryDirectory() as d:
            project=Path(d)/"source";data=project/"data";data.mkdir(parents=True)
            with wave.open(str(data/"narration.wav"),"wb") as w:
                w.setparams((1,2,8000,0,"NONE","not compressed"));w.writeframes(bytes(30*8000*2))
            lines=[{"text":b["text"],"start":i*5,"end":i*5+4} for i,b in enumerate(ep["beats"])]
            words=[{"line":i,"w":word,"s":i*5+j,"e":i*5+j+.5,"status":"matched"} for i,l in enumerate(lines) for j,word in enumerate(l["text"].split())]
            save(data/"lines.json",{"lines":lines});save(data/"words.json",words)
            before=source_hashes(project);out=Path(d)/"excerpt"
            selected,ls,ws,length,info=slice_inputs(ep,project,out,1,5)
            self.assertEqual([b["id"] for b in selected],["1","2","3","4"])
            self.assertEqual(length,20);self.assertEqual(ls[0]["start"],0);self.assertEqual(ws[0]["line"],0)
            self.assertEqual(info["source_interval"],[5,25]);self.assertEqual(source_hashes(project),before)
    def test_board_fail_closed_and_hash(self):
        from review_v241 import board_issues
        from release_manifest import sha
        ep=compile_project(*fixture241())[1];bid=ep["beats"][0]["id"]
        with tempfile.TemporaryDirectory() as d:
            from PIL import Image
            p=Path(d);sheet=p/"board_00.png";Image.new("RGB",(810,504)).save(sheet)
            manifest={"episode_sha256":digest(ep),"nominal_timing":True,"creative_approved":False,"sheets":[{"file":sheet.name,"sha256":sha(sheet)}]}
            save(p/"board_manifest.json",manifest)
            r={"episode_sha256":digest(ep),"manifest_sha256":sha(p/"board_manifest.json"),"reviewer":"third-party-fixture","requirements":{bid+":move":{"sheet":sheet.name,"sha256":sha(sheet),"phase":"all","status":"FAIL","observation":"The rendered test fixture does not visibly show required travel."}},"defects":[],"creative_approved":False}
            self.assertTrue(board_issues(ep,p,r));r["requirements"][bid+":move"]["status"]="PASS"
            self.assertFalse(board_issues(ep,p,r));sheet.write_bytes(b"changed")
            self.assertTrue(board_issues(ep,p,r))
    def test_missing_review_cannot_approve(self):
        from review_v241 import production_review_issues
        ep=compile_project(*fixture241())[1]
        with tempfile.TemporaryDirectory() as d:self.assertTrue(production_review_issues(ep,d))
    def test_all_legacy_v24_fixture_still_compiles(self):
        from director_v24 import compile_project as old
        self.assertNotIn("director_v241",old(*fixture())[1])
    @unittest.skipUnless(os.getenv("RUN_RENDER_SMOKE")=="1","Explicit browser smoke")
    def test_real_initial_attachment_and_random_seek(self):
        from playwright.sync_api import sync_playwright
        from render_2d import TEMPLATE_HTML
        from PIL import Image
        import io
        def layer(id,box,color):
            return {"id":id,"kind":"svg","role":"subject","box":box,"keyframes":[{"t":0},{"t":1}],"svg":f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g data-visual-part="subject"><rect x="15" y="15" width="70" height="70" fill="{color}"/></g></svg>'}
        a={"child":"prop:subject","parent":"hand:subject","child_anchor":[50,50],"parent_anchor":[50,50],"from":"start","until":"e:end"}
        scene={"style":"flat_v2_3_9","layers":[layer("hand",[65,45,15,15],"#44aaff"),layer("prop",[10,10,15,15],"#ffcc00")],"camera":[{"t":0},{"t":1}],"execution_v241":{"attachments":[a],"grounding":[]}}
        with sync_playwright() as p:
            browser=p.chromium.launch(**({"executable_path":os.environ["YT_CHROMIUM_EXECUTABLE"]} if os.getenv("YT_CHROMIUM_EXECUTABLE") else {}))
            for w,h in ((540,960),(960,540)):
                page=browser.new_page(viewport={"width":w,"height":h});page.goto(TEMPLATE_HTML.with_name("scene_cinematic.html").as_uri())
                vals={k:{"x":0,"y":0,"scale":1,"rotation":0,"opacity":1} for k in ("hand","prop")}
                g={"values":vals,"connectors":[],"progress":0,"parts":[],"attachments":[a]}
                page.evaluate("([s,g])=>window.renderBeat({scene:s},{graph:g,progress:0})",[scene,g])
                for t in (0,.9,.5,0):
                    g["progress"]=t;g["attachments"]=active_attachments(scene,t,{"e":[.3,.7]})
                    page.evaluate("g=>window.setProgress(g.progress,g)",g)
                    xy=page.evaluate("()=>{const p=boxCenter(taggedPart('prop:subject'));return [Math.round(p.x),Math.round(p.y)]}")
                    gap=page.evaluate("()=>{const a=boxCenter(taggedPart('prop:subject')),b=boxCenter(taggedPart('hand:subject'));return Math.hypot(a.x-b.x,a.y-b.y)}")
                    self.assertEqual(gap<.5,t<.7)
                    im=Image.open(io.BytesIO(page.screenshot())).convert("RGB")
                    self.assertEqual(im.getpixel(tuple(xy)),(255,204,0))
                page.close()
            browser.close()
