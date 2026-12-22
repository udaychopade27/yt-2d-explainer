"""Validate intentional title/thumbnail pairs; never predict CTR."""
import re
from episode_schema import required_text

def audit_variants(variants):
    if not isinstance(variants,list) or len(variants)!=3:
        return ["Exactly three title/thumbnail pairs required"]
    issues, titles, concepts, layouts = [], set(), set(), set()
    for v in variants:
        try:
            title = required_text(v,"title")
            hook = required_text(v,"thumbnail_text")
            concept = required_text(v,"concept")
            required_text(v,"promise")
            layout = required_text(v,"layout")
            images = v.get("images")
            if not isinstance(images,list) or len(images)!=(2 if layout=="split" else 1) or any(not isinstance(p,str) or not p for p in images):
                issues.append("Provide local images for each layout")
            if layout not in {"split","single","diagram"}:
                issues.append("Unsupported thumbnail layout")
            if len(title)>100 or len(hook.split())>4 or len(hook)>30:
                issues.append("Title or thumbnail copy too long")
            if re.search(r"\b(guaranteed|100% safe|always survive|never die)\b",title+" "+hook,re.I):
                issues.append("Unsupported absolute promise")
            titles.add(title.casefold()); concepts.add(concept.casefold()); layouts.add(layout)
        except (ValueError,AttributeError) as exc:
            issues.append(str(exc))
    if len(titles)!=3 or len(concepts)!=3 or len(layouts)!=3:
        issues.append("Variants must test three distinct titles, concepts and layouts")
    return issues

def render_variants(variants, project, output, font_path, *, cinematic=False, connected=False):
    """Render three 1280x720 original compositions from user-supplied local images."""
    from pathlib import Path
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    from render_safety import asset_path
    issues = audit_variants(variants)
    if issues:
        raise ValueError("; ".join(issues))
    from episode_schema import digest, save
    from release_manifest import sha
    font_path = asset_path(project, str(Path(font_path).resolve()))
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    if cinematic:
        from thumbnail_quality import audit_sources,compose,audit_outputs
        issues=audit_sources(variants,project,connected=connected)
        if issues: raise ValueError("; ".join(issues))
    paths=[]
    for i,v in enumerate(variants,1):
        if cinematic:
            path=output/f"variant_{i}.png"
            compose(v,project,font_path,connected=connected).save(path)
            paths.append(path)
            continue
        images=[asset_path(project,p) for p in v["images"]]
        layout=v["layout"]
        if len(images)!=(2 if layout=="split" else 1):
            raise ValueError("Incorrect image count for layout")
        canvas=Image.new("RGB",(1280,720),"#0a0f1d")
        for n,p in enumerate(images):
            with Image.open(p) as src:
                if layout=="split":
                    size,offset=(640,720),(640*n,0)
                elif layout=="single":
                    size,offset=(1280,720),(0,0)
                else:
                    size,offset=(760,720),(520,0)
                canvas.paste(ImageOps.fit(src.convert("RGB"),size),offset)
        draw=ImageDraw.Draw(canvas)
        width=480 if layout=="diagram" else 1180
        text=v["thumbnail_text"]
        for fontsize in range(92,43,-2):
            font=ImageFont.truetype(str(font_path),fontsize)
            if draw.textlength(text,font=font)<=width: break
        else: raise ValueError("Thumbnail text too small for mobile")
        draw.rectangle((24,540, min(1256,48+draw.textlength(text,font=font)),690),fill="#0a0f1d")
        draw.text((38,560),text,font=font,fill="#f2b23e")
        path=output/f"variant_{i}.png"
        canvas.save(path)
        paths.append(path)
    if cinematic:
        issues=audit_outputs(paths)
        if issues: raise ValueError("; ".join(issues))
        for i,p in enumerate(paths,1):
            with Image.open(p) as im: im.resize((320,180)).save(output/f"mobile_{i}.png")
    save(output/"manifest.json", {**({"profile":"cinematic_v2"} if cinematic else {}), "variants_sha256":digest(variants),
         "font":font_path.relative_to(Path(project).resolve()).as_posix(),
         "font_sha256":sha(font_path),
         "images":{p:sha(asset_path(project,p)) for v in variants for p in v["images"]},
         "outputs":{p.name:sha(p) for p in paths}, **({"standard":"flat_v2_2","mobile":{f"mobile_{i}.png":sha(output/f"mobile_{i}.png") for i in range(1,4)}} if connected else {})})
    return paths

def audit_exports(variants, project, *, cinematic=False, connected=False):
    from pathlib import Path
    from episode_schema import digest, load
    from release_manifest import sha
    from render_safety import asset_path
    from media_validation import check_png
    base = Path(project)/"growth_v2/thumbnails"
    manifest=load(base/"manifest.json")
    if cinematic:
        from thumbnail_quality import audit_sources,audit_outputs
        if manifest.get("profile")!="cinematic_v2": return ["Regenerate thumbnails with cinematic profile"]
        issues=audit_sources(variants,project,connected=connected)+audit_outputs([base/f"variant_{i}.png" for i in range(1,4)])
        if issues: return issues
        if connected:
            from thumbnail_quality import compose
            for v in variants: compose(v,project,asset_path(project,manifest["font"]),connected=True)
    if connected:
        if manifest.get("standard")!="flat_v2_2": return ["Regenerate connected thumbnails"]
        for i in range(1,4):
            p=base/f"mobile_{i}.png";check_png(p,(320,180))
            if manifest.get("mobile",{}).get(p.name)!=sha(p): return ["Mobile thumbnail changed"]
    if manifest["variants_sha256"] != digest(variants):
        return ["Thumbnail packaging changed"]
    if manifest["font_sha256"] != sha(asset_path(project,manifest["font"])):
        return ["Thumbnail font changed"]
    expected={p:sha(asset_path(project,p)) for v in variants for p in v["images"]}
    if expected!=manifest["images"]:
        return ["Thumbnail source assets changed"]
    for i in range(1,4):
        p=base/f"variant_{i}.png"
        check_png(p,(1280,720))
        if manifest["outputs"].get(p.name)!=sha(p):
            return ["Thumbnail export changed"]
    return []
