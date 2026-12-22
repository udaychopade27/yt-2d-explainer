"""Prepare an isolated V2 test project without editing or overwriting V1."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from episode_schema import load, save, validate
from render_safety import asset_path

def prepare(source,destination):
    source=Path(source).resolve()
    destination=Path(destination).resolve()
    if destination.exists() or destination.is_relative_to(source):
        raise ValueError("Choose a new sibling project outside the original")
    episode=validate(load(source/"growth_v2/episode.json"))
    paths={b["image"] for b in episode["beats"] if b.get("image")}
    from cinematic import asset_paths
    paths.update(asset_paths(episode["beats"]))
    paths.update(b["sfx"] for b in episode["beats"] if b.get("sfx"))
    if episode.get("ambient"): paths.add(episode["ambient"])
    for name in ("research.json","packaging.json","publish.json","history.json"):
        rel=f"growth_v2/{name}"
        if (source/rel).is_file(): paths.add(rel)
    if "growth_v2/packaging.json" in paths:
        for variant in load(source/"growth_v2/packaging.json"): paths.update(variant["images"])
    # Reject absolute/parent paths, reserved files and symlinks escaping source.
    for rel in paths:
        p=Path(rel)
        if p.is_absolute() or ".." in p.parts or p.parts[0] in ("data","renders",".git") or p.as_posix()=="script.json":
            raise ValueError(f"Invalid isolated source path: {rel}")
        asset_path(source,rel)
    destination.parent.mkdir(parents=True,exist_ok=True)
    # mkdir is exclusive; never replace another process's destination.
    destination.mkdir()
    try:
        for rel in paths:
            target=destination/rel; target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(asset_path(source,rel),target)
        save(destination/"growth_v2/episode.json",episode)
    except BaseException:
        shutil.rmtree(destination)
        raise
    return destination
