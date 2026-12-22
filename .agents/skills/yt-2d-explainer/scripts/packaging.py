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

def render_variants(variants, project, output, font_path):
    """Render three 1280x720 original compositions from user-supplied local images."""
    from pathlib import Path
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    from render_safety import asset_path
    issues = audit_variants(variants)
    if issues:
        raise ValueError("; ".join(issues))
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    paths=[]
    for i,v in enumerate(variants,1):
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
    return paths
