"""Actual encoded screen-region samples; QA proxy, not semantic approval."""
import io
import math
import subprocess
from PIL import Image, ImageChops, ImageStat

def regional_delta(frames,box):
    x,y,X,Y=box
    crops=[im.crop((x,y,X,Y)).convert("RGB") for im in frames]
    return max(sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/765 for i,a in enumerate(crops) for b in crops[i+1:])

def evidence(video,episode,geometry,windows,fps=12):
    result=[]; warnings=[]
    for b,g,ws in zip(episode["beats"],geometry,windows):
        at,d=g["timing"]; scale=.5
        for tr in b["scene"]["behaviors"]:
            lo,hi=ws[tr["event"]]
            # Keep all timestamps within this beat, not the following cut.
            times=[lo+(hi-lo)*x for x in (0,.5,1)]
            frames=[]; boxes=[]; actual=[]
            for t in times:
                sec=min(at+d-1/fps,max(at,at+t*d))
                nearest=min(g["samples"],key=lambda x:abs(x["progress"]-t))
                box=nearest["parts"][tr["subject"]]["box"]
                boxes.append(box); actual.append(sec)
                proc=subprocess.run(["ffmpeg","-nostdin","-v","error","-ss",f"{max(0,sec):.6f}","-i",str(video),"-frames:v","1","-f","image2pipe","-vcodec","png","-threads","1","-"],capture_output=True,check=True,timeout=60)
                with Image.open(io.BytesIO(proc.stdout)) as im:frames.append(im.convert("RGB"))
            w,h=frames[0].size
            bounds=[max(0,math.floor(min(i[0] for i in boxes)*scale)),max(0,math.floor(min(i[1] for i in boxes)*scale)),min(w,math.ceil(max(i[2] for i in boxes)*scale)),min(h,math.ceil(max(i[3] for i in boxes)*scale))]
            if bounds[2]<=bounds[0] or bounds[3]<=bounds[1]:
                warnings.append(b["id"]+": encoded subject region missing");continue
            delta=regional_delta(frames,bounds)
            result.append({"beat":b["id"],"clause":tr["clause"],"event":tr["event"],"subject":tr["subject"],"seconds":actual,"crop":bounds,"pixel_delta":round(delta,8)})
            if delta<.001:warnings.append(b["id"]+": encoded subject region shows little change for "+tr["event"])
    return result,warnings
