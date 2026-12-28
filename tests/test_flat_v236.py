"""Narrative and real FFmpeg regression fixtures, independent of pilot topics."""
import copy,io,os,shutil,subprocess,tempfile,unittest,zipfile
from pathlib import Path,PurePosixPath
from PIL import Image
from test_flat_v235 import new_fixture
from test_flat_v22 import audio_fixture,words_for
from episode_schema import digest,load,save
from creative_v236 import bind,validate_episode,rendered_issues
from cinematic import validate_scene
from thumbnail_history_v235 import collect,archive_member
from media_qa import inspect,normalize_audio,check_report,intervals,contact_sheet
from asset_library import catalog,make_layer

def specimen(aspect="9:16"):
    b=new_fixture(aspect);s=b["scene"];s["style"]="flat_v2_3_6"
    s["editorial_shot"]["focal"]="assembly:container";s["editorial_shot_sha256"]=digest(s["editorial_shot"])
    s["visual_story"]["clauses"]["c"]["observable_action"]="Bright dot moves downward inside the outlined vessel"
    s["visual_story"]["clauses"]["c"]["observable_result"]="Bright dot ends lower than its starting position"
    s["visual_story"]["shot_parts"]=["assembly:container"];s["visual_story_sha256"]=digest(s["visual_story"])
    row={"focus":"assembly:container","start":"small particle above vessel base","motion":{"e":"particle travels toward the base"},"end":"particle rests on vessel floor","information_gain":"density causes vertical separation","composition":{"framing":"large vessel fills view","contrast":"bright particle against vessel","depth":"flat cutaway isolates interior","recognition":"wall and open top"},"hold_reason":""}
    story={"central_question":"Why does the particle sink?","opening_poster":"Particle suspended inside vessel","visual_thesis":"Show vertical position changes","signature_beat":b["id"],"payoff":"Particle rests at bottom","chapters":[{"id":"settling","beats":[b["id"]],"question":"Why does particle move","payoff":"Particle reaches vessel bottom"}]}
    bind({"beats":[b]},{"narrative_design":{"script_sha256":digest([(b["id"],b["text"],b["claim_ids"])]),"story":story,"shots":{b["id"]:row}}});return b

class V236(unittest.TestCase):
    def test_contract(self):
        b=specimen();validate_scene(b);validate_episode({"beats":[b]})
        b["scene"]["narrative_shot"]["start"]=b["text"]
        b["scene"]["narrative_shot_sha256"]=digest(b["scene"]["narrative_shot"])
        with self.assertRaisesRegex(ValueError,"independently"):validate_scene(b)
    def test_materializer_integration(self):
        from flat_v2 import build
        b=specimen();s=b["scene"];bid=b["id"]
        ep={"schema_version":2,"topic":"Particle motion","format":"short","target_seconds":50,"aspect":"9:16","beats":[{k:v for k,v in b.items() if k!="scene"}]}
        lock=digest([(bid,b["text"],b["claim_ids"])])
        assignment={"visual_standard":"flat_v2_3_6","episode_sha256":digest(ep),"semantic_author":"fixture author","beats":{bid:s},
                    "semantic_plan":{"script_sha256":lock,"beats":{bid:s["semantic_plan"]}},
                    "creative_plan":{"script_sha256":lock,"beats":{bid:s["creative_plan"]}},
                    "direction_plan":{"script_sha256":lock,"direction":s["creative_direction"],"shots":{bid:s["editorial_shot"]}},
                    "visual_story_plan":{"script_sha256":lock,"beats":{bid:s["visual_story"]}},
                    "narrative_design":{"script_sha256":lock,"story":s["narrative_story"],"shots":{bid:s["narrative_shot"]}}}
        self.assertEqual(build(ep,assignment)["visual_standard"],"flat_v2_3_6")
        del assignment["narrative_design"]
        with self.assertRaisesRegex(ValueError,"narrative design"):build(ep,assignment)
    def test_motion_and_chapter(self):
        b=specimen();s=b["scene"];s["narrative_shot"]["motion"]={};s["narrative_shot_sha256"]=digest(s["narrative_shot"])
        with self.assertRaisesRegex(ValueError,"actual event"):validate_scene(b)
        b=specimen();s=b["scene"];s["narrative_story"]["chapters"][0]["beats"]=["missing"];s["narrative_story_sha256"]=digest(s["narrative_story"])
        with self.assertRaisesRegex(ValueError,"partition"):validate_episode({"beats":[b]})
    def test_focal_scale(self):
        b=specimen();part={"visible":True,"painted":True,"box":[1,1,9,9]}
        d={"width":100,"height":200,"samples":[{"parts":{"assembly:container":part}}]}
        self.assertTrue(rendered_issues(b,d));part["box"]=[5,5,50,50];self.assertFalse(rendered_issues(b,d))
    def test_original_art_catalog(self):
        from illustration_v236 import PROFILES
        from visual_contract import parts
        from render_safety import validate_svg
        for aspect in ("9:16","16:9"):
            for name in catalog()["v236_illustrations"]:
                l=make_layer({"category":"prop","asset":name,"id":"p","role":"subject","box":[0,0,100,100]},aspect,"flat_v2_3_6")
                validate_svg(l["svg"]);self.assertTrue({f"p:{x}" for x in PROFILES[name]}<=parts({"layers":[l]}).keys())
            for name in catalog()["v236_environments"]:
                validate_svg(make_layer({"category":"environment","asset":name,"id":"b","role":"background","box":[0,0,100,100]},aspect,"flat_v2_3_6")["svg"])
    def test_archive_prefix_and_ambiguity(self):
        raw=io.BytesIO();Image.new("RGB",(32,32),"orange").save(raw,format="PNG")
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);z=p/"prefix.zip"
            with zipfile.ZipFile(z,"w") as f:
                f.writestr("old/reports/demo/growth_v2/packaging.json",'[{"images":["assets/thumb.png"]}]')
                f.writestr("old/projects/demo/assets/thumb.png",raw.getvalue())
            self.assertEqual(len(collect([], [z],p/"new")["sources"]),1)
        for names,rel in [(["a/demo/assets/x","b/demo/assets/x"],"assets/x"),(["a/demo/assets/x"],"../assets/x")]:
            with self.assertRaises(ValueError):archive_member(names,PurePosixPath("reports/demo"),rel)
    def test_open_intervals(self):
        self.assertEqual(intervals("freeze_start: 2.1", "freeze", 6),[[2.1,6]])
    @unittest.skipUnless(os.environ.get("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_v236_browser_both_formats(self):
        from render_2d import render_preview_frames
        from visual_quality import geometry_evidence
        from voice_timing import schedules
        for aspect in ("9:16","16:9"):
            b=specimen(aspect)
            with tempfile.TemporaryDirectory() as td:
                p=Path(td);audio_fixture(p,b,2);render_preview_frames([b],p,p/"frames",aspect,durations=[2])
                w,_=schedules([b],words_for(b),[2]);_,issues=geometry_evidence([b],p/"frames",w);self.assertFalse(issues,issues)

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class MediaQA(unittest.TestCase):
    def ff(self,*args):
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*map(str,args)],check=True,capture_output=True)
    def test_real_media_and_negatives(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);wav=p/"source.wav";master=p/"master.wav";clean=p/"clean.mp4"
            self.ff("-f","lavfi","-i","sine=frequency=500:duration=4","-c:a","pcm_s16le",wav)
            normalize_audio(wav,master)
            self.ff("-f","lavfi","-i","testsrc2=size=540x960:rate=12:duration=4","-i",master,"-c:v","libx264","-threads","2","-c:a","aac","-shortest",clean)
            def qa(path,**kwargs):return inspect(path,"9:16",12,4,.5,**kwargs)
            r=qa(clean);self.assertEqual(r["issues"],[],r)
            report=p/"qa.json";save(report,r);check_report(clean,report)
            sheet=p/"frames.png";contact_sheet(clean,sheet,4,3);self.assertTrue(sheet.is_file())
            fixtures=[
                ("black",["-vf","drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,1,2)'"],"Black"),
                ("freeze",["-vf","tpad=start_duration=2:start_mode=clone,trim=duration=4"],"Unexpected freeze"),
                ("mute",["-af","volume=enable='between(t,1,3)':volume=0"],"Silence"),
                ("size",["-vf","scale=320:240"],"Wrong dimensions"),
                ("peak",["-af","volume=18dB"],"true peak"),
                ("delta",["-af","atrim=duration=2"],"A/V duration")]
            for name,args,expected in fixtures:
                dst=p/(name+".mp4");self.ff("-i",clean,*args,"-c:v","libx264","-threads","2","-c:a","aac",dst)
                q=qa(dst);self.assertTrue(any(expected in x for x in q["issues"]),(name,q))
                if name=="freeze":self.assertFalse(any("Unexpected freeze" in x for x in qa(dst,motion=[])["issues"]))
            damaged=p/"broken.mp4";damaged.write_bytes(clean.read_bytes()[:100]);self.assertFalse(qa(damaged)["decode_ok"])
            with self.assertRaises(ValueError):check_report(damaged,report)
