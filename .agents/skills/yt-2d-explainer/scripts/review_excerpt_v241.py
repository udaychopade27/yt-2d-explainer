"""Bounded, isolated 15–25s review excerpts. Never production approval."""
import copy
import shutil
import subprocess
from pathlib import Path
from episode_schema import digest,load,save,validate
from release_manifest import sha
from media_validation import audio_duration,check_words
from render_safety import check_lines,preview_key

def source_hashes(project):
    return {x:sha(project/"data"/x) for x in ("lines.json","words.json","narration.wav")}

def choose(lines,duration,start=0,end=None):
    """Whole consecutive beats; explicit beat range or first prefix >=15s."""
    if type(start) is not int or start<0 or start>=len(lines):raise ValueError("Invalid excerpt start")
    at=0 if start==0 else float(lines[start]["start"])
    boundaries=[float(l["start"]) for l in lines]+[duration]
    if end is None:
        end=next((i for i in range(start+1,len(lines)+1) if boundaries[i]-at>=15),None)
    if type(end) is not int or not start<end<=len(lines) or not 15<=boundaries[end]-at<=25:
        raise ValueError("Review excerpt must contain whole beats totaling 15–25 seconds")
    return start,end,at,boundaries[end]

def slice_inputs(ep,project,out,start=0,end=None):
    lines=load(project/"data/lines.json")["lines"];words=load(project/"data/words.json")
    duration=audio_duration(project/"data/narration.wav")
    check_lines(ep["beats"],lines,duration);check_words(lines,words)
    lo,hi,at,stop=choose(lines,duration,start,end)
    selected=copy.deepcopy(ep["beats"][lo:hi])
    sliced=[{**l,"start":float(l["start"])-at,"end":float(l["end"])-at} for l in lines[lo:hi]]
    caption=[{**w,"line":w["line"]-lo,"s":float(w["s"])-at,"e":float(w["e"])-at} for w in words if lo<=w["line"]<hi]
    data=out/"data";data.mkdir(parents=True,exist_ok=False)
    subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(project/"data/narration.wav"),"-ss",str(at),"-t",str(stop-at),"-c:a","pcm_s16le",str(data/"narration.wav")],check=True)
    length=audio_duration(data/"narration.wav")
    check_lines(selected,sliced,length);check_words(sliced,caption)
    save(data/"lines.json",{"lines":sliced});save(data/"words.json",caption)
    # Local vector assets and original content only, preserve paths safely.
    from cinematic import asset_paths
    from render_safety import asset_path
    for rel in asset_paths(selected):
        dst=out/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(asset_path(project,rel),dst)
    return selected,sliced,caption,length,{"start":lo,"end_exclusive":hi,"source_interval":[at,stop],"beat_ids":[b["id"] for b in selected]}

def render(ep,project,out,start=0,end=None):
    from render_2d import (TEMPLATE_HTML,compute_beat_durations,render_preview_frames,render_animated_video,
                            write_ass_captions,caption_placements,connected_schedules)
    from visual_quality import write_motion
    from media_qa import inspect,planned,normalize_audio,contact_sheet
    from validation_v239 import aggregate
    from encoded_evidence_v239 import evidence
    validate(ep)
    if "director_v241" not in ep:raise ValueError("Use V2.4.1 execution project")
    project=Path(project).resolve();out=Path(out).resolve()
    if out.exists():raise FileExistsError(out)
    hashes=source_hashes(project)
    beats,lines,words,length,selection=slice_inputs(ep,project,out,start,end)
    durations=compute_beat_durations(lines,length);aspect=ep["aspect"]
    folder=out/"geometry"
    render_preview_frames(beats,out,folder,aspect,durations=durations)
    key=preview_key(beats,out,aspect,TEMPLATE_HTML)
    report=write_motion(beats,folder,key,out,aspect)
    ass=out/"captions.ass";write_ass_captions(words,ass,aspect,flat=True,placements=caption_placements(beats))
    audio=normalize_audio(out/"data/narration.wav",out/"data/master.wav")
    clip=out/"DRAFT_review_excerpt.mp4"
    render_animated_video(beats,durations,out,audio,ass,clip,aspect,12,draft_scale=.5)
    windows,_=connected_schedules(beats,out,durations)
    qa=inspect(clip,aspect,12,length,.5,words,planned(beats,durations,windows),directed_dark=True)
    save(clip.with_suffix(".qa.json"),qa)
    if qa["decode_ok"]:contact_sheet(clip,out/"frames.png",qa["video_seconds"])
    region=[];missing=[]
    try:
        geometry=[load(folder/f"geometry_{i:03d}.json") for i in range(len(beats))]
        region,warnings=evidence(clip,{"beats":beats},geometry,windows)
        qa["warnings"].extend(warnings)
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as exc:missing.append("Encoded evidence: "+str(exc))
    if source_hashes(project)!=hashes:raise ValueError("Source audio changed")
    result=aggregate(report,qa,missing);result["encoded_subject_samples"]=region
    save(out/"validation.json",result)
    artifacts=[clip,clip.with_suffix(".qa.json"),folder/"motion_manifest.json",ass,out/"validation.json",*sorted(folder.glob("geometry_*.json"))]
    if (out/"frames.png").exists():artifacts.append(out/"frames.png")
    manifest={"mode":"review_excerpt","profile":{"fps":12,"scale":.5,"aspect":aspect},"episode_sha256":digest(ep),
              "source_inputs":hashes,"selection":selection,"excerpt_inputs":source_hashes(out),
              "artifacts":{str(p.relative_to(out)):sha(p) for p in artifacts},
              "creative_approved":False,"publication_eligible":False}
    save(out/"excerpt_manifest.json",manifest)
    return result

def verify_manifest(ep,project,out):
    project,out=Path(project),Path(out); m=load(out/"excerpt_manifest.json")
    if m["mode"]!="review_excerpt" or m["episode_sha256"]!=digest(ep) or m["source_inputs"]!=source_hashes(project) or m["excerpt_inputs"]!=source_hashes(out) or m["creative_approved"] is not False or m["publication_eligible"] is not False:
        raise ValueError("Stale or invalid review excerpt")
    selection=m["selection"]; lines=load(project/"data/lines.json")["lines"]
    lo,hi,at,stop=choose(lines,audio_duration(project/"data/narration.wav"),selection["start"],selection["end_exclusive"])
    if selection!={"start":lo,"end_exclusive":hi,"source_interval":[at,stop],"beat_ids":[b["id"] for b in ep["beats"][lo:hi]]} or m["profile"]!={"fps":12,"scale":.5,"aspect":ep["aspect"]}:raise ValueError("Invalid excerpt selection/profile")
    required={"DRAFT_review_excerpt.mp4","DRAFT_review_excerpt.qa.json","geometry/motion_manifest.json","captions.ass","validation.json",*[f"geometry/geometry_{i:03d}.json" for i in range(hi-lo)]}
    if load(out/"DRAFT_review_excerpt.qa.json")["decode_ok"]:required.add("frames.png")
    if set(m["artifacts"])!=required:raise ValueError("Incomplete excerpt evidence")
    for name,value in m["artifacts"].items():
        p=(out/name).resolve()
        if not p.is_relative_to(out.resolve()) or sha(p)!=value:raise ValueError("Stale excerpt artifact")
    return m
