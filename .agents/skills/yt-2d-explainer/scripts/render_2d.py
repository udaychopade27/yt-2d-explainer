#!/usr/bin/env python3
"""
Deterministic Hybrid 2D Renderer (Option A: HTML5/CSS3 + Playwright + FFmpeg).

Supports two visual beat modes in beats.json:
  1. ILLUSTRATION : Full-bleed local 2D art (assets/beat_XX.png) + Ken Burns drift + 1 HUD badge
  2. SVG_DIAGRAM  : Bespoke inline <svg> vector diagram + CSS stroke/pulse animations

Consumes:
  - <project>/beats.json
  - <project>/data/lines.json
  - <project>/data/words.json
  - <project>/data/narration.wav

Outputs:
  - <project>/renders/beats/beat_XX.png
  - <project>/renders/preview_grid.png   (mandatory contact sheet gate)
  - <project>/renders/captions.ass
  - <project>/renders/final_<aspect>.mp4 (24 fps, unless --preview-only)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List

from render_safety import asset_path, validate_svg, frame_counts, check_lines, preview_key
from episode_schema import load, save
from cinematic import template_for, payload, validate_scene

VALID_VISUAL_TYPES = {"ILLUSTRATION", "SVG_DIAGRAM"}

SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_HTML = SKILL_ROOT / "templates" / "scene.html"
SFX_DIR = Path(os.environ.get("YT_SFX_DIR", r"D:\video\channel-assets\sfx"))


def title_slug(beats_data: Dict[str, Any], project_dir: Path) -> str:
    seo = beats_data.get("seo", {}) if isinstance(beats_data.get("seo"), dict) else {}
    titles = seo.get("titles") or []
    raw = str(titles[0]).strip() if titles else project_dir.name
    cleaned = re.sub(r"[^A-Za-z0-9]+", "-", raw).strip("-")
    return cleaned[:80] or project_dir.name


def word_count(text: str) -> int:
    return len([w for w in str(text or "").strip().split() if w])


def validate_beats(data: Dict[str, Any], project_dir: Path, require_assets: bool = True) -> List[Dict[str, Any]]:
    beats = data.get("beats")
    if not isinstance(beats, list) or not beats:
        raise SystemExit("beats.json must contain a non-empty 'beats' array.")

    errors: List[str] = []
    for idx, beat in enumerate(beats):
        vtype = beat.get("visual_type")
        if vtype=="CINEMATIC" and data.get("render_profile")=="cinematic_v2":
            try: validate_scene(beat,project_dir if require_assets else None)
            except (ValueError,OSError) as exc: errors.append(f"Beat {idx}: {exc}")
            continue
        if vtype not in VALID_VISUAL_TYPES:
            errors.append(
                f"Beat {idx}: 'visual_type' must be 'ILLUSTRATION' or 'SVG_DIAGRAM' (text-only slides are banned)."
            )
            continue

        hud = str(beat.get("hud_label", beat.get("tag", ""))).strip()
        if word_count(hud) > 4:
            errors.append(f"Beat {idx}: hud_label/tag '{hud}' has {word_count(hud)} words (max 4).")

        if vtype == "ILLUSTRATION":
            rel_img = beat.get("image")
            if not rel_img:
                errors.append(f"Beat {idx}: ILLUSTRATION requires 'image' path (e.g. 'assets/beat_{idx:02d}.png').")
            elif require_assets:
                try: asset_path(project_dir, rel_img)
                except ValueError as exc: errors.append(f"Beat {idx}: {exc}")
        else:
            svg_code = str(beat.get("svg_code", "")).strip()
            if "<svg" not in svg_code:
                errors.append(f"Beat {idx}: SVG_DIAGRAM requires valid inline '<svg ...>' in 'svg_code'.")
            try: validate_svg(svg_code)
            except ValueError as exc: errors.append(f"Beat {idx}: {exc}")
            headline = str(beat.get("headline", "")).strip()
            if word_count(headline) > 5:
                errors.append(f"Beat {idx}: headline '{headline}' has {word_count(headline)} words (max 5).")

    if errors:
        raise SystemExit("Schema validation failed:\n  - " + "\n  - ".join(errors))
    return beats


def sync_script_json(project_dir: Path, beats_data: Dict[str, Any]) -> None:
    """Write script.json from beats.json so voice.py and words.py run unmodified."""
    lines = []
    for b in beats_data["beats"]:
        entry: Dict[str, Any] = {"text": b["text"]}
        if "gap" in b:
            entry["gap"] = b["gap"]
        if "break" in b:
            entry["break"] = b["break"]
        lines.append(entry)

    script_payload = {
        "voice": beats_data.get("voice", "af_bella"),
        "speed": beats_data.get("speed", 1.05),
        "lead": beats_data.get("lead", 0.4),
        "outro": beats_data.get("outro", 0.9),
        "gap": beats_data.get("gap", 0.3),
        "lines": lines,
    }
    (project_dir / "script.json").write_text(json.dumps(script_payload, indent=2), encoding="utf-8")


def probe_duration(wav_path: Path) -> float:
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            str(wav_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip())


def compute_beat_durations(lines: List[Dict[str, Any]], total_duration: float) -> List[float]:
    if not lines:
        raise SystemExit("data/lines.json contains no lines.")
    durations: List[float] = []
    for i in range(len(lines)):
        start = 0.0 if i == 0 else float(lines[i]["start"])
        end = total_duration if i == len(lines) - 1 else float(lines[i + 1]["start"])
        durations.append(end - start)
    return durations


def connected_schedules(beats, project, durations):
    if not any(b.get("scene",{}).get("style") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") for b in beats):
        return [{} for b in beats], []
    if all(b.get("id")=="art" and "text" not in b for b in beats):
        return [{e["id"]:[0,1] for e in b["scene"]["graph"].get("events",[])} for b in beats], []
    if not durations or len(durations)!=len(beats): raise ValueError("Connected rendering requires beat durations")
    from voice_timing import schedules
    words=load(project/"data/words.json")
    return schedules(beats,words,durations)

def caption_placements(beats):
    return {i:b["scene"].get("caption_position","bottom") for i,b in enumerate(beats) if b.get("scene",{}).get("style") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9")}

def connected_frame(beat, progress, schedule):
    if beat.get("scene",{}).get("style") not in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"): return None
    from scene_graph import evaluate
    return evaluate(beat["scene"],progress,schedule)


def capture_screenshot(page, **options):
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    for attempt in range(2):
        try:
            return page.screenshot(**options)
        except PlaywrightTimeout:
            if attempt:raise
            # Same frame, no advancing timeline, no stale file accepted.
            page.evaluate("document.fonts.ready")

def render_preview_frames(
    beats: List[Dict[str, Any]],
    project_dir: Path,
    out_dir: Path,
    aspect: str,
    only_beat: int | None = None,
    durations: List[float] | None = None,
) -> List[Path]:
    from playwright.sync_api import sync_playwright

    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    out_dir.mkdir(parents=True, exist_ok=True)
    frame_paths: List[Path] = [out_dir / f"beat_{i:02d}.png" for i in range(len(beats))]
    template_url = template_for(beats,TEMPLATE_HTML).resolve().as_uri()

    schedules,_ = connected_schedules(beats,project_dir,durations)
    indices = [only_beat] if only_beat is not None else list(range(len(beats)))
    if only_beat is not None and not (0 <= only_beat < len(beats)):
        raise SystemExit(f"--beat {only_beat} out of range (0..{len(beats) - 1}).")

    with sync_playwright() as p:
        browser = p.chromium.launch(**({"executable_path": os.environ["YT_CHROMIUM_EXECUTABLE"]} if os.environ.get("YT_CHROMIUM_EXECUTABLE") else {}))
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.goto(template_url, wait_until="load")

        total = len(beats)
        for idx in indices:
            beat = beats[idx]
            img_url = (project_dir / beat["image"]).resolve().as_uri() if beat.get("image") else ""
            page.evaluate(
                "([beat, meta]) => window.renderBeat(beat, meta)",
                [
                    payload(beat,project_dir),
                    {
                        "aspect": aspect,
                        "index": idx + 1,
                        "total": total,
                        "image_url": img_url,
                        "progress": 0.65,
                        "graph": connected_frame(beat,.65,schedules[idx]),
                        "duration": durations[idx] if durations else 0,
                    },
                ],
            )
            page.evaluate("document.fonts.ready")
            page.evaluate("Promise.all([...document.images].filter(i => i.getAttribute('src')).map(i => i.decode()))")
            frame_path = frame_paths[idx]
            capture_screenshot(page,path=str(frame_path))
            if beat.get("visual_type")=="CINEMATIC":
                for j,progress in enumerate((.15,.5,.9)):
                    page.evaluate("([p,g]) => window.setProgress(p,g)",[progress,connected_frame(beat,progress,schedules[idx])])
                    capture_screenshot(page,path=str(out_dir/f"motion_{idx:03d}_{j}.png"))
                if beat.get("scene",{}).get("style") in ("flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
                    from visual_quality import event_samples
                    for name,progress in event_samples(beat,idx,schedules[idx]):
                        page.evaluate("([p,g]) => window.setProgress(p,g)",[progress,connected_frame(beat,progress,schedules[idx])])
                        capture_screenshot(page,path=str(out_dir/name))
            if beat.get("scene",{}).get("style") in ("flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
                from visual_contract import BROWSER_SAMPLE, sample_times, inspect_sample
                from episode_schema import save, digest
                geometry=[]
                timing=[__import__("functools").reduce(lambda a,b:a+b,durations[:idx],0),durations[idx]] if beat["scene"]["style"] in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") and beat.get("id")!="art" else []
                for progress in sample_times(beat["scene"],schedules[idx],*timing):
                    page.evaluate("([p,g]) => window.setProgress(p,g)",[progress,connected_frame(beat,progress,schedules[idx])])
                    sample=page.evaluate(BROWSER_SAMPLE)
                    geometry.append({"progress":progress,"parts":sample,"issues":inspect_sample(beat["scene"],sample,width,height,progress)})
                save(out_dir/f"geometry_{idx:03d}.json",{"beat_sha256":digest(beat),"width":width,"height":height,"samples":geometry,**({"timing":timing} if timing else {})})
                if beat.get("id")=="art" and any(x["issues"] for x in geometry):
                    raise ValueError("Thumbnail art fails rendered geometry: "+str(geometry))
            print(f"[preview] {frame_path.name} ({beat['visual_type']})")

        browser.close()

    missing = [fp.name for fp in frame_paths if not fp.exists()]
    if missing:
        raise SystemExit(f"Cannot build contact sheet; missing cached beat frames: {missing}. Run without --beat first.")
    return frame_paths


def write_publish_notes(project_dir: Path, beats_data: Dict[str, Any], beats: List[Dict[str, Any]]) -> Path:
    illu_count = sum(1 for b in beats if b.get("visual_type") == "ILLUSTRATION")
    svg_count = sum(1 for b in beats if b.get("visual_type") == "SVG_DIAGRAM")
    sources = beats_data.get("sources", [])
    hook = beats[0].get("text", "") if beats else ""

    source_lines = (
        "\n".join(f"- {s}" for s in sources)
        if sources
        else "- [ ] **MISSING:** Add Tier-1 sources (NTSB, OSHA, PubMed, ASME) to `beats.json` (`\"sources\": [...]`)."
    )
    synthetic_flag = "YES — check YouTube Studio's *Altered or synthetic content* toggle if any `ILLUSTRATION` beat depicts realistic real-world events/places." if illu_count > 0 else "LIKELY NO — stylized 2D vector diagrams only (confirm during final review)."
    anchor_video = beats_data.get("anchor_video", "")
    funnel_line = (
        f"- [ ] **Shorts-to-Long-Form Funnel:** Attach **Related Video** → `{anchor_video}` in YouTube Studio."
        if anchor_video
        else "- [ ] **Long-Form Anchor / Funnel:** If publishing as a Short, set `anchor_video` in `beats.json` and attach **Related Video** in Studio."
    )

    seo = beats_data.get("seo", {}) if isinstance(beats_data.get("seo"), dict) else {}
    titles = seo.get("titles") or [
        f"{project_dir.name.replace('-', ' ').title()} — Explained",
        f"Why It Failed: {project_dir.name.replace('-', ' ').title()}",
    ]
    title_block = "\n".join(f"- **Option {i + 1}:** {t}" for i, t in enumerate(titles))

    slug = title_slug(beats_data, project_dir)
    thumb = beats_data.get("thumbnail", {}) if isinstance(beats_data.get("thumbnail"), dict) else {}
    thumb_path = project_dir / "renders" / f"{slug}_thumbnail_16x9.png"
    thumb_info = (
        f"- **File:** `renders/{slug}_thumbnail_16x9.png` ({'exists' if thumb_path.exists() else 'run `--thumbnail` to generate'})\n"
        f"- **Hook Text:** `{thumb.get('hook', 'N/A')}`\n"
        f"- **Split Labels:** `[A] {thumb.get('labelA', '')}` vs `[B] {thumb.get('labelB', '')}`"
        if thumb
        else f"- [ ] Add `\"thumbnail\"` to `beats.json` and run `--thumbnail` to generate `renders/{slug}_thumbnail_16x9.png`."
    )

    # Build beat timestamps from data/lines.json if available
    lines_path = project_dir / "data" / "lines.json"
    chapters_text = ""
    if lines_path.exists():
        try:
            lines = json.loads(lines_path.read_text(encoding="utf-8")).get("lines", [])
            from publish_kit import chapters
            rows = [{"seconds": int(float(lines[idx]["start"])) if idx else 0,
                     "label": b.get("headline") or b.get("hud_label") or f"Beat {idx+1}"}
                    for idx,b in enumerate(beats) if b.get("chapter") or idx == 0]
            chap_rows = chapters(rows, float(lines[-1]["end"]))
            if chap_rows:
                chapters_text = "\n\nTimestamps:\n" + "\n".join(chap_rows)
        except Exception:
            pass

    default_desc = f"{hook}\n\nSubscribe to @SurvivalLogic for weekly engineering failures, survival physics, and applied logic breakdowns."
    description = seo.get("description", default_desc)
    tags = seo.get("tags") or [project_dir.name.replace("-", " "), "engineering failure", "survival logic", "applied physics", "explained"]
    tags_str = ", ".join(tags)

    notes = f"""# Pre-Publish, SEO & Disclosure Checklist — `{project_dir.name}`

## 1. Thumbnail
{thumb_info}

## 2. Titles (A/B Test)
{title_block}

## 3. Description (Copy-Paste)
```text
{description}{chapters_text}

Sources:
{chr(10).join('- ' + s for s in sources) if sources else '- (Add Tier-1 sources)'}
```

## 4. Tags (Copy-Paste)
```text
{tags_str}
```

## 5. Visual & Audio Summary
- **Format Mix:** {illu_count} `ILLUSTRATION` beat(s), {svg_count} `SVG_DIAGRAM` beat(s)
- **Voice:** `{beats_data.get("voice", "af_bella")}` @ `{beats_data.get("speed", 1.05)}x`

## 6. Fact-Check & Tier-1 Sources
{source_lines}

## 7. YouTube Policy & Monetization Gate
- [ ] **Inauthentic Content Check:** Run `retention_quality_gate.py {project_dir.name}` — confirm opening hook and beat sequence vary from the last 3–5 uploads.
- [ ] **Synthetic Media Disclosure:** {synthetic_flag}
{funnel_line}
- [ ] **Contact Sheet Verified:** Inspected `renders/preview_grid.png` for `16:9` and `9:16` with zero clipping or caption overlap.
"""
    out_path = project_dir / "publish_notes.md"
    out_path.write_text(notes, encoding="utf-8")
    print(f"[notes] Wrote {out_path}")
    return out_path


def build_mixed_audio(
    beats_data: Dict[str, Any],
    beats: List[Dict[str, Any]],
    lines: List[Dict[str, Any]],
    wav_path: Path,
    total_duration: float,
    out_wav: Path,
    asset_root: Path | None = None,
) -> Path:
    """Mix narration + optional ambient bed + per-beat SFX and normalize to -14 LUFS."""
    inputs: List[str] = ["-i", str(wav_path)]
    input_count = 1
    filters: List[str] = ["[0:a]volume=1.0[narr]"]
    mix_labels: List[str] = ["[narr]"]

    root = (asset_root or SFX_DIR).resolve()
    ambient_name = beats_data.get("ambient")
    ambient_path = (root / ambient_name).resolve() if ambient_name else None
    if ambient_path and not ambient_path.is_relative_to(root):
        raise ValueError("Ambient path escapes SFX directory")
    if asset_root and ambient_path and not ambient_path.is_file():
        raise ValueError("Missing declared V2 ambient asset")
    if ambient_path and ambient_path.is_file():
        idx = input_count
        input_count += 1
        inputs += ["-stream_loop", "-1", "-i", str(ambient_path)]
        filters.append(f"[{idx}:a]atrim=0:{total_duration:.3f},volume=0.08[amb]")
        mix_labels.append("[amb]")

    for i, beat in enumerate(beats):
        sfx_name = beat.get("sfx")
        if not sfx_name:
            continue
        sfx_path = (root / sfx_name).resolve()
        if not sfx_path.is_relative_to(root):
            raise ValueError("SFX path escapes asset directory")
        if not sfx_path.is_file():
            if asset_root: raise ValueError("Missing declared V2 sound effect")
            print(f"[warn] SFX not found: {sfx_path}")
            continue
        idx = input_count
        input_count += 1
        delay_ms = max(0, int(float(lines[i]["start"]) * 1000))
        inputs += ["-i", str(sfx_path)]
        filters.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms},volume=0.28[sfx{i}]")
        mix_labels.append(f"[sfx{i}]")

    if len(mix_labels) == 1:
        filter_complex = "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    else:
        filter_complex = ";".join(filters) + f";{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"

    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", filter_complex, "-map", "[aout]", str(out_wav)],
        check=True,
    )
    print(f"[audio] Mixed & normalized (-14 LUFS): {out_wav.name}")
    return out_wav


def render_thumbnail(beats_data: Dict[str, Any], project_dir: Path, out_png: Path) -> Path:
    from playwright.sync_api import sync_playwright

    thumb = beats_data.get("thumbnail")
    if not isinstance(thumb, dict):
        raise SystemExit("beats.json has no 'thumbnail' object.")

    img_a = asset_path(project_dir, str(thumb.get("imgA", "")))
    img_b = asset_path(project_dir, str(thumb.get("imgB", "")))
    if not img_a.exists() or not img_b.exists():
        raise SystemExit(f"Thumbnail images missing: {img_a} / {img_b}")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(**({"executable_path": os.environ["YT_CHROMIUM_EXECUTABLE"]} if os.environ.get("YT_CHROMIUM_EXECUTABLE") else {}))
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page.goto(TEMPLATE_HTML.resolve().as_uri(), wait_until="load")
        page.evaluate(
            "([beat, meta]) => window.renderBeat(beat, meta)",
            [
                {
                    "visual_type": "THUMBNAIL",
                    "hook": thumb.get("hook", "CAN YOU SURVIVE?"),
                    "labelA": thumb.get("labelA", ""),
                    "labelB": thumb.get("labelB", ""),
                },
                {"aspect": "thumb", "imgA_url": img_a.resolve().as_uri(), "imgB_url": img_b.resolve().as_uri()},
            ],
        )
        page.evaluate("document.fonts.ready")
        page.evaluate("Promise.all([...document.images].filter(i => i.getAttribute('src')).map(i => i.decode()))")
        page.screenshot(path=str(out_png))
        browser.close()
    print(f"[thumb] Saved: {out_png}")
    return out_png


def build_contact_sheet(frame_paths: List[Path], grid_path: Path, aspect: str) -> None:
    cols = 4 if aspect == "16:9" else 5
    rows = math.ceil(len(frame_paths) / cols)
    thumb_w = 480 if aspect == "16:9" else 270
    thumb_h = 270 if aspect == "16:9" else 480

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-pattern_type",
                "sequence",
                "-i",
                str(frame_paths[0].parent / "beat_%02d.png"),
                "-vf",
                f"scale={thumb_w}:{thumb_h},tile={cols}x{rows}:padding=8:color=#0a0f1d",
                str(grid_path),
            ],
            check=True,
        )
        print(f"[gate] Contact sheet saved (ffmpeg): {grid_path}")
        return

    pad = 12
    canvas_w = cols * thumb_w + (cols + 1) * pad
    canvas_h = rows * thumb_h + (rows + 1) * pad
    sheet = Image.new("RGB", (canvas_w, canvas_h), (10, 15, 29))
    draw = ImageDraw.Draw(sheet)

    for idx, fp in enumerate(frame_paths):
        r, c = divmod(idx, cols)
        x = pad + c * (thumb_w + pad)
        y = pad + r * (thumb_h + pad)
        with Image.open(fp) as im:
            thumb = im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, y))
        draw.rectangle([x + 6, y + 6, x + 56, y + 30], fill=(15, 23, 42))
        draw.text((x + 12, y + 12), f"B{idx:02d}", fill=(56, 189, 248))

    sheet.save(grid_path)
    print(f"[gate] Contact sheet saved: {grid_path}")


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    cs = round(sec * 100)
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def fmt_srt_time(sec: float) -> str:
    sec = max(0.0, sec)
    ms = int(round((sec % 1) * 1000))
    if ms == 1000:
        sec += 1
        ms = 0
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt_subtitles(lines: List[Dict[str, Any]], srt_path: Path) -> Path:
    """Export clean YouTube-ready .srt in renders/subtitles/ for multi-language/auto-dub reach."""
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    blocks: List[str] = []
    for idx, ln in enumerate(lines, start=1):
        start = float(ln.get("start", 0))
        end = float(ln.get("end", start + 0.5))
        text = str(ln.get("text", "")).strip()
        if text:
            blocks.append(f"{idx}\n{fmt_srt_time(start)} --> {fmt_srt_time(end)}\n{text}\n")
    srt_path.write_text("\n".join(blocks), encoding="utf-8")
    print(f"[subs] Wrote YouTube SRT: {srt_path}")
    return srt_path


def write_ass_captions(words: List[Dict[str, Any]], ass_path: Path, aspect: str, *, flat=False, placements=None) -> None:
    w, h = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    font_size = 64 if aspect == "9:16" else 52
    margin_v = 384 if aspect == "9:16" else 52
    max_words_per_chunk = 3 if aspect == "9:16" else 5

    if flat:
        font_size = 82 if aspect == "9:16" else 64
        max_words_per_chunk = 2 if aspect == "9:16" else 4
    outline = 6 if flat else 4

    # PrimaryColour = Electric Gold (#F2B23E -> BGR &H003EB2F2), SecondaryColour = White (#FFFFFF)
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Inter,{font_size},&H003EB2F2,&H00FFFFFF,&H000A0F1D,&H990A0F1D,-1,0,0,0,100,100,0,0,1,{outline},0,2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: List[str] = []
    i = 0
    while i < len(words):
        line_id = words[i].get("line")
        chunk = []
        while i < len(words) and len(chunk) < max_words_per_chunk and words[i].get("line") == line_id:
            chunk.append(words[i])
            i += 1
        if not chunk:
            continue
        start = float(chunk[0]["s"])
        end = max(start + 0.12, float(chunk[-1]["e"]))
        karaoke_parts: List[str] = []
        for idx, c in enumerate(chunk):
            w_start = float(c["s"])
            w_end = float(chunk[idx + 1]["s"]) if idx + 1 < len(chunk) else max(w_start + 0.08, float(c["e"]))
            dur_cs = max(5, int(round((w_end - w_start) * 100)))
            word_txt = str(c["w"]).replace("\n", " ").replace("\r", " ").replace("{", "｛").replace("}", "｝").replace(chr(92), "＼")
            karaoke_parts.append(f"{{\\k{dur_cs}}}{word_txt}")
        placement=(placements or {}).get(line_id,"bottom")
        override="{\\an8}" if placement=="top" else ""
        margin=round(h*.12) if placement=="top" else 0
        events.append(f"Dialogue: 0,{fmt_ass_time(start)},{fmt_ass_time(end)},Default,,0,0,{margin},,{override}{' '.join(karaoke_parts)}")

    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def render_animated_video(
    beats: List[Dict[str, Any]],
    durations: List[float],
    project_dir: Path,
    wav_path: Path,
    ass_path: Path | None,
    out_mp4: Path,
    aspect: str,
    fps: int,
    draft_scale: float = 1,
) -> None:
    from playwright.sync_api import sync_playwright

    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    width,height=int(width*draft_scale),int(height*draft_scale)
    template_url = template_for(beats,TEMPLATE_HTML).resolve().as_uri()

    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-r",
        str(fps),
        "-i",
        "-",
        "-i",
        str(wav_path.resolve()),
    ]
    if ass_path:
        if not ass_path.is_file() or ass_path.name != "captions.ass":
            raise ValueError("Caption file must exist and be named captions.ass")
        cmd += ["-vf", "ass=filename=captions.ass"]

    cmd += [
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(out_mp4.resolve()),
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=ass_path.resolve().parent if ass_path else None)
    assert proc.stdin is not None

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(**({"executable_path": os.environ["YT_CHROMIUM_EXECUTABLE"]} if os.environ.get("YT_CHROMIUM_EXECUTABLE") else {}))
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(template_url, wait_until="load")

            total = len(beats)
            schedules,_ = connected_schedules(beats,project_dir,durations)
            elapsed=0.0; encoded=0
            for idx, (beat, dur, n_frames) in enumerate(zip(beats, durations, frame_counts(durations, fps))):
                cache=None
                if beat.get("scene",{}).get("style") in ("flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"):
                    from render_cache import key as cache_key, replay, capture
                    from render_safety import preview_key
                    cache=project_dir/"renders/.v232_frame_cache"
                    ck=cache_key(preview_key([beat],project_dir,aspect,TEMPLATE_HTML),schedules[idx],width,height,fps,n_frames,elapsed,encoded,dur,idx,total,browser.version)
                    if replay(cache,ck,n_frames,proc.stdin):
                        elapsed+=dur;encoded+=n_frames
                        print(f"[cache] Beat {idx:02d}")
                        continue
                img_url = (project_dir / beat["image"]).resolve().as_uri() if beat.get("image") else ""
                page.evaluate(
                    "([beat, meta]) => window.renderBeat(beat, meta)",
                    [
                        payload(beat,project_dir),
                        {
                            "aspect": aspect,
                            "index": idx + 1,
                            "total": total,
                            "image_url": img_url,
                            "progress": 0.0,
                            "graph": connected_frame(beat,0,schedules[idx]),
                            "duration": dur,
                        },
                    ],
                )
                page.evaluate("document.fonts.ready")
                page.evaluate("Promise.all([...document.images].filter(i => i.getAttribute('src')).map(i => i.decode()))")
                def frames():
                  for f in range(n_frames):
                    prog = max(0,min(1,((encoded+f)/fps-elapsed)/dur)) if beat.get("scene",{}).get("style") in ("flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") else f / max(1, n_frames - 1)
                    page.evaluate("([p,g]) => window.setProgress(p,g)", [prog,connected_frame(beat,prog,schedules[idx])])
                    jpg_bytes = capture_screenshot(page,type="jpeg",quality=92)
                    yield jpg_bytes
                if cache is not None: capture(cache,ck,n_frames,frames(),proc.stdin)
                else:
                    for frame in frames():proc.stdin.write(frame)
                elapsed+=dur; encoded+=n_frames
                print(f"[encode] Beat {idx:02d} ({beat['visual_type']}, {n_frames} frames @ {fps}fps)")

            browser.close()

    except BaseException:
        try: proc.stdin.close()
        except (BrokenPipeError, OSError): pass
        if proc.poll() is None: proc.kill()
        proc.wait()
        raise

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise SystemExit(f"FFmpeg exited with code {ret}")
    print(f"[done] Rendered video: {out_mp4}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Deterministic Hybrid 2D Beat-Sheet Renderer")
    ap.add_argument("project", help="Project folder containing beats.json and data/")
    ap.add_argument("--aspect", choices=["16:9", "9:16"], default=None)
    ap.add_argument("--v2", action="store_true", help="Use canonical episode and enforce editorial checks before final render")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--preview-only", action="store_true", help="Stop after generating preview_grid.png")
    ap.add_argument("--beat", type=int, default=None, help="Re-render only this beat index in preview mode and refresh preview_grid.png")
    ap.add_argument("--publish-notes", action="store_true", help="Only generate publish_notes.md and exit")
    ap.add_argument("--thumbnail", action="store_true", help="Only generate renders/thumbnail_16x9.png and exit")
    ap.add_argument("--sync-script", action="store_true", help="Only generate script.json from beats.json and exit")
    ap.add_argument("--no-captions", action="store_true", help="Skip burning captions into final MP4")
    ap.add_argument("--opening-preview", action="store_true", help="With --animatic, render initial whole beats through approximately 20 seconds")
    ap.add_argument("--animatic", action="store_true", help="Cinematic unapproved low-resolution narration preview (not for publication)")
    ap.add_argument("--out", help="Optional output MP4 path")
    ap.add_argument("--smoke-clip", action="store_true", help="Explicit incomplete V2.3.3 test clip; never publication evidence")
    args = ap.parse_args()

    if args.sync_script and (args.preview_only or args.beat is not None or args.thumbnail or args.publish_notes or args.animatic or args.out or args.opening_preview):
        ap.error("--sync-script is a standalone operation")
    project_dir = Path(args.project).resolve()
    beats_path = project_dir / ("growth_v2/episode.json" if args.v2 else "beats.json")
    if not beats_path.exists():
        raise SystemExit(f"Missing {beats_path}")

    beats_data = json.loads(beats_path.read_text(encoding="utf-8"))
    cinematic = args.v2 and beats_data.get("render_profile")=="cinematic_v2"
    expected_fps=30 if args.v2 and beats_data.get("visual_standard") in ("flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9") else 24
    if args.fps is None:args.fps=expected_fps
    if args.opening_preview and not args.animatic: raise SystemExit("--opening-preview requires --animatic")
    if args.animatic and (not cinematic or args.preview_only or args.sync_script or args.beat is not None or args.thumbnail or args.publish_notes or args.out):
        raise SystemExit("--animatic requires cinematic V2 only; fixed draft output")
    if args.v2:
        if args.no_captions or args.fps != expected_fps:
            raise SystemExit(f"V2 requires captions and {expected_fps} FPS")
        from episode_schema import validate
        validate(beats_data)
        if args.aspect and args.aspect != beats_data["aspect"]:
            raise SystemExit("Aspect does not match V2 episode")
        args.aspect = beats_data["aspect"]
        if not (args.preview_only or args.beat is not None or args.sync_script or args.thumbnail or args.publish_notes or args.animatic):
            from growth_v2 import audit
            result = audit(project_dir, beats_data)
            if result["status"] == "blocked":
                raise SystemExit(json.dumps(result,indent=2))
    else:
        args.aspect = args.aspect or "16:9"
    beats = validate_beats(beats_data, project_dir, require_assets=not args.sync_script)

    if "director_v241" in beats_data and args.animatic:
        from review_v241 import require_board
        require_board(beats_data,project_dir)
        if args.opening_preview:
            raise SystemExit("Use director_v241.py excerpt for provenance-locked short reviews")
    v333=beats_data.get("visual_standard") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9")
    if args.smoke_clip and (not v333 or not (args.animatic or args.sync_script or args.preview_only) or args.opening_preview): raise SystemExit("--smoke-clip is only for V2.3.3 test drafts")
    if v333 and not args.smoke_clip and not args.opening_preview:
        from creative_v333 import duration_check
        duration_check(beats_data)
    if args.sync_script:
        sync_script_json(project_dir, beats_data)
        print(f"[sync] Wrote {project_dir / 'script.json'}")
        return

    if args.publish_notes:
        if args.v2:
            from publish_kit import write_v2_notes
            write_v2_notes(project_dir, beats_data)
        else: write_publish_notes(project_dir, beats_data, beats)
        return

    slug = title_slug(beats_data, project_dir)
    if args.thumbnail:
        if args.v2: raise SystemExit("Use growth_v2.py --thumbnails for V2")
        render_thumbnail(beats_data, project_dir, project_dir / "renders" / f"{slug}_thumbnail_16x9.png")
        return

    lines_path = project_dir / "data" / "lines.json"
    wav_path = project_dir / "data" / "narration.wav"
    words_path = project_dir / "data" / "words.json"

    if not lines_path.exists() or not wav_path.exists():
        raise SystemExit("Missing data/lines.json or data/narration.wav. Run voice.py first (Audio-First Timing).")

    lines_data = json.loads(lines_path.read_text(encoding="utf-8"))
    lines = lines_data.get("lines", [])
    if len(lines) != len(beats):
        raise SystemExit(
            f"Beat count ({len(beats)}) does not match data/lines.json count ({len(lines)}). "
            "Regenerate audio with --sync-script + voice.py."
        )

    total_duration = probe_duration(wav_path)
    if v333 and not args.smoke_clip and not args.opening_preview:
        from creative_v333 import duration_check
        duration_check(beats_data,total_duration)
    check_lines(beats, lines, total_duration)
    durations = compute_beat_durations(lines, total_duration)

    renders_dir = project_dir / "renders"
    if args.animatic:
        renders_dir.mkdir(parents=True,exist_ok=True)
        import tempfile
        with tempfile.TemporaryDirectory(dir=renders_dir) as temp:
            pending=Path(temp)/"animatic.mp4"
            from media_validation import check_words
            words=load(words_path)
            check_words(lines,words)
            selected=len(beats); audio=wav_path
            if args.opening_preview:
                elapsed=0
                for selected,d in enumerate(durations,1):
                    elapsed+=d
                    if elapsed>=20: break
                audio=Path(temp)/"opening.wav"
                subprocess.run(["ffmpeg","-v","error","-y","-i",str(wav_path),"-t",str(elapsed),"-c:a","pcm_s16le",str(audio)],check=True)
                words=[word for word in words if word["line"]<selected]
            ass=Path(temp)/"captions.ass"
            write_ass_captions(words,ass,args.aspect,flat=beats_data.get("visual_standard") in ("flat_v2_1","flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"),placements=caption_placements(beats))
            v236=beats_data.get("visual_standard") in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9")
            if v236:
                from media_qa import normalize_audio
                audio=normalize_audio(audio,Path(temp)/"master.wav")
            render_animated_video(beats[:selected],durations[:selected],project_dir,audio,ass,pending,args.aspect,12,draft_scale=.5)
            name="DRAFT_smoke.mp4" if args.smoke_clip else "DRAFT_opening.mp4" if args.opening_preview else "DRAFT_animatic.mp4"
            if v236:
                from media_qa import inspect,planned,contact_sheet
                windows,_=connected_schedules(beats[:selected],project_dir,durations[:selected])
                qa=inspect(pending,args.aspect,12,sum(durations[:selected]),.5,words,planned(beats[:selected],durations[:selected],windows),directed_dark="director_v241" in beats_data)
                if beats_data.get("visual_standard")=="flat_v2_3_9" and name=="DRAFT_animatic.mp4":
                    from episode_schema import digest
                    from release_manifest import sha
                    qa["v239_source"]={"episode_sha256":digest(beats_data),"input_sha256":{x:sha(project_dir/"data"/x) for x in ("lines.json","words.json","narration.wav")}}
                save(renders_dir/(Path(name).stem+".qa.json"),qa)
                if qa["decode_ok"]:
                    contact_sheet(pending,renders_dir/(Path(name).stem+".frames.png"),qa["video_seconds"])
                print(json.dumps(qa,indent=2))
            os.replace(pending,renders_dir/name)
        if beats_data.get("visual_standard")=="flat_v2_3_9" and name=="DRAFT_animatic.mp4":
            from validation_v239 import assess
            verdict=assess(project_dir,beats_data);save(renders_dir/"v239_validation.json",verdict)
            print(json.dumps(verdict,indent=2))
        print(f"Unapproved draft only: renders/{name}")
        return
    beats_dir = renders_dir / ("beats_" + args.aspect.replace(":", "x"))
    key = preview_key(beats, project_dir, args.aspect, TEMPLATE_HTML)
    manifest = beats_dir / "preview_manifest.json"
    if args.beat is not None and (not manifest.exists() or load(manifest).get("key") != key):
        raise SystemExit("Preview cache changed; render all beats")
    if not args.v2 or args.preview_only or args.beat is not None:
        frame_paths = render_preview_frames(beats, project_dir, beats_dir, args.aspect, only_beat=args.beat, durations=durations)
        grid_path = renders_dir / ("preview_grid_" + args.aspect.replace(":", "x") + ".png")
        build_contact_sheet(frame_paths, grid_path, args.aspect)
        import hashlib
        save(manifest, {"key": key, "grid_sha256": hashlib.sha256(grid_path.read_bytes()).hexdigest()})
        if cinematic:
            from visual_quality import write_motion, frame_names
            report=write_motion(beats,beats_dir,key,project_dir,args.aspect)
            build_contact_sheet([beats_dir/n for n in frame_names(len(beats))],renders_dir/f"motion_grid_{args.aspect.replace(':','x')}.png",args.aspect)
            print(json.dumps(report,indent=2))
        import shutil
        shutil.copyfile(grid_path, renders_dir / "preview_grid.png")

    if args.preview_only or args.beat is not None:
        if beats_data.get("visual_standard")=="flat_v2_3_9" and args.beat is None:
            from validation_v239 import assess
            verdict=assess(project_dir,beats_data);save(renders_dir/"v239_validation.json",verdict)
            print(json.dumps(verdict,indent=2))
        print("[gate] Preview mode complete. Inspect preview_grid.png before final stitch.")
        return

    if args.v2:
        from publish_kit import write_v2_notes
        from release_manifest import input_manifest, sha
        from episode_schema import digest
        reviewed_inputs = digest(input_manifest(project_dir,beats_data))
        write_v2_notes(project_dir,beats_data)
    else: write_publish_notes(project_dir, beats_data, beats)
    write_srt_subtitles(lines, renders_dir / "subtitles" / f"{slug}.srt")
    if not args.v2 and args.aspect == "16:9" and isinstance(beats_data.get("thumbnail"), dict):
        render_thumbnail(beats_data, project_dir, renders_dir / f"{slug}_thumbnail_16x9.png")

    mixed_wav = build_mixed_audio(beats_data, beats, lines, wav_path, total_duration, renders_dir / "mixed_audio.wav", asset_root=project_dir if args.v2 else None)

    ass_path: Path | None = None
    if not args.no_captions:
        if not words_path.exists():
            raise SystemExit("Missing data/words.json. Run words.py first (or pass --no-captions).")
        words = json.loads(words_path.read_text(encoding="utf-8"))
        ass_path = renders_dir / "captions.ass"
        write_ass_captions(words, ass_path, args.aspect,flat=beats_data.get("visual_standard") in ("flat_v2_1","flat_v2_2","flat_v2_3","flat_v2_3_1","flat_v2_3_2","flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9"),placements=caption_placements(beats))

    aspect_slug = args.aspect.replace(":", "x")
    out_mp4 = Path(args.out).resolve() if args.out else (renders_dir / f"{slug}_{aspect_slug}.mp4")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    import tempfile
    with tempfile.TemporaryDirectory(dir=out_mp4.parent) as temp:
        pending = Path(temp) / "final.mp4"
        v236=beats_data.get("visual_standard") in ("flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9")
        if v236:
            from media_qa import normalize_audio
            mixed_wav=normalize_audio(mixed_wav,Path(temp)/"master.wav")
        render_animated_video(beats, durations, project_dir, mixed_wav, ass_path, pending, args.aspect, args.fps)
        from media_validation import verify_video
        properties = verify_video(pending,args.aspect,args.fps,total_duration)
        if args.v2:
            if digest(input_manifest(project_dir,beats_data)) != reviewed_inputs:
                raise SystemExit("Inputs changed during rendering")
            if load(project_dir/"growth_v2/compliance.json").get("input_manifest_sha256") != reviewed_inputs:
                raise SystemExit("Review changed during rendering")
        if v236:
            from media_qa import inspect,planned
            windows,_=connected_schedules(beats,project_dir,durations)
            qa=inspect(pending,args.aspect,args.fps,total_duration,1,load(words_path),planned(beats,durations,windows),directed_dark="director_v241" in beats_data)
            if qa["issues"]:
                save(out_mp4.with_suffix(".failed.qa.json"),qa)
                raise SystemExit("Final media QA failed: "+str(qa["issues"]))
            save(out_mp4.with_suffix(".qa.json"),qa)
        os.replace(pending,out_mp4)
        if args.v2:
            save(project_dir/"growth_v2/render_manifest.json",
                 {"input_manifest_sha256":reviewed_inputs,"video_sha256":sha(out_mp4),"properties":properties})
    print(f"[done] Verified output: {out_mp4}")


if __name__ == "__main__":
    main()
