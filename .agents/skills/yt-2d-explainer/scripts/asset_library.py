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
from editorial_assets import ART, ART333, artwork
from svg_factory import wrap
from illustration_v234 import ILLUSTRATIONS, ENVIRONMENTS, artwork as rich_art, environment as rich_environment

from illustration_v235 import ART as ART235, ENVIRONMENTS as ENV235, artwork as art235, environment as env235

from illustration_v236 import ART as ART236, ENVIRONMENTS as ENV236, artwork as art236, environment as env236

from illustration_v238 import ART as ART238, artwork as art238

from illustration_v239 import ART as ART239, artwork as art239

def catalog():
    return {"version":1,"assets":CATALOG,"v232_extension_version":1,"v232_components":sorted(ART),"v333_components":sorted(ART333),"motion_presets":list(MOVES),"rigs":["idle","walk","reach","react","hold"],"connected_models":["lever","pulley","gear","chain","orbit","flow","interaction","custom"],"v234_illustrations":sorted(ILLUSTRATIONS),"v234_environments":list(ENVIRONMENTS),"v234_characters":["actor"],"v235_illustrations":sorted(ART235),"v235_environments":list(ENV235),"v236_illustrations":sorted(ART236),"v236_environments":list(ENV236),"v237_illustrations":["native_support"],"v238_illustrations":sorted(ART238),"v239_illustrations":sorted(ART239),"paid_provider_calls":0}

def make_layer(spec,aspect,standard=None):
    import copy
    kind=spec["category"]; name=spec["asset"]
    latest=standard in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and ((kind=="prop" and name in ART236) or (kind=="environment" and name in ENV236))
    extra=standard in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and ((kind=="prop" and name in ART235) or (kind=="environment" and name in ENV235))
    new=standard in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and ((kind=="prop" and name in ILLUSTRATIONS) or (kind=="environment" and name in ENVIRONMENTS) or (kind=="character" and name=="actor"))
    responsive=standard in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and kind=="prop" and name=="native_support"
    newest=standard in ("flat_v2_3_8","flat_v2_3_9") and kind=="prop" and name in ART238
    newest239=standard=="flat_v2_3_9" and kind=="prop" and name in ART239
    if not newest239 and not newest and not responsive and not latest and not extra and not new and name not in CATALOG.get(kind,[]) and not (standard in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and kind=="prop" and name in ART333) and not (standard in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and kind=="prop" and name in ART): raise ValueError("Unknown local vector asset")
    opts=spec.get("options",{})
    if not isinstance(opts,dict): raise ValueError("Options must be object")
    if responsive:
        from illustration_v237 import support
        svg=support(spec["box"],aspect)
    elif newest239: svg=art239(name)
    elif newest: svg=art238(name)
    elif latest and kind=="prop": svg=art236(name)
    elif latest and kind=="environment":
        if standard in ("flat_v2_3_8","flat_v2_3_9"):
            from illustration_v238 import environment as env238
            svg=env238(name,aspect,opts.get("palette"))
        else:svg=env236(name,aspect,opts.get("palette"))
    elif extra and kind=="prop": svg=art235(name)
    elif extra and kind=="environment": svg=env235(name,aspect,opts.get("palette"))
    elif new and kind=="prop": svg=rich_art(name)
    elif new and kind=="environment": svg=rich_environment(name,aspect,opts.get("palette"))
    elif new and kind=="character":
        from character_v234 import actor
        svg=actor(opts["identity"],opts.get("expression","neutral"),revised=standard in ("flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"))
    elif standard in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and kind=="prop" and name in ART333: svg=wrap(ART333[name])
    elif standard in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and kind=="prop" and name in ART: svg=artwork(name)
    elif kind=="environment": svg=environment(name,aspect,**opts)
    elif kind=="character": svg=character(**opts)
    elif kind=="prop": svg=prop(name,**opts)
    else: svg=effect(name,**opts)
    if standard in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): svg=tagged_svg(svg,kind,name)
    motion=spec.get("motion","still")
    if motion not in MOVES: raise ValueError("Unknown motion preset")
    result={"kind":"svg","id":spec["id"],"role":spec["role"],"box":spec["box"],"svg":svg,"keyframes":copy.deepcopy(spec.get("keyframes",MOVES[motion])),
            "library_asset":f"{kind}/{name}","library_sha256":digest(svg)}
    if kind=="character": result["rig"]=spec.get("rig","idle")
    if new and kind=="character":
        result["character_identity"]=copy.deepcopy(opts["identity"]);result["expression"]=opts.get("expression","neutral")
    if "pivot" in spec: result["pivot"]=spec["pivot"]
    if standard in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and "pan_depth" in spec:result["pan_depth"]=spec["pan_depth"]
    return result

def tagged_svg(svg, category, name):
    """Canonical versioned tags; old SVG byte strings remain unchanged."""
    if 'data-visual-part=' in svg or category=="environment":return svg
    # Preserve the exact canonical serialization for sprocket validation.
    if category=="prop" and name=="sprocket":
        pos=svg.index(">")+1
        return svg[:pos]+'<g data-visual-part="subject">'+svg[pos:-6]+'</g></svg>'
    from xml.etree import ElementTree as ET
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root=ET.fromstring(svg)
    if category=="character":
        roles={"head":"head","arm-left":"left_arm","arm-right":"right_arm","leg-left":"left_leg","leg-right":"right_leg"}
        for node in root.iter():
            if node.get("data-part") in roles:node.set("data-visual-part",roles[node.get("data-part")])
        # Other character geometry remains separately editable; identify torso
        # from its individually authored shape if available.
        for node in root.iter():
            if node.tag.split("}")[-1]=="path" and node.get("d","").startswith("M39 39"):
                node.set("data-visual-part","torso");break
        return ET.tostring(root,encoding="unicode")
    pos=svg.index(">")+1
    return svg[:pos]+'<g data-visual-part="subject">'+svg[pos:-6]+'</g></svg>'
