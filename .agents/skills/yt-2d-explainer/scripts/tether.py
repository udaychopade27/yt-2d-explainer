"""Bind lines to independently animated SVG parts in actual screen space."""
import math
from visual_contract import parts

def validate_tethers(scene):
    available=parts(scene); seen=set()
    for item in scene.get("tethers",[]):
        if set(item)!={"line","a","b","tolerance"}:
            raise ValueError("Invalid dynamic tether")
        line=item["line"]
        if line in seen or line not in available or available[line].tag.split("}")[-1]!="line":
            raise ValueError("Tether requires unique tagged SVG line")
        seen.add(line)
        if any(t["subject"]==line for t in scene.get("behaviors",[])):
            raise ValueError("Tether line is driven by anchors, not an independent behavior")
        for k in ("a","b"):
            end=item[k]
            if set(end)!={"part","point"} or end["part"] not in available or end["part"]==line:
                raise ValueError("Tether endpoint requires actual distinct tagged part")
            point=end["point"]
            if not isinstance(point,list) or len(point)!=2 or any(type(n) not in (int,float) or not math.isfinite(n) or abs(n)>10000 for n in point):
                raise ValueError("Invalid local SVG anchor")
        tol=item["tolerance"]
        if item["a"]["part"]==item["b"]["part"] or type(tol) not in (int,float) or not 0<tol<=.02:
            raise ValueError("Invalid tether endpoints or tolerance")
    if any(item[k]["part"] in seen for item in scene.get("tethers",[]) for k in ("a","b")):
        raise ValueError("Tether cannot depend on another tether")

def evidence(scene, sample, width,height):
    issues=[]
    for t in scene.get("tethers",[]):
        try:
            line=sample[t["line"]]; ends=line["tether_ends"]
            if not line["visible"]: raise ValueError("Invisible connecting tether")
            tol=t["tolerance"]*min(width,height)
            for i,k in enumerate(("a","b")):
                part=sample[t[k]["part"]]; point=part["anchors"][t["line"]+":"+k]
                if not part["visible"] or math.dist(ends[i],point)>tol:
                    raise ValueError("Disconnected tether endpoint")
                x,y=point; x0,y0,x1,y1=part["box"]
                if not (x0-tol<=x<=x1+tol and y0-tol<=y<=y1+tol):
                    raise ValueError("Tether anchor outside attached part")
        except (ValueError,KeyError,TypeError,IndexError) as err:
            issues.append(t["line"]+": "+str(err))
    return issues
