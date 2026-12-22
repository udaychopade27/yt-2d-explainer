import unittest, sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/skills/yt-2d-explainer/scripts"))
from episode_schema import adapt_legacy, validate, digest

class Schema(unittest.TestCase):
    def test_adapter(self):
        legacy = {"beats": [{"text":"Narration", "visual_type":"ILLUSTRATION", "image":"assets/one.png"}]}
        a = adapt_legacy(legacy, "Physics", "short", 45)
        self.assertEqual(a["legacy_digest"], digest(legacy))
        self.assertNotIn("id", legacy["beats"][0])
        with self.assertRaises(ValueError):
            validate({**a, "format":"unknown"})
        with self.assertRaises(ValueError):
            validate({**a, "target_seconds":float("nan")})

class Evidence(unittest.TestCase):
    def test_unknown_is_draft(self):
        from research_dossier_generator import generate_dossier_for_topic
        dossier, claims, matrix = generate_dossier_for_topic("unrecognized topic 123")
        self.assertEqual(dossier["research_status"], "draft_unverified")
        self.assertEqual(claims["claims"], [])
        self.assertEqual(matrix["decisions"], [])
    def test_empty_fails(self):
        from evidence import review_evidence
        self.assertTrue(review_evidence({"topic":"X","beats":[]}, {"topic":"X","claims":[]}))

class Topic(unittest.TestCase):
    def test_no_fake_score(self):
        from topic_discovery import rank
        self.assertIsNone(rank([{"topic":"Example"}])[0]["score"])
        self.assertEqual(rank([{"topic":"Example"}],[{"topic":"Example","video_id":"ID"}])[0]["duplicate_video_ids"],["ID"])

class Packaging(unittest.TestCase):
    def test_title_without_number(self):
        from packaging import audit_variants
        variants=[{"title":f"Why the {name} works","thumbnail_text":name,"concept":name,"promise":"Explain mechanism","layout":layout,"images":["a.png","b.png"] if layout=="split" else ["a.png"]} for name, layout in zip(["wheel","lever","pulley"],["split","single","diagram"])]
        self.assertEqual(audit_variants(variants),[])
        self.assertTrue(audit_variants(variants[:2]))

class Retention(unittest.TestCase):
    def test_real_payoff(self):
        from retention_v2 import audit_retention
        e={"beats":[{"id":"a","text":"Why does it work?"},{"id":"b","text":"Force changes direction"}],"open_loops":[{"question":"Why?","payoff":"Force changes direction","open_beat":"a","payoff_beat":"b"}]}
        self.assertEqual(audit_retention(e),[])
        e["open_loops"][0]["payoff"]="Not in narration"
        self.assertTrue(audit_retention(e))

class RenderSafety(unittest.TestCase):
    def test_frames_and_svg(self):
        from render_safety import frame_counts, validate_svg
        self.assertEqual(sum(frame_counts([.12]*10,24)),29)
        validate_svg('<svg><path d="M 0 0"/></svg>')
        with self.assertRaises(ValueError):
            validate_svg('<svg><script>evil()</script></svg>')
    def test_stale_line(self):
        from render_safety import check_lines
        with self.assertRaises(ValueError):
            check_lines([{"text":"new"}],[{"text":"old","start":0,"end":1}],1)

class Publish(unittest.TestCase):
    def test_chapters(self):
        from publish_kit import chapters
        self.assertEqual(chapters([{"seconds":1,"label":"A"}]*3,60),[])
        self.assertEqual(chapters([{"seconds":i,"label":"A"} for i in (0,10,20)],30),["00:00 A","00:10 A","00:20 A"])

class Analytics(unittest.TestCase):
    def test_missing_and_idempotent(self):
        from analytics_v2 import read_csv, analyze
        with TemporaryDirectory() as t:
            p=Path(t)/"a.csv"
            p.write_text("video_id,format,traffic_source,window_days,views,subscribers_gained\na,short,feed,7,100,2\na,short,feed,7,100,2\n")
            result=analyze(read_csv(p))[0]
            self.assertEqual(result["videos"],1)
            self.assertIsNone(result["metrics"]["ctr_pct"]["mean"])
            self.assertEqual(result["subscribers_per_1000"],20)
            self.assertFalse(result["automatic_rule_change"])

class Compliance(unittest.TestCase):
    def test_unreviewed_blocked(self):
        from compliance import audit_compliance
        self.assertTrue(audit_compliance({"beats":[]},{},Path(".")))

class Integrated(unittest.TestCase):
    def test_missing_files_block(self):
        from growth_v2 import audit
        with TemporaryDirectory() as tmp:
            episode=adapt_legacy({"beats":[{"text":"Narration","visual_type":"SVG_DIAGRAM","svg_code":"<svg/>"}]},"Example","short",45)
            result=audit(Path(tmp),episode)
            self.assertEqual(result["status"],"blocked")
            self.assertEqual(len(result["gates"]),7)
            self.assertTrue(all(result["gates"].values()))
    def test_unicode_words(self):
        from words import norm
        self.assertEqual(norm("मराठी"),"मरठ") # combining marks excluded, letters retained

    def test_complete_reviews_and_stale_preview(self):
        from datetime import date
        import hashlib
        from episode_schema import save
        from growth_v2 import audit
        from render_safety import preview_key
        from render_2d import TEMPLATE_HTML
        with TemporaryDirectory() as tmp:
            p=Path(tmp); base=p/"growth_v2"; d=p/"data"; d.mkdir()
            import wave
            from PIL import Image
            from release_manifest import input_manifest,sha
            with wave.open(str(d/"narration.wav"),"wb") as w:
                w.setparams((1,2,8000,0,"NONE","not compressed")); w.writeframes(b"\0\0"*8000*45)
            beats=[{"id":"a","text":"Why does it work?","visual_type":"SVG_DIAGRAM","svg_code":"<svg/>","claim_ids":["c"]},{"id":"b","text":"Force changes direction","visual_type":"SVG_DIAGRAM","svg_code":"<svg/>","claim_ids":["c"]}]
            lines=[{"text":b["text"],"start":i*20,"end":i*20+10} for i,b in enumerate(beats)]
            save(d/"lines.json",{"lines":lines})
            save(d/"words.json",[{"line":i,"w":word,"s":i*20+k,"e":i*20+k+.5} for i,b in enumerate(beats) for k,word in enumerate(b["text"].split())])
            episode={"schema_version":2,"topic":"Example","format":"short","aspect":"9:16","target_seconds":45,"beats":beats,"open_loops":[{"question":"Why?","payoff":"Force changes direction","open_beat":"a","payoff_beat":"b"}]}
            save(base/"research.json",{"topic":"Example","claims":[{"id":"c","statement":"Test claim","url":"https://example.com","locator":"Section 1","caveats":"Test only","reviewer":"fixture","reviewed_on":date.today().isoformat(),"status":"approved","safety_critical":False}]})
            for name in ("a.png","b.png"): Image.new("RGB",(10,10)).save(p/name)
            (p/"font.ttf").write_bytes(b"test-only font record")
            variants=[{"title":f"Why {name} works","thumbnail_text":name,"concept":name,"promise":"Explain","layout":layout,"images":["a.png","b.png"] if layout=="split" else ["a.png"]} for name,layout in zip(["wheel","lever","pulley"],["split","single","diagram"])]
            save(base/"packaging.json",variants)
            thumbs=base/"thumbnails"; thumbs.mkdir()
            for i in range(1,4): Image.new("RGB",(1280,720),(i,0,0)).save(thumbs/f"variant_{i}.png")
            save(thumbs/"manifest.json",{"variants_sha256":digest(variants),"font":"font.ttf","font_sha256":sha(p/"font.ttf"),"images":{n:sha(p/n) for n in ("a.png","b.png")},"outputs":{f"variant_{i}.png":sha(thumbs/f"variant_{i}.png") for i in range(1,4)}})
            save(base/"publish.json",{"series":"test","viewer_benefit":"test","next_episode":"test","description":"test","related_video_id":"abcdefghijk"})
            assets=[{"path":name,"rights_basis":"fixture","source":"fixture","license":"fixture","sha256":hashlib.sha256((p/name).read_bytes()).hexdigest()} for name in ("a.png","b.png","font.ttf","data/narration.wav")]
            compliance={"episode_sha256":digest(episode),"reviewer":"fixture","original_contribution":"test","advertiser_review":"test","synthetic_disclosure":"test","safety_review":"test","decision":"approved","reviewed_on":date.today().isoformat(),"assets":assets,"cost":{"currency":"INR","production_minutes":1,"cash_spent":0}}
            key=preview_key(beats,p,"9:16",TEMPLATE_HTML)
            grid=p/"renders/preview_grid_9x16.png"; grid.parent.mkdir(); Image.new("RGB",(270,480)).save(grid)
            review={"key":key,"grid_sha256":hashlib.sha256(grid.read_bytes()).hexdigest()}
            save(p/"renders/beats_9x16/preview_manifest.json",review)
            save(base/"preview_approval.json",{**review,"reviewer":"fixture","approved":True})
            compliance["input_manifest_sha256"]=digest(input_manifest(p,episode))
            save(base/"compliance.json",compliance)
            self.assertEqual(audit(p,episode)["status"],"editorial_checks_passed")
            research=__import__("episode_schema").load(base/"research.json")
            research["claims"][0]["statement"]="Changed"
            save(base/"research.json",research)
            self.assertTrue(audit(p,episode)["gates"]["compliance"])
            (d/"narration.wav").write_bytes(b"changed timing")
            self.assertEqual(audit(p,episode)["status"],"blocked")
