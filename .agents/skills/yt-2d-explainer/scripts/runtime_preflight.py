"""Read-only runtime inventory; no installs, downloads, environment secrets or media uploads."""
import argparse
import importlib.metadata as md
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path
from episode_schema import load,save
from release_manifest import sha

REQUIRED=("playwright","pillow","kokoro-onnx","faster-whisper","numpy","scipy")
MODELS=("kokoro-v1.0.onnx","voices-v1.0.bin")

def _command(args):
    try:
        r=subprocess.run(args,capture_output=True,text=True,timeout=20,check=False)
        return {"ok":r.returncode==0,"version":r.stdout.splitlines()[0] if r.returncode==0 and r.stdout else None}
    except (OSError,subprocess.SubprocessError): return {"ok":False,"version":None}

def inventory(*, model_dir=None,trusted=None,launch=False):
    packages={}
    for d in md.distributions():
        name=d.metadata.get("Name")
        if name: packages[re.sub(r"[-_.]+","-",name).lower()]=d.version
    packages=dict(sorted(packages.items()))
    missing=[p for p in REQUIRED if p not in packages]
    tools={name:_command([name,"-version"]) for name in ("ffmpeg","ffprobe")}
    pip_ok=_command([sys.executable,"-m","pip","check"])["ok"]
    model_dir=Path(model_dir) if model_dir else Path(os.environ.get("FACELESS_HOME",Path.home()/".faceless-shorts"))/"kokoro"
    models={}
    for n in MODELS:
        p=model_dir/n
        found=p.is_file()
        actual=sha(p) if found else None
        expected=(trusted or {}).get(n)
        models[n]={"present":found,"sha256":actual,"trusted_match":bool(expected and actual and actual==expected.lower()) if expected else None}
    browser={"status":"not_tested"}
    if launch:
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                kwargs={"executable_path":os.environ["YT_CHROMIUM_EXECUTABLE"]} if os.environ.get("YT_CHROMIUM_EXECUTABLE") else {}
                b=p.chromium.launch(**kwargs); page=b.new_page(); page.set_content("<p>preflight</p>")
                if page.locator("p").inner_text()!="preflight": raise ValueError("Unexpected page")
                b.close()
            browser={"status":"passed"}
        except Exception as exc:
            browser={"status":"failed","error_type":type(exc).__name__}
    blockers=[]
    if missing: blockers.append("Missing packages")
    if not pip_ok: blockers.append("pip check failed")
    if not all(t["ok"] for t in tools.values()): blockers.append("FFmpeg or ffprobe unavailable")
    if not all(m["present"] for m in models.values()): blockers.append("Kokoro model files unavailable")
    if not all(m["trusted_match"] is True for m in models.values()): blockers.append("Trusted model checksum verification not complete")
    if browser["status"]!="passed": blockers.append("Browser launch not verified")
    return {"platform":{"system":platform.system(),"release":platform.release(),"machine":platform.machine(),
                       "python":platform.python_version(),"implementation":platform.python_implementation()},
            "packages":packages,"missing":missing,"pip_check_ok":pip_ok,"tools":tools,"models":models,"browser":browser,
            "blockers":blockers,"status":"blocked" if blockers else "environment_checks_passed",
            "note":"Inventory is not a cryptographic package lock, nor an ASR/TTS or full production test."}

def compare(baseline,current):
    a,b=baseline["packages"],current["packages"]
    return {"platform_match":baseline["platform"]==current["platform"],
            "package_changes":{k:{"expected":a.get(k),"actual":b.get(k)} for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)},
            "tool_changes":{k:{"expected":baseline["tools"].get(k),"actual":current["tools"].get(k)} for k in sorted(set(baseline["tools"])|set(current["tools"])) if baseline["tools"].get(k)!=current["tools"].get(k)},
            "model_changes":{k:{"expected":baseline["models"].get(k),"actual":current["models"].get(k)} for k in sorted(set(baseline["models"])|set(current["models"])) if baseline["models"].get(k)!=current["models"].get(k)}}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model-dir",type=Path); ap.add_argument("--model-hashes",type=Path)
    ap.add_argument("--launch-browser",action="store_true"); ap.add_argument("--output",type=Path)
    ap.add_argument("--compare",type=Path)
    args=ap.parse_args()
    trusted=load(args.model_hashes) if args.model_hashes else None
    if trusted is not None and (not isinstance(trusted,dict) or any(not isinstance(trusted.get(n),str) or not re.fullmatch(r"[a-fA-F0-9]{64}",trusted[n]) for n in MODELS)):
        ap.error("Trusted model hashes must contain both 64-character SHA256 values")
    result=inventory(model_dir=args.model_dir,trusted=trusted,launch=args.launch_browser)
    if args.compare: result["comparison"]=compare(load(args.compare),result)
    if args.output:
        if args.output.exists(): ap.error("Output exists; choose a new snapshot path")
        save(args.output,result)
    print(json.dumps(result,indent=2))
    if result["status"]=="blocked": raise SystemExit(1)
if __name__=="__main__": main()
