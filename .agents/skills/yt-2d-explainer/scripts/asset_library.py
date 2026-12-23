"""Versioned procedural asset catalog and author-controlled animation recipes."""
from svg_factory import environment, character, prop, effect
from episode_schema import digest
CATALOG={"environment":["room","coast","workshop"],"character":["person"],"prop":["door","window","lever","wheel","boat","tree","beam","fulcrum","load","gear","brass_weight","sprocket","lit_sphere","bicycle"],"effect":["smoke","flame","water","wind","shoreline"]}
MOVES={
 "still":[{"t":0},{"t":1}],
 "enter":[{"t":0,"x":-18,"opacity":0},{"t":.35},{"t":1}],
 "approach":[{"t":0,"x":-12},{"t":.75,"x":5},{"t":1,"x":5}],
 "reveal":[{"t":0,"opacity":0,"scale":.92},{"t":.45},{"t":1}],
 "rotate":[{"t":0,"rotation":-25},{"t":1,"rotation":25}],
 "rise":[{"t":0,"y":12,"opacity":.35},{"t":1,"y":-12,"opacity":.7}],
 "flicker":[{"t":0,"scale":.89},{"t":.33,"scale":1.05},{"t":.66,"scale":.93},{"t":1,"scale":1.02}],
 "flow":[{"t":0,"x":-9},{"t":1,"x":9}],
 "sway":[{"t":0,"rotation":-6},{"t":.5,"rotation":6},{"t":1,"rotation":-6}]
}
def catalog():
    return {"version":1,"assets":CATALOG,"motion_presets":list(MOVES),"rigs":["idle","walk","reach","react","hold"],"connected_models":["lever","pulley","gear","chain","orbit","flow","interaction","custom"],"paid_provider_calls":0}

def make_layer(spec,aspect):
    import copy
    kind=spec["category"]; name=spec["asset"]
    if name not in CATALOG.get(kind,[]): raise ValueError("Unknown local vector asset")
    opts=spec.get("options",{})
    if not isinstance(opts,dict): raise ValueError("Options must be object")
    if kind=="environment": svg=environment(name,aspect,**opts)
    elif kind=="character": svg=character(**opts)
    elif kind=="prop": svg=prop(name,**opts)
    else: svg=effect(name,**opts)
    motion=spec.get("motion","still")
    if motion not in MOVES: raise ValueError("Unknown motion preset")
    result={"kind":"svg","id":spec["id"],"role":spec["role"],"box":spec["box"],"svg":svg,"keyframes":copy.deepcopy(spec.get("keyframes",MOVES[motion])),
            "library_asset":f"{kind}/{name}","library_sha256":digest(svg)}
    if kind=="character": result["rig"]=spec.get("rig","idle")
    if "pivot" in spec: result["pivot"]=spec["pivot"]
    return result
