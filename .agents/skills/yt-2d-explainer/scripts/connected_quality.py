"""Rendered libass caption mask sampling and connected-scene geometric review."""
import re, subprocess, tempfile
from pathlib import Path
from episode_schema import load
from scene_graph import subject_bounds
from voice_timing import schedules

def overlaps(a,b):
    return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])

def caption_masks(words,aspect,duration,placements=None):
    # Actual libass rasterization of the same ASS track against black at draft
    # resolution. Bright glyph bounding box plus conservative outline padding.
    from render_2d import write_ass_captions
    w,h=(540,960) if aspect=="9:16" else (960,540)
    with tempfile.TemporaryDirectory() as d:
        write_ass_captions(words,Path(d)/"captions.ass",aspect,flat=True,placements=placements)
        p=subprocess.run(["ffmpeg","-hide_banner","-nostats","-f","lavfi","-i",f"color=black:s={w}x{h}:r=4:d={duration:.6f}","-vf","ass=filename=captions.ass,bbox=min_val=35","-an","-f","null","-"],cwd=d,capture_output=True,text=True,check=True)
    result=[]
    for line in p.stderr.splitlines():
        m=re.search(r"pts_time:([\d.]+).*?x1:(\d+) x2:(\d+) y1:(\d+) y2:(\d+)",line)
        if m:
            t,x1,x2,y1,y2=map(float,m.groups())
            result.append((t,[max(0,(x1-8)/w),max(0,(y1-8)/h),min(1,(x2+9)/w),min(1,(y2+9)/h)]))
    if not result: raise ValueError("No rendered caption masks detected")
    return result

def report(beats,project,aspect,folder=None):
    from media_validation import check_words, audio_duration
    from render_safety import check_lines
    from render_2d import compute_beat_durations,caption_placements
    project=Path(project)
    lines=load(project/"data/lines.json")["lines"];words=load(project/"data/words.json")
    duration=audio_duration(project/"data/narration.wav");check_lines(beats,lines,duration);check_words(lines,words)
    ds=compute_beat_durations(lines,duration); windows,warnings=schedules(beats,words,ds)
    masks=caption_masks(words,aspect,duration,caption_placements(beats))
    blocked=set(); elapsed=0; samples=0
    for index,(b,d,ws) in enumerate(zip(beats,ds,windows)):
        scene=b["scene"]
        if scene.get("style") not in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):elapsed+=d;continue
        if scene.get("style") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
            from part_quality import check_beat
            if folder is None: folder=project/"renders"/("beats_"+aspect.replace(":","x"))
            geo=load(Path(folder)/f"geometry_{index:03d}.json")
            problems,n=check_beat(b,geo,elapsed,d,masks,ws)
            blocked.update(f"{b['id']}: {p}" for p in problems); samples+=n; elapsed+=d; continue
        for t,mask in masks:
            if elapsed<=t<elapsed+d:
                samples+=1
                for lid,box in subject_bounds(scene,(t-elapsed)/d,ws).items():
                    if overlaps(box,mask):blocked.add(f"{b['id']}: {lid} intersects sampled rendered caption")
        # Check all authored keyframe times, event boundaries and 4 Hz samples,
        # even when no caption is visible.
        times={0,.15,.5,.9,1}
        times.update(i/(4*d) for i in range(int(4*d)+1))
        for a,z in ws.values():times.update((a,(a+z)/2,z))
        for l in scene["layers"]:
            event=next((e for e in scene["graph"].get("events",[]) if l["id"] in e["layers"]),None)
            a,z=ws[event["id"]] if event else (0,1)
            times.update(a+(z-a)*f["t"] for f in l["keyframes"])
        for t in sorted(times):
            for lid,box in subject_bounds(scene,t,ws).items():
                limit=[.02,.04,.90,.88] if aspect=="9:16" else [.01,.01,.99,.99]
                if box[0]<limit[0] or box[1]<limit[1] or box[2]>limit[2] or box[3]>limit[3]:
                    blocked.add(f"{b['id']}: {lid} leaves critical subject safe area")
        elapsed+=d
    return {"blocked":sorted(blocked),"warnings":warnings,"caption_samples":samples,"event_windows":windows,
            "note":("Time-aligned rendered critical-part bounds and caption masks (conservative rectangles)." if any(b["scene"].get("style") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats) else "Sampled actual bright-caption masks and conservative projected layer boxes; not semantic or pixel-perfect collision detection.")}
