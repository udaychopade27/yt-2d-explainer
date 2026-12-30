"""Bounded evidence archive and content-addressed local narration/alignment reuse."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
from episode_schema import digest, load, save
from release_manifest import sha

LIMIT=100_000_000
MEDIA={".mp4",".png",".webp",".jpg",".jpeg"}
TEXT={".json",".csv",".md",".txt",".ass",".svg"}
EXCLUDE={"__pycache__",".git",".v232_frame_cache","node_modules","models","raw_frames"}
def pack(root, output, limit=LIMIT):
    """Select review artifacts, keep originals untouched, refuse oversize atomically."""
    root=Path(root).resolve();output=Path(output).resolve()
    if not 0<limit<=LIMIT:raise ValueError("Archive budget must be under 100 MB")
    if output.exists():raise FileExistsError(output)
    rows=[];seen={};omitted=[]
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root):continue
        rel=p.relative_to(root)
        if any(x in EXCLUDE or x.startswith(".") for x in rel.parts):continue
        if p.suffix.lower()==".wav":
            omitted.append({"path":rel.as_posix(),"sha256":sha(p),"bytes":p.stat().st_size});continue
        if p.suffix.lower() not in MEDIA|TEXT:continue
        if p.suffix.lower() in MEDIA and (p.name.startswith(("motion_","event_","beat_")) and "grid" not in p.name):continue
        h=sha(p)
        duplicate=seen.get(h)
        rows.append({"path":rel.as_posix(),"sha256":h,"bytes":p.stat().st_size,"stored_as":duplicate or rel.as_posix()})
        if not duplicate:seen[h]=rel.as_posix()
    if not rows:raise ValueError("No review evidence")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        tmp=Path(td)/"review.zip"
        with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for row in rows:
                if row["path"]==row["stored_as"]:
                    if sha(root/row["path"])!=row["sha256"]:raise ValueError("Evidence changed during packaging")
                    z.write(root/row["path"],row["path"])
            z.writestr("__review_manifest__.json",json.dumps({"files":rows,"original_audio":omitted,"omits":"raw frames, audio originals, binaries, duplicates; preserve locally","creative_approved":False},indent=2))
        if tmp.stat().st_size>=limit:raise ValueError("Archive exceeds budget; select shorter review excerpts, preserve full originals")
        with zipfile.ZipFile(tmp) as z:
            if z.testzip():raise ValueError("Archive integrity failed")
        os.replace(tmp,output)
    return {"path":str(output),"bytes":output.stat().st_size,"sha256":sha(output),"files":len(rows)}

def model_tree(path):
    p=Path(path)
    if not p.is_dir():raise ValueError("Provide local Whisper model directory, no automatic download")
    files=sorted((f.relative_to(p).as_posix(),sha(f)) for f in p.rglob("*") if f.is_file())
    if not files:raise ValueError("Empty local model")
    return files

def version(name):
    return importlib.metadata.version(name)
def audio_inputs(project, trusted, whisper_model):
    from voice import KDIR, FILES, ensure_models
    ensure_models(True,load(trusted))
    here=Path(__file__).parent
    voice=digest([sha(project/"script.json"),load(trusted),{n:sha(KDIR/n) for n in FILES},version("kokoro-onnx"),
                  {n:sha(here/n) for n in ("voice.py","voice_timing.py")}])
    return voice, digest([model_tree(whisper_model),version("faster-whisper"),{n:sha(here/n) for n in ("words.py","numeric_alignment.py")}])
def reusable(data, path, key, names):
    try:return load(path)=={"key":key,"outputs":{n:sha(data/n) for n in names}}
    except (OSError,ValueError):return False
def stamp(data,path,key,names):
    save(path,{"key":key,"outputs":{n:sha(data/n) for n in names}})
def prepare_audio(project, trusted, whisper_model):
    episode=Path(project)/"growth_v2/episode.json"
    if episode.is_file():
        ep=load(episode)
        if "director_v241" in ep:
            from review_v241 import require_board
            require_board(ep,project)
    project=Path(project);data=project/"data";data.mkdir(exist_ok=True)
    here=Path(__file__).parent
    v,w=audio_inputs(project,trusted,whisper_model);names=("narration.wav","lines.json")
    reused=reusable(data,data/"v24_voice_cache.json",v,names)
    if not reused:
        subprocess.run([sys.executable,str(here/"voice.py"),str(project),"--offline","--model-hashes",str(trusted)],check=True)
        stamp(data,data/"v24_voice_cache.json",v,names)
    episode=project/"growth_v2/episode.json"
    standard=load(episode).get("visual_standard") if episode.exists() else None
    k=digest([w,v,standard,sha(data/"narration.wav"),sha(data/"lines.json")])
    aligned=reusable(data,data/"v24_words_cache.json",k,("words.json",))
    if not aligned:
        subprocess.run([sys.executable,str(here/"words.py"),str(project),"--offline","--retry-lines","--model",str(whisper_model)],check=True)
        stamp(data,data/"v24_words_cache.json",k,("words.json",))
    return {"voice_reused":reused,"alignment_reused":aligned}
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("pack");a.add_argument("root",type=Path);a.add_argument("output",type=Path)
    a=sub.add_parser("audio");a.add_argument("project",type=Path);a.add_argument("--trusted",type=Path,required=True);a.add_argument("--whisper-model",type=Path,required=True)
    a=p.parse_args();print(json.dumps(pack(a.root,a.output) if a.cmd=="pack" else prepare_audio(a.project,a.trusted,a.whisper_model),indent=2))
if __name__=="__main__":main()
