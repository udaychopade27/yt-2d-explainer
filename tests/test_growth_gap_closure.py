import sys, unittest
from datetime import date
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/".agents/skills/yt-2d-explainer/scripts"))
from draft_authoring import draft,materialize
from episode_schema import digest
from channel_report import summarize

def research():
    return {"topic":"Levers","claims":[{"id":str(i),"statement":s,"caveats":"Consider an ideal rigid lever.","url":"https://example.com/fixture","locator":"Synthetic example","reviewer":"fixture","reviewed_on":date.today().isoformat(),"status":"approved","safety_critical":False} for i,s in enumerate(["A lever pivots around a fulcrum.","A longer moment arm increases torque for the same force."])]}

class Draft(unittest.TestCase):
    def test_grounded_draft_and_materialize(self):
        r=research(); d=draft(r,"short",45,"How does a lever work?","1")
        self.assertEqual(d["status"],"draft_unreviewed")
        self.assertEqual(d["beats"][2]["claim_ids"],["1"])
        a={"editor":"fixture","draft_sha256":digest(d),"beats":{b["id"]:{"text":b["text"],"visual_type":"SVG_DIAGRAM","svg_code":"<svg/>"} for b in d["beats"]}}
        result=materialize(d,r,a)
        self.assertEqual(result["authoring_status"],"draft_requires_review")
        r["claims"][0]["statement"]="Changed"
        with self.assertRaises(ValueError): materialize(d,r,a)
    def test_direct_connected_draft_materialization(self):
        from test_flat_v22 import gears
        import copy
        r=research();d=draft(r,"short",45,"How does a lever work?","1")
        # Static synthetic fixture checks materialization, not factual illustration quality.
        scene=gears("9:16")["scene"]
        scene["graph"]={"entities":{"small":"Diagram subject","large":"Comparison subject"},"static_reason":"Static comparison fixture"}
        for l in scene["layers"]:l["keyframes"]=[{"t":0},{"t":1}]
        a={"editor":"fixture","draft_sha256":digest(d),"visual_standard":"flat_v2_2","beats":{b["id"]:{"text":b["text"],"visual_type":"CINEMATIC","scene":copy.deepcopy(scene)} for b in d["beats"]}}
        output=materialize(d,r,a)
        self.assertEqual(output["visual_standard"],"flat_v2_2")
        self.assertEqual(output["beats"][1]["claim_ids"],d["beats"][1]["claim_ids"])
    def test_safety_or_unapproved_not_auto_written(self):
        r=research(); r["claims"][0]["safety_critical"]=True; r["claims"][0]["qualified_reviewer"]="fixture"
        with self.assertRaises(ValueError): draft(r,"short",45,"How?","1")
        r=research(); r["claims"][0]["status"]="draft"
        with self.assertRaises(ValueError): draft(r,"short",45,"How?","1")

class ChannelReport(unittest.TestCase):
    def test_missing_and_format_specific_denominator(self):
        p={"source":"windsor_youtube","aggregation":"video","date_from":"2026-09-01","date_to":"2026-11-29","complete":False,
           "rows":[{"video":"abcdefghijk","creator_content_type":"shorts","views":1000,"engaged_views":100,"subscribers_gained":2,"estimated_minutes_watched":120},
                   {"video":"abcdefghijl","creator_content_type":"videoOnDemand","views":50}]}
        result=summarize(p)
        self.assertEqual(result["days"],90)
        self.assertEqual(result["rankings"]["estimated_minutes_watched"][0]["value"],120)
        self.assertEqual(result["observed_totals"]["estimated_minutes_watched"]["observed_videos"],1)
        short=next(x for x in result["formats"] if x["format"]=="short")
        self.assertEqual(short["subscribers_per_1000"],20)
        self.assertFalse(result["complete"])
        p["rows"].append({**p["rows"][0],"views":1})
        with self.assertRaises(ValueError): summarize(p)

class RuntimeAndExperiments(unittest.TestCase):
    def test_runtime_comparison(self):
        from runtime_preflight import compare
        a={"platform":{"system":"Windows"},"packages":{"pillow":"12"},"tools":{},"models":{}}
        b={**a,"packages":{"pillow":"13"}}
        self.assertEqual(compare(a,b)["package_changes"]["pillow"],{"expected":"12","actual":"13"})
    def test_experiment_requires_matched_complete_data(self):
        from experiment_evaluator import evaluate
        segment={"format":"longform","traffic_source":"search","window_days":7}
        data={**segment,"metric":"ctr_pct","minimum_effect":.5,
              "control":[{**segment,"video_id":f"c{i}","impressions":1000,"ctr_pct":3} for i in range(3)],
              "treatment":[{**segment,"video_id":f"t{i}","impressions":1000,"ctr_pct":4} for i in range(3)]}
        self.assertEqual(evaluate(data)["status"],"candidate_improvement")
        data["treatment"][0]["ctr_pct"]=None
        self.assertEqual(evaluate(data)["status"],"insufficient_evidence")
        data["treatment"][0]["window_days"]=28
        with self.assertRaises(ValueError): evaluate(data)

    def test_published_retention_uses_actual_period_and_id(self):
        from publication import map_report
        episode={"beats":[{"id":"a","text":"A"},{"id":"b","text":"B"}]}
        lines=[{"text":"A","start":0,"end":4},{"text":"B","start":5,"end":9}]
        bind={"video_id":"abcdefghijk","published_on":"2026-01-01","duration_seconds":10,"video_sha256":"fixture","same_edit_confirmed":True}
        report={"video_id":"abcdefghijk","date_from":"2026-01-01","date_to":"2026-03-31","traffic_source":"all",
                "points":[{"elapsed_video_time_ratio":.1,"audience_watch_ratio":1.2},{"elapsed_video_time_ratio":.2,"audience_watch_ratio":.8},{"elapsed_video_time_ratio":.8,"audience_watch_ratio":.6}]}
        result=map_report(episode,lines,bind,report)
        self.assertEqual(result["window_type"],"calendar_period")
        self.assertNotIn("window_days",result)
        self.assertEqual(result["scenes"][0]["observed_drop_pp"],40)
        report["video_id"]="abcdefghijl"
        with self.assertRaises(ValueError): map_report(episode,lines,bind,report)

    def test_shorts_experiment_does_not_use_raw_plays(self):
        from experiment_evaluator import evaluate
        segment={"format":"short","traffic_source":"feed","window_days":7}
        data={**segment,"metric":"subscribers_per_1000","minimum_effect":1,"minimum_exposure":3,
              "control":[{**segment,"video_id":f"c{i}","views":1000,"subscribers_gained":1} for i in range(3)],
              "treatment":[{**segment,"video_id":f"t{i}","views":1000,"subscribers_gained":2} for i in range(3)]}
        result=evaluate(data)
        self.assertEqual(result["exposure_metric"],"engaged_views")
        self.assertEqual(result["status"],"insufficient_evidence")
