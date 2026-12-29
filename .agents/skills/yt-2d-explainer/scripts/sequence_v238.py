"""Chapter-aware repetition diagnostics. Reuse itself is never a failure."""
from collections import Counter
from xml.etree import ElementTree as ET
from episode_schema import digest
from visual_intent import tokens
import re

def geometry(n):
    # Ignore style, IDs and placement/camera movement: retain geometry.
    return (n.tag.rsplit("}",1)[-1],sorted((k,v) for k,v in n.attrib.items() if k in {"d","points","x","y","width","height","cx","cy","r","rx","ry","x1","x2","y1","y2"}),[geometry(x) for x in n])
def signature(b):
    s=b["scene"]
    return digest(sorted(((geometry(ET.fromstring(l["svg"])) if l.get("svg") else l.get("asset","")) for l in s["layers"] if l["role"]=="subject" and l.get("library_asset")!="prop/native_support"),key=repr))
def issues(beats):
    warnings=[];groups={}
    for b in beats:
        if b.get("scene",{}).get("style")!="flat_v2_3_8":continue
        groups.setdefault(b["scene"]["editorial_shot"]["chapter"],[]).append(b)
    for ch,rows in groups.items():
        sig=[signature(b) for b in rows]
        # Different framing of a recurring asset is allowed but must communicate
        # genuinely different detail. Report recurrence for independent review.
        if len(rows)>=5:
            common,n=Counter(sig).most_common(1)[0]
            if n/len(rows)>=.75:
                warnings.append(ch+": primary geometry reused in "+str(n)+"/"+str(len(rows))+" shots; review visual information gain")
        for p in range(2,min(8,len(rows)//2)+1):
            for i in range(len(rows)-2*p+1):
                if sig[i:i+p]==sig[i+p:i+2*p] and len(set(sig[i:i+p]))>1:
                    warnings.append(rows[i]["id"]+f": recurring {p}-shot geometry sequence; review narrative relevance")
        for i in range(2,len(rows)):
            if sig[i-2]==sig[i-1]==sig[i] and all(rows[j]["scene"]["editorial_shot"]["kind"]==rows[i]["scene"]["editorial_shot"]["kind"] for j in (i-2,i-1)):
                warnings.append(rows[i]["id"]+": consecutive same geometry and shot kind")
    return sorted(set(warnings))

def behavior_counts(episode):
    return dict(Counter(t["kind"] for b in episode["beats"] for t in b["scene"].get("behaviors",[])))

def compare(control,candidate):
    """Count only comparable scripts/aspect. Missing baseline is unavailable."""
    if control is None:return {"status":"unavailable","baseline":None,"candidate":behavior_counts(candidate)}
    def locked(ep):return digest([ep["aspect"],[(b["id"],b["text"],b["claim_ids"]) for b in ep["beats"]]])
    if locked(control)!=locked(candidate):raise ValueError("Controlled comparison requires identical locked script and aspect")
    return {"status":"comparable","baseline":behavior_counts(control),"candidate":behavior_counts(candidate)}

def compare_files(control,candidate,control_audio=None,candidate_audio=None):
    from episode_schema import load
    from release_manifest import sha
    result=compare(load(control) if control else None,load(candidate))
    if control:
        if not control_audio or not candidate_audio:raise ValueError("Both frozen narration WAV files are required")
        if sha(control_audio)!=sha(candidate_audio):raise ValueError("Controlled comparison requires identical narration bytes")
        result["audio_sha256"]=sha(candidate_audio)
    return result

if __name__=="__main__":
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description="Compare matched frozen behavior inventories; not a creative score")
    p.add_argument("--control-episode",type=Path);p.add_argument("--candidate-episode",type=Path,required=True)
    p.add_argument("--control-audio",type=Path);p.add_argument("--candidate-audio",type=Path)
    a=p.parse_args()
    print(json.dumps(compare_files(a.control_episode,a.candidate_episode,a.control_audio,a.candidate_audio),indent=2))
