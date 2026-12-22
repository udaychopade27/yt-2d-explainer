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
