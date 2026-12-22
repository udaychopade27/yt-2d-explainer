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
        e={"beats":[{"id":"a","text":"Why does it work?"},{"id":"b","text":"Force changes direction"}],"open_loops":[{"question":"Why does it work?","payoff":"Force changes direction","open_beat":"a","payoff_beat":"b"}]}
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
            self.assertEqual(len(result["gates"]),8)
            self.assertTrue(all(result["gates"].values()))
    def test_unicode_words(self):
        from words import norm
        self.assertEqual(norm("मराठी"),"मराठी")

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
            episode={"schema_version":2,"topic":"Example","format":"short","aspect":"9:16","target_seconds":45,"beats":beats,"open_loops":[{"question":"Why does it work?","payoff":"Force changes direction","open_beat":"a","payoff_beat":"b"}]}
            save(base/"research.json",{"topic":"Example","claims":[{"id":"c","statement":"Test claim","url":"https://example.com","locator":"Section 1","caveats":"Test only","reviewer":"fixture","reviewed_on":date.today().isoformat(),"status":"approved","safety_critical":False}]})
            for name in ("a.png","b.png"): Image.new("RGB",(10,10)).save(p/name)
            (p/"font.ttf").write_bytes(b"test-only font record")
            variants=[{"title":f"Why {name} works","thumbnail_text":name,"concept":name,"promise":"Explain","layout":layout,"images":["a.png","b.png"] if layout=="split" else ["a.png"]} for name,layout in zip(["wheel","lever","pulley"],["split","single","diagram"])]
            save(base/"packaging.json",variants)
            thumbs=base/"thumbnails"; thumbs.mkdir()
            for i in range(1,4): Image.new("RGB",(1280,720),(i,0,0)).save(thumbs/f"variant_{i}.png")
            save(thumbs/"manifest.json",{"variants_sha256":digest(variants),"font":"font.ttf","font_sha256":sha(p/"font.ttf"),"images":{n:sha(p/n) for n in ("a.png","b.png")},"outputs":{f"variant_{i}.png":sha(thumbs/f"variant_{i}.png") for i in range(1,4)}})
            save(base/"history.json",{"reviewer":"fixture","scope":"test only","videos":[],"empty_reason":"synthetic fixture"})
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

class HardeningGrowth(unittest.TestCase):
    def test_discovery_missing_views_and_not_search_volume(self):
        from youtube_discovery import discover
        calls=[]
        def fake(resource,params,key):
            calls.append(resource)
            if resource=="search": return {"items":[{"id":{"videoId":"abcdefghijk"}},{"id":{"videoId":"abcdefghijk"}}]}
            return {"items":[{"id":"abcdefghijk","snippet":{"title":"Test","publishedAt":"2026-01-01T00:00:00Z"}}]}
        result=discover("lever",fetch=fake,key="test-secret")
        self.assertEqual(calls,["search","videos"])
        self.assertEqual(result["sample_size"],1)
        self.assertIsNone(result["search_volume"])
        self.assertIsNone(result["observations"][0]["view_count"])
        self.assertNotIn("test-secret",str(result))
    def test_scene_retention_no_invented_values(self):
        from analytics_v2 import scene_retention
        episode={"beats":[{"id":"a","text":"A"},{"id":"b","text":"B"}]}
        lines=[{"text":"A","start":0,"end":4},{"text":"B","start":5,"end":9}]
        result=scene_retention(episode,lines,10,[{"position_pct":0,"retention_pct":100},{"position_pct":20,"retention_pct":80},{"position_pct":80,"retention_pct":60}],video_id="id",window_days=7,source="feed")
        self.assertEqual(result["scenes"][0]["observed_drop_pp"],20)
        self.assertIsNone(result["scenes"][1]["observed_drop_pp"])
    def test_outline_requires_review(self):
        from story_planner import plan
        from datetime import date
        research={"topic":"Levers","claims":[{"id":"c","statement":"A lever rotates about a fulcrum.","url":"https://example.com","locator":"fixture","caveats":"Idealized","reviewer":"fixture","reviewed_on":date.today().isoformat(),"status":"approved","safety_critical":False}]}
        outline=plan("Levers","short",45,research,"How does a lever work?","c")
        self.assertEqual(outline["status"],"draft_outline")
        self.assertTrue(outline["needs_more_research"])
        research["claims"][0]["status"]="draft"
        with self.assertRaises(ValueError): plan("Levers","short",45,research,"How does a lever work?","c")
    def test_bad_caption_times(self):
        from media_validation import check_words
        lines=[{"text":"One two","start":0,"end":1}]
        with self.assertRaises(ValueError): check_words(lines,[{"line":0,"w":"One","s":0,"e":.7},{"line":0,"w":"two","s":.5,"e":.9}])
        with self.assertRaises(ValueError): check_words(lines,[{"line":0,"w":"One","s":0,"e":.7}])
    def test_malformed_csv(self):
        from analytics_v2 import read_csv
        with TemporaryDirectory() as t:
            p=Path(t)/"a.csv"; p.write_text("video_id,format,traffic_source,window_days,views\na,short,feed,7\n")
            with self.assertRaises(ValueError): read_csv(p)

    def test_no_reused_pause(self):
        from voice_timing import choose_cuts
        cuts=choose_cuts([.8,1.2],[(.95,1.05)],2)
        self.assertLess(cuts[1][1],cuts[2][0])
    def test_legacy_unknown_analytics(self):
        from retention_quality_gate import RetentionAnalyticsMapper
        result=RetentionAnalyticsMapper().analyze([{}]*3)
        self.assertIsNone(result["averages"]["first_30s_retention"])
        self.assertFalse(result["promote_to_permanent_rule_allowed"])

    def test_isolated_project_copies_no_reviews(self):
        from project_isolation import prepare
        from episode_schema import save
        with TemporaryDirectory() as t:
            p=Path(t)/"original"; dest=Path(t)/"trial"; p.mkdir()
            (p/"a.png").write_bytes(b"fixture")
            episode=adapt_legacy({"beats":[{"text":"Test","visual_type":"ILLUSTRATION","image":"a.png"}]},"Example","short",45)
            save(p/"growth_v2/episode.json",episode)
            save(p/"growth_v2/compliance.json",{"approved":True})
            prepare(p,dest)
            self.assertTrue((dest/"a.png").is_file())
            self.assertFalse((dest/"growth_v2/compliance.json").exists())
            with self.assertRaises(ValueError): prepare(p,dest)

    def test_originality_detects_reused_narration(self):
        from originality import audit_history
        text="One two three four five six seven eight"
        e={"beats":[{"text":text}]}
        h={"reviewer":"fixture","scope":"last uploads","videos":[{"video_id":"abcdefghijk","transcript":text,"opening":text}]}
        self.assertTrue(audit_history(e,h))
        h["videos"][0]["transcript"]="Completely unrelated topic with different wording"
        h["videos"][0]["opening"]="Completely unrelated topic with different wording"
        self.assertFalse(audit_history(e,h))
