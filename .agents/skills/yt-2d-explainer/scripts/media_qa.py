"""Native offline post-render QA. Structural evidence, never human creative approval."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import subprocess
from media_validation import probe
from release_manifest import sha
from episode_schema import save, load

VERSION=1
TARGET=-15
PEAK=-1.5

def run(args, timeout=1800):
    return subprocess.run(args, capture_output=True, text=True, errors="replace",timeout=timeout)

def intervals(log,kind,duration):
    # ffmpeg emits start/end on separate lines for silence/freeze, same for black.
    starts=[]; out=[]
    for key,value in re.findall(r"\b("+kind+r"_start|"+kind+r"_end):\s*(-?\d+(?:\.\d+)?)",log):
        t=max(0,float(value))
        if key.endswith("_start"): starts.append(t)
        elif starts: out.append([starts.pop(0),t])
    out.extend([t,duration] for t in starts)
    return out

def overlap(a,b):
    return max(0,min(a[1],b[1])-max(a[0],b[0]))

def planned(beat_list, durations, windows):
    """Absolute expected animation intervals. Static explanatory holds stay reviewable."""
    result=[]; at=0
    for beat,dur,window in zip(beat_list,durations,windows):
        for e in beat["scene"]["graph"].get("events",[]):
            if e["id"] in window:
                a,b=window[e["id"]];result.append([at+a*dur,at+b*dur])
        at+=dur
    return result

def dark_content(path,interval):
    """Conservative local decoded-frame check. Test every frame in the flagged
    interval (not caption band); visible contrast is evidence of nonblankness,
    not creative quality. Ambiguous cases retain the original blocker."""
    import io
    from PIL import Image
    start,end=interval
    if end<=start:return False
    proc=subprocess.run(["ffmpeg","-nostdin","-v","error","-ss",str(start),"-i",str(path),"-t",str(end-start),
                         "-an","-vf","scale=160:160:flags=area","-pix_fmt","rgb24","-f","rawvideo","-threads","1","-"],
                         capture_output=True,check=True,timeout=90)
    frame=160*160*3; raw=proc.stdout
    if not raw or len(raw)%frame:return False
    for i in range(0,len(raw),frame):
        im=Image.frombytes("RGB",(160,160),raw[i:i+frame]).crop((0,20,160,130)).convert("L")
        hist=im.histogram()
        # Exclude mere compression noise and a few isolated dots.
        if sum(hist[55:])<im.width*im.height*.004 or im.getextrema()[1]-im.getextrema()[0]<35:
            return False
    return True

def inspect(path,aspect,fps,expected_duration,scale=1,words=None,motion=None,*,directed_dark=False):
    path=Path(path); issues=[]; warnings=[]
    r={"version":VERSION,"video_sha256":sha(path),"issues":issues,"warnings":warnings,"decode_ok":False}
    try:
        info=probe(path)
        streams=info["streams"]; v=[s for s in streams if s["codec_type"]=="video"];a=[s for s in streams if s["codec_type"]=="audio"]
        if len(v)!=1 or len(a)!=1:raise ValueError("Require exactly one video and one audio stream")
        v,a=v[0],a[0]; vd,ad=float(v["duration"]),float(a["duration"])
        expected=(1080,1920) if aspect=="9:16" else (1920,1080)
        if aspect not in ("9:16","16:9") or not all(math.isfinite(x) and x>0 for x in (vd,ad,expected_duration)):raise ValueError("Invalid media timing/aspect")
        r.update(video_seconds=vd,audio_seconds=ad,av_delta_sec=abs(vd-ad),width=v["width"],height=v["height"],fps=str(v["avg_frame_rate"]))
        if (v["width"],v["height"])!=tuple(int(x*scale) for x in expected) or Fraction(v["avg_frame_rate"])!=fps or v["codec_name"]!="h264" or a["codec_name"]!="aac":issues.append("Wrong dimensions, FPS or codec")
        if abs(vd-ad)>.1 or abs(vd-expected_duration)>.1 or abs(ad-expected_duration)>.1 or abs(float(v.get("start_time",0))-float(a.get("start_time",0)))>.1:issues.append("A/V duration or start mismatch")
        proc=run(["ffmpeg","-nostdin","-hide_banner","-v","info","-xerror","-i",str(path),"-map","0:v:0","-map","0:a:0","-vf","blackdetect=d=0.2:pix_th=0.10,freezedetect=n=0.001:d=1","-af","silencedetect=noise=-45dB:d=1,ebur128=peak=true","-f","null","-"])
        r["decode_ok"]=proc.returncode==0
        if not r["decode_ok"]:issues.append("Full media decode failed")
        log=proc.stderr
        for k in ("black","freeze","silence"):r[k]=intervals(log,k,max(vd,ad))
        if r["black"]:
            r["dark_content_review"]=[]
            for interval in r["black"]:
                if directed_dark and dark_content(path,interval):
                    r["dark_content_review"].append(interval)
                    warnings.append("Dark scene with visible contrast; independently review content "+str(interval))
                else:
                    issues.append("Black frame sequence")
        for interval in r["freeze"]:
            if motion is None or any(overlap(interval,w)>=.75 for w in motion):
                issues.append("Unexpected freeze "+str(interval))
            elif interval[1]-interval[0]>=4:warnings.append("Review long comprehension hold "+str(interval))
        speech=[[float(w["s"]),float(w["e"])] for w in words] if words is not None else None
        for interval in r["silence"]:
            if speech is None or sum(overlap(interval,w) for w in speech)>=.5:issues.append("Silence during expected narration "+str(interval))
        # Parse the last integrated summary, not momentary values.
        summary=log.rsplit("Integrated loudness:",1)[-1]
        li=re.search(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS",summary)
        pk=re.search(r"True peak:\s*Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS",summary)
        r["integrated_lufs"]=float(li.group(1)) if li else None
        r["true_peak_dbtp"]=float(pk.group(1)) if pk else None
        if r["integrated_lufs"] is None or abs(r["integrated_lufs"]-TARGET)>1:issues.append("Loudness outside -15 LUFS ±1")
        if r["true_peak_dbtp"] is None or r["true_peak_dbtp"]>PEAK:issues.append("Excessive or unknown true peak")
    except (ValueError,KeyError,TypeError,ZeroDivisionError,OSError,subprocess.SubprocessError) as e:issues.append("Media QA unavailable: "+str(e))
    return r

def normalize_audio(source,target):
    """Two-pass measured loudnorm; reserve AAC peak headroom; do not trim silence."""
    filt="loudnorm=I=-15:TP=-2.5:LRA=11"
    first=run(["ffmpeg","-nostdin","-hide_banner","-i",str(source),"-af",filt+":print_format=json","-f","null","-"])
    if first.returncode:raise ValueError("Loudness analysis failed")
    match=re.search(r'\{\s*"input_i".+?\}',first.stderr,re.S)
    if not match:raise ValueError("Loudness measurement missing")
    m=json.loads(match.group()); fields={"measured_I":"input_i","measured_TP":"input_tp","measured_LRA":"input_lra","measured_thresh":"input_thresh","offset":"target_offset"}
    if not all(math.isfinite(float(m[v])) for v in fields.values()):raise ValueError("Nonfinite audio loudness")
    second=run(["ffmpeg","-nostdin","-v","error","-y","-i",str(source),"-af",filt+":"+":".join(k+"="+str(m[v]) for k,v in fields.items())+":linear=true","-ar","48000","-c:a","pcm_s16le",str(target)])
    if second.returncode:raise ValueError("Audio normalization failed")
    from media_validation import audio_duration
    if abs(audio_duration(source)-audio_duration(target))>.02:raise ValueError("Normalization changed audio duration")
    return target

def contact_sheet(video,out,duration,samples=12):
    """Timestamped actual MP4 frames, not reconstructed storyboard previews."""
    import io
    from PIL import Image,ImageDraw
    if not 1<=samples<=24 or not math.isfinite(duration) or duration<=0:raise ValueError("Invalid contact sheet sampling")
    cols=4;tile=(240,264);sheet=Image.new("RGB",(cols*tile[0],math.ceil(samples/cols)*tile[1]),"#172334");draw=ImageDraw.Draw(sheet)
    for i in range(samples):
        at=duration*i/samples
        result=subprocess.run(["ffmpeg","-nostdin","-v","error","-ss",str(at),"-i",str(video),"-frames:v","1","-f","image2pipe","-vcodec","png","-"],capture_output=True,check=True,timeout=60)
        with Image.open(io.BytesIO(result.stdout)) as im:
            im.thumbnail((tile[0]-8,tile[1]-24));x=i%cols*tile[0];y=i//cols*tile[1]
            sheet.paste(im,(x+(tile[0]-im.width)//2,y))
            draw.text((x+6,y+tile[1]-20),f"{at:.2f}s",fill="white")
    sheet.save(out,format="PNG")

def check_report(path, report):
    doc=load(report)
    if doc.get("version")!=VERSION or doc.get("video_sha256")!=sha(path) or doc.get("decode_ok") is not True or doc.get("issues")!=[]:
        raise ValueError("Current passing post-render media QA required")
    if not isinstance(doc.get("warnings"),list):raise ValueError("Media QA warnings missing")
    return doc

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("video",type=Path);p.add_argument("--aspect",choices=["9:16","16:9"],required=True);p.add_argument("--fps",type=int);p.add_argument("--profile",choices=["opening","animatic","production"]);p.add_argument("--duration",type=float,required=True);p.add_argument("--draft",action="store_true");p.add_argument("--out",type=Path,required=True);p.add_argument("--sheet",type=Path)
    a=p.parse_args()
    if a.profile:
        fps,scale=(30,1) if a.profile=="production" else (12,.5)
        if a.fps is not None and a.fps!=fps:p.error("FPS contradicts declared profile")
        if a.draft and scale==1:p.error("Draft contradicts production profile")
    else:
        if a.fps is None:p.error("Supply --fps or --profile")
        fps,scale=a.fps,.5 if a.draft else 1
    r=inspect(a.video,a.aspect,fps,a.duration,scale, directed_dark=a.profile is not None);save(a.out,r);print(json.dumps(r,indent=2))
    if a.sheet and r["decode_ok"]:contact_sheet(a.video,a.sheet,r["video_seconds"])
    raise SystemExit(bool(r["issues"]))
