"""Content-addressed local frame segments; corruption or partial writes are cache misses."""
import os, tempfile
from pathlib import Path
from episode_schema import digest, load, save
from release_manifest import sha

def key(beat_key, schedule, width,height,fps,count,elapsed,encoded,duration,index,total,browser):
    return digest([beat_key,schedule,width,height,fps,count,elapsed,encoded,duration,index,total,browser,92])

def replay(folder, k, count, pipe):
    p=Path(folder)/f"{k}.mjpeg"; meta=p.with_suffix(".json")
    try:
        m=load(meta)
        if m!={"frames":count,"sha256":sha(p)}:return False
    except (OSError,ValueError):return False
    with p.open("rb") as f:
        for data in iter(lambda:f.read(1024*1024),b""):pipe.write(data)
    return True

def capture(folder,k,count,frames,pipe):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    p=folder/f"{k}.mjpeg"
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
        tmp=Path(f.name)
        try:
            n=0
            for frame in frames: f.write(frame);pipe.write(frame);n+=1
            if n!=count:raise ValueError("Incomplete frame segment")
            f.close()
            os.replace(tmp,p)
            save(p.with_suffix(".json"),{"frames":n,"sha256":sha(p)})
        finally:tmp.unlink(missing_ok=True)
