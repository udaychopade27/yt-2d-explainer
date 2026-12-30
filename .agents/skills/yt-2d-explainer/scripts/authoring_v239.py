"""Compile separately locked narration analysis and a shot-oriented V2.3.9 spec."""
import argparse
import copy
import json
from pathlib import Path
from episode_schema import digest,load
from authoring_v238 import compile_spec as compile_v238
from creative_v239 import STANDARD, verify_analysis

def compile_spec(spec, analysis):
    spec=copy.deepcopy(spec)
    if set(analysis)!={"script_sha256","beats"}:raise ValueError("Invalid independent analysis document")
    beats=spec["episode"]["beats"]
    if analysis["script_sha256"]!=digest([(b["id"],b["text"],b["claim_ids"]) for b in beats]):
        raise ValueError("Independent analysis script lock mismatch")
    if set(analysis["beats"])!={b["id"] for b in beats}:raise ValueError("Missing independent beat analysis")
    boards={}
    for b in beats:
        row=spec["shots"][b["id"]]
        boards[b["id"]]=row.pop("storyboard")
        verify_analysis(b["text"],analysis["beats"][b["id"]],row["clauses"])
    def extra(b,r,s):
        from visual_contract import parts
        actual=parts(s)
        layers={l["id"]:l for l in s["layers"]}
        for a in s["direction_v238"]["attachments"]:
            layer,part=a["parent"].split(":",1)
            if "character_identity" in layers[layer] and part in ("left_hand","right_hand"):
                hand=actual[a["parent"]]
                if hand.tag.split("}")[-1]!="ellipse":
                    raise ValueError("Hand anchor must bind the actual hand ellipse")
                a["parent_anchor"]=[float(hand.attrib["cx"]),float(hand.attrib["cy"])]
        s["direction_v238_sha256"]=digest(s["direction_v238"])
        doc={"analysis":copy.deepcopy(analysis["beats"][b["id"]]),"storyboard":boards[b["id"]]}
        if "direction_v239" in s or "direction_v239_sha256" in s:raise ValueError("Do not supply compiled V2.3.9 contracts")
        s["direction_v239"]=doc;s["direction_v239_sha256"]=digest(doc)
    return compile_v238(spec,standard=STANDARD,extra=extra)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("spec",type=Path);p.add_argument("--analysis",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();assignments,episode=compile_spec(load(a.spec),load(a.analysis))
    a.out.mkdir(parents=True,exist_ok=False)
    for name,value in (("flat_assignments.json",assignments),("episode.json",episode)):
        (a.out/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("Compiled draft; creative approval remains pending")
if __name__=="__main__":main()
