"""Synthetic runtime smoke; browser job opts in after installing Chromium."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/".agents/skills/yt-2d-explainer/scripts"))
from media_validation import verify_video

class MediaSmoke(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_video_probe_and_wrong_profile(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"test.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=black:size=1080x1920:rate=24",
                            "-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","0.5",
                            "-c:v","libx264","-threads","1","-pix_fmt","yuv420p","-c:a","aac",str(p)],check=True)
            self.assertEqual(verify_video(p,"9:16",24,.5)["fps"],24)
            with self.assertRaises(ValueError): verify_video(p,"16:9",24,.5)

    @unittest.skipUnless(os.getenv("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_real_browser_and_ffmpeg_both_aspects(self):
        from render_2d import render_animated_video,render_preview_frames,write_ass_captions
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); wav=p/"audio.wav"
            with wave.open(str(wav),"wb") as w:
                w.setparams((1,2,24000,0,"NONE","not compressed")); w.writeframes(b"\0\0"*12000)
            beats=[{"text":"Fixture","visual_type":"SVG_DIAGRAM","svg_code":'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><circle cx="100" cy="100" r="60" fill="#38bdf8"/></svg>'}]
            for aspect in ("16:9","9:16"):
                with self.subTest(aspect=aspect):
                    frames=render_preview_frames(beats,p,p/aspect.replace(":","x"),aspect,durations=[.5])
                    self.assertTrue(frames[0].is_file())
                    ass=p/"captions.ass"
                    write_ass_captions([{"line":0,"w":"Fixture","s":0,"e":.4}],ass,aspect)
                    out=p/"test.mp4"
                    render_animated_video(beats,[.5],p,wav,ass,out,aspect,24)
                    verify_video(out,aspect,24,.5)

    @unittest.skipUnless(os.getenv("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_cinematic_motion_both_aspects(self):
        from test_cinematic import fixture, artwork
        from render_2d import render_animated_video, render_preview_frames, write_ass_captions
        from visual_quality import motion_report
        from release_manifest import sha
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); wav=p/"audio.wav"
            with wave.open(str(wav),"wb") as w:
                w.setparams((1,2,24000,0,"NONE","not compressed")); w.writeframes(b"\0\0"*12000)
            beat=fixture()
            # Deliberately large independently moving subject so the pixel
            # motion heuristic can distinguish it on both aspect ratios.
            subject=beat["scene"]["layers"][0]
            subject["svg"]='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path fill="#f2b23e" d="M5 25 L95 25 L95 70 L5 70Z"/><polygon fill="#38bdf8" points="35,98 50,65 65,98"/></svg>'
            subject["box"]=[15,15,70,70]
            subject["keyframes"]=[{"t":0,"x":-22,"rotation":-15},{"t":1,"x":22,"rotation":15}]
            artwork(p/"art.png",0)
            beat["scene"]["layers"].insert(0,{"id":"background","role":"background","kind":"image","asset":"art.png","box":[0,0,100,100],"keyframes":[{"t":0},{"t":1}]})
            beat["scene"]["layers"].append({"id":"bubbles","kind":"particles","role":"effect","box":[0,0,100,100],
                "keyframes":[{"t":0},{"t":1}],"particles":{"count":15,"seed":42,"color":"#38bdf8","size":2,"dx":-15,"dy":-35}})
            for aspect in ("16:9","9:16"):
                with self.subTest(aspect=aspect):
                    folder=p/aspect.replace(":","x")
                    render_preview_frames([beat],p,folder,aspect,durations=[.5])
                    report=motion_report([beat],folder)
                    self.assertFalse(report["blocked"])
                    self.assertFalse(report["warnings"])
                    first=sha(folder/"motion_000_1.png")
                    render_preview_frames([beat],p,folder,aspect,durations=[.5])
                    self.assertEqual(first,sha(folder/"motion_000_1.png"))
                    out=p/"cinematic.mp4"
                    ass=p/"captions.ass"
                    write_ass_captions([{"line":0,"w":"Lever","s":0,"e":.4}],ass,aspect)
                    render_animated_video([beat],[.5],p,wav,ass,out,aspect,24)
                    verify_video(out,aspect,24,.5)
                    draft=p/"draft.mp4"
                    render_animated_video([beat],[.5],p,wav,ass,draft,aspect,12,draft_scale=.5)
                    from media_validation import probe
                    stream=next(s for s in probe(draft)["streams"] if s["codec_type"]=="video")
                    self.assertEqual((stream["width"],stream["height"]),(960,540) if aspect=="16:9" else (540,960))
                    self.assertEqual(stream["avg_frame_rate"],"12/1")

    @unittest.skipUnless(os.getenv("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_flat_offline_rig_and_native_layout(self):
        from test_flat_v2 import flat_beat
        from render_2d import render_animated_video,render_preview_frames,write_ass_captions
        from visual_quality import motion_report
        from release_manifest import sha
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); wav=p/"audio.wav"
            with wave.open(str(wav),"wb") as w:
                w.setparams((1,2,24000,0,"NONE","not compressed"));w.writeframes(b"\0\0"*12000)
            for aspect in ("16:9","9:16"):
                with self.subTest(aspect=aspect):
                    beat=flat_beat(aspect);folder=p/aspect.replace(":","x")
                    render_preview_frames([beat],p,folder,aspect,durations=[.5])
                    report=motion_report([beat],folder)
                    self.assertFalse(report["blocked"])
                    self.assertNotEqual(sha(folder/"motion_000_0.png"),sha(folder/"motion_000_2.png"))
                    first=sha(folder/"motion_000_1.png")
                    render_preview_frames([beat],p,folder,aspect,durations=[.5])
                    self.assertEqual(first,sha(folder/"motion_000_1.png"))
                    ass=p/"captions.ass";write_ass_captions([{"line":0,"w":"Lever","s":0,"e":.4}],ass,aspect,flat=True)
                    out=p/"flat.mp4"
                    render_animated_video([beat],[.5],p,wav,ass,out,aspect,24)
                    verify_video(out,aspect,24,.5)


    @unittest.skipUnless(os.getenv("RUN_RENDER_SMOKE")=="1","Explicit browser smoke only")
    def test_connected_cross_topic_render(self):
        from test_flat_v22 import gears,interaction,audio_fixture,words_for
        from render_2d import render_preview_frames,render_animated_video,write_ass_captions
        from release_manifest import sha
        from connected_quality import report
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for aspect,factory in (("9:16",gears),("16:9",interaction)):
                with self.subTest(aspect=aspect,topic=factory.__name__):
                    p=root/aspect.replace(":","x");p.mkdir();b=factory(aspect);audio_fixture(p,b)
                    folder=p/"preview"
                    render_preview_frames([b],p,folder,aspect,durations=[1])
                    self.assertNotEqual(sha(folder/"motion_000_0.png"),sha(folder/"motion_000_2.png"))
                    before=sha(folder/"motion_000_1.png")
                    render_preview_frames([b],p,folder,aspect,durations=[1])
                    self.assertEqual(before,sha(folder/"motion_000_1.png"))
                    # Render actual captioned clip; no final approval inferred.
                    ass=p/"captions.ass";write_ass_captions(words_for(b),ass,aspect,flat=True)
                    out=p/"connected.mp4"
                    render_animated_video([b],[1],p,p/"data/narration.wav",ass,out,aspect,24)
                    verify_video(out,aspect,24,1)
                    self.assertGreater(report([b],p,aspect)["caption_samples"],0)
