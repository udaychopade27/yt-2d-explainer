"""V2 input contract; legacy beat sheets are never modified by the adapter."""
import hashlib
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

PROFILES = {"short": (40, 60, "9:16"), "longform": (300, 720, "16:9"), "deep_dive": (720, 1080, "16:9")}

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        pending = Path(f.name)
        try:
            json.dump(value, f, indent=2, ensure_ascii=False, allow_nan=False)
            f.write("\n")
        except BaseException:
            f.close()
            pending.unlink()
            raise
    try:
        os.replace(pending, path)
    finally:
        pending.unlink(missing_ok=True)

def required_text(obj, key):
    if not isinstance(obj.get(key), str) or not obj[key].strip():
        raise ValueError(f"{key} must be nonempty text")
    return obj[key].strip()

def validate(data):
    if not isinstance(data, dict) or data.get("schema_version") != 2:
        raise ValueError("schema_version must be 2")
    required_text(data, "topic")
    fmt = data.get("format")
    if fmt not in PROFILES:
        raise ValueError("Unknown format")
    low, high, aspect = PROFILES[fmt]
    duration = data.get("target_seconds")
    if type(duration) not in (int, float) or not math.isfinite(duration) or not low <= duration <= high:
        raise ValueError(f"target_seconds must be in {low}..{high}")
    if data.get("aspect") != aspect:
        raise ValueError("Aspect does not match format")
    beats = data.get("beats")
    if not isinstance(beats, list) or not beats:
        raise ValueError("beats must be nonempty")
    profile = data.get("render_profile", "legacy")
    if profile not in ("legacy", "cinematic_v2"): raise ValueError("Unknown render profile")
    standard=data.get("visual_standard")
    if standard not in (None,"flat_v2_1","flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") or (standard and profile!="cinematic_v2"): raise ValueError("Unknown/incompatible visual standard")
    if standard in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): required_text(data,"semantic_author")
    ids = set()
    for beat in beats:
        if not isinstance(beat, dict):
            raise ValueError("beat must be an object")
        bid = required_text(beat, "id")
        if bid in ids:
            raise ValueError("Duplicate beat id")
        ids.add(bid)
        required_text(beat, "text")
        if profile == "cinematic_v2":
            from cinematic import validate_scene
            if beat.get("visual_type") != "CINEMATIC": raise ValueError("Cinematic profile requires cinematic beats")
            validate_scene(beat)
            if standard and (beat["scene"].get("style")!=standard or beat["scene"].get("aspect")!=aspect): raise ValueError("Flat scene must match episode aspect and style")
            if not standard and beat["scene"].get("style") in ("flat_v2_1","flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): raise ValueError("Set matching visual_standard")
        elif beat.get("visual_type") not in ("ILLUSTRATION", "SVG_DIAGRAM"):
            raise ValueError("Unknown visual type")
        if profile == "legacy": required_text(beat, "image" if beat["visual_type"] == "ILLUSTRATION" else "svg_code")
        refs = beat.get("claim_ids")
        if not isinstance(refs, list) or any(not isinstance(x, str) or not x for x in refs):
            raise ValueError("claim_ids must be a list of IDs")
    if standard in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v234 import validate_episode
        validate_episode(data)
    if standard in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v236 import validate_episode as validate_narrative
        validate_narrative(data)
    if standard in ("flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
        from creative_v237 import validate_episode as validate_actions
        validate_actions(data)
    if standard in ("flat_v2_3_8","flat_v2_3_9"):
        from creative_v238 import validate_episode as validate_v238
        validate_v238(data)
    if "director_v24" in data:
        from director_v24 import verify_compiled
        verify_compiled(data)
    if "director_v241" in data:
        from execution_v241 import verify_compiled as verify_execution
        verify_execution(data)
    elif any("execution_v241" in b.get("scene",{}) for b in beats):
        raise ValueError("Missing V2.4.1 execution marker")
    return data

def adapt_legacy(data, topic, fmt, seconds):
    if fmt not in PROFILES:
        raise ValueError("Unknown format")
    settings={k:data[k] for k in ("voice","speed","lead","outro","gap","ambient") if k in data}
    return validate({**settings,"schema_version": 2, "topic": topic, "format": fmt,
                     "target_seconds": seconds, "aspect": PROFILES[fmt][2],
                     "beats": [{**beat, "id": f"b{i+1:03}", "claim_ids": []}
                               for i, beat in enumerate(data["beats"])],
                     "legacy_digest": digest(data)})
