"""Validate production inputs; these checks don't assert visual or editorial quality."""
import math
import re
import subprocess
import json
from pathlib import Path
from episode_schema import PROFILES, load
from render_safety import check_lines, asset_path

def probe(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                            capture_output=True, text=True, check=True, timeout=30)
    return json.loads(result.stdout)

def audio_duration(path):
    info = probe(path)
    if not any(s.get("codec_type") == "audio" for s in info["streams"]):
        raise ValueError("Narration has no audio stream")
    duration = float(info["format"]["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid narration duration")
    return duration

def check_words(lines, words):
    if not isinstance(words, list) or not words:
        raise ValueError("Word timings missing")
    expected = [(i, w) for i, line in enumerate(lines) for w in line["text"].split() if any(c.isalnum() for c in w)]
    actual = []
    previous = 0
    for word in words:
        i = word["line"]
        if type(i) is not int or not 0 <= i < len(lines):
            raise ValueError("Invalid caption line index")
        start, end = float(word["s"]), float(word["e"])
        low, high = float(lines[i]["start"]), float(lines[i]["end"])
        if not (math.isfinite(start) and math.isfinite(end) and low-.002 <= start <= end <= high+.002 and start >= previous-.002):
            raise ValueError("Caption timing out of bounds or overlapping")
        previous = end
        actual.append((i, word["w"]))
    if actual != expected:
        raise ValueError("Caption text does not match current narration")

def check_png(path, dimensions=None):
    from PIL import Image
    with Image.open(path) as im:
        if im.format != "PNG" or (dimensions and im.size != dimensions):
            raise ValueError(f"Invalid PNG format or dimensions: {path.name}")
        im.verify()

def audio_inputs(episode, project):
    audio = episode.get("audio", {})
    if not isinstance(audio, dict):
        raise ValueError("audio must be an object")
    # V2 audio assets are explicitly local and rights-tracked; legacy SFX lookup stays V1-only.
    for key in ("ambient",):
        if episode.get(key):
            asset_path(project, episode[key])
    for beat in episode["beats"]:
        if beat.get("sfx"):
            asset_path(project, beat["sfx"])
    duration = audio_duration(asset_path(project, "data/narration.wav"))
    low, high, _ = PROFILES[episode["format"]]
    if not low <= duration <= high:
        raise ValueError(f"Rendered narration duration {duration:.2f}s outside {low}..{high}s")
    if episode.get("visual_standard") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v333 import duration_check
        duration_check(episode);duration_check(episode,duration)
    lines = load(asset_path(project,"data/lines.json"))["lines"]
    check_lines(episode["beats"], lines, duration)
    check_words(lines, load(asset_path(project,"data/words.json")))
    return duration, lines

def verify_video(path, aspect, fps, expected_duration=None):
    from fractions import Fraction
    info = probe(path)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
    expected = (1080,1920) if aspect=="9:16" else (1920,1080)
    vdur, adur = float(video["duration"]), float(audio["duration"])
    if ((video["width"], video["height"]) != expected or Fraction(video["avg_frame_rate"]) != fps
        or video["codec_name"] != "h264" or audio["codec_name"] != "aac"
        or not all(math.isfinite(x) and x>0 for x in (vdur,adur)) or abs(vdur-adur)>2/fps
        or (expected_duration is not None and abs(vdur-expected_duration)>2/fps)):
        raise ValueError("Final video failed codec, resolution, FPS or A/V duration validation")
    return {"width":video["width"],"height":video["height"],"fps":fps,"video_seconds":vdur,"audio_seconds":adur}
