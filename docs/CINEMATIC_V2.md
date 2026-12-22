# Growth V2 cinematic visual overhaul — no additional paid dependencies

## Status and scope
The optional `cinematic_v2` profile adds a shot-level contract, locally supplied raster/SVG layers, deterministic camera and object transforms, full-screen composition, visual previews, quality heuristics, thumbnail composition and approval integration. It is motion graphics, not general-purpose AI video generation: the editor/agent must create meaningful original art, poses, physical mechanisms and shot direction. No paid API, subscription, download or cloud inference is invoked. Existing Python, Pillow, Chromium/Playwright, FFmpeg and the existing voice stack suffice. Local compute, optional image-generation quotas and creator time remain costs. Reuse approved assets where meaningful; never substitute text cards when art is unavailable.

## Baseline and rollback
Baseline feature remote commit d1cbb64d4c4458540fcc9510419d3bf96383cecf. No changes to main. Keep working projects in separate folders/worktrees. Legacy V2 episodes omit render_profile or set legacy; legacy beats and thumbnail generator remain unchanged. The project isolation tool copies cinematic layer assets too, but excludes approvals and renders. Revert the cinematic commits or switch to the previous worktree if needed. Do not reuse old preview/compliance approvals after a code or asset change.

## Workflow (Windows or Linux; use your existing virtualenv)
1. Prepare a **new** isolated project via `growth_v2.py PROJECT --prepare-isolated DEST`. Preserve baseline audio and video separately. Read research and verify actual safety advice with qualified reviewers, especially the previous suspension-trauma/post-rescue section. Never blindly copy it. For the pilot, prefer a reviewed, non-safety-critical mechanism or the corrected Backdraft script.
2. Run `growth_v2.py DEST --storyboard` for shot briefs. It is a draft, not an automatically completed storyboard. Assign scene-specific subjects, actions, environments, shot framing, continuity and assets. Author meaningful visuals that explain the narration. Use existing free/included image tools only within quota; optionally draw original illustrations in free local tools (e.g. SVG editor). Store approved raster layers as PNG/JPEG/WebP under assets; keep transparent foreground layers as PNG. No external image URLs or SVG scripts. Track licenses and hashes using existing compliance records.
3. Edit `growth_v2/episode.json` in the isolated project: set `"render_profile":"cinematic_v2"`; replace **all** beats' visual_type with CINEMATIC and add scene data. Preserve id/text/claim_ids and other editorial fields. Remove old image/svg_code. Use the native aspect. Each layer has a normalized [x,y,width,height] box in viewport percentages. Layer order is back-to-front. Separate camera and layer keyframes; t is normalized elapsed beat time, x/y are viewport percentage translations, rotation degrees, scale multiplier, opacity 0..1. Missing transforms use identity. Keyframes must include t=0 and t=1, strictly increasing. Place specific reveals at fractions corresponding to actual narration timing. Fade transitions fade from background, not a cross-dissolve. Different poses may be separate layers using opacity. Optional pivot [x,y] in percentages positions a rotation origin. Particle layers use kind particles and role effect; parameters count (1..80), seed (32-bit unsigned integer), color (#RRGGBB), size (0.3..8% of layer width), dx/dy (-100..100 percentage drift). Deterministically animated dots are stylized accents, not scientific simulations. Do not pretend these primitives produce automatic physics simulations.
4. `growth_v2.py DEST --asset-inventory` lists present/missing layer art and hashes; missing assets are blocked by renderer. Document rights in compliance.json. Use local reusable character sheets/environments; author consistent original art rather than mimicking existing creators. No paid generation allowed by default.
5. Run `render_2d.py DEST --v2 --sync-script`, existing voice.py and words.py if narration changed. Reuse verified audio/timestamps only when exact text/timing remains identical.
6. Run `render_2d.py DEST --v2 --preview-only`. Review preview_grid, motion_grid and each three-frame sequence (15%, 50%, 90% of beat). Warnings indicate sparse/similar/low-motion samples, not a judgment of art. Hard blocks include low-detail samples and invalid scene contracts. The preview key includes assets, template, animation JS and audio timing. When inputs change, regenerate all previews. A same-key selective preview refresh is supported.
7. Run `render_2d.py DEST --v2 --animatic` for a half-resolution 12fps draft using narration and captions (no final mixed soundtrack). Add --opening-preview for initial whole beats through approximately 20 seconds, saved as DRAFT_opening.mp4. Never publish either draft. A separate isolated project is recommended for a section pilot; do not copy approvals from the full episode. Inspect full motion, caption placement and pacing; final caption review remains mandatory.
8. Create three real source-art concepts in packaging.json with distinct images (including both sides of split), title, thumbnail_text, concept, promise and layout. Optional focal_points: array of normalized [x,y] crop positions; text_position top/bottom. The diagram layout now uses full-bleed supplied diagram artwork. Run `growth_v2.py DEST --thumbnails --font DEST/assets/your-licensed-font.ttf`. Inspect mobile_1..3 PNG at 320x180 and final 1280x720 images. Near-identical sources/outputs are rejected using downsampled pixel distance, which is a heuristic not a robust crop-invariant detector. No CTR prediction.
9. Record existing preview approval per GROWTH_V2.md and new growth_v2/visual_review.json. Use actual human review only. Required fields: reviewer, episode_sha256, motion_manifest_sha256 (SHA-256 of renders/beats_ASPECT/motion_manifest.json), approved, storytelling, meaningful_motion, caption_safe, continuity, factual_visuals, thumbnail_promise, mobile_readability (all true only after review), warning_resolution (explain each warning when present). Review the actual motion frames and animatic, not just a green check. Use growth_v2.py --review-manifest to bind compliance approval to current visuals, research and packaging. No fabricated qualified review, approvals, or analytics.
10. Run `growth_v2.py DEST --audit` then `render_2d.py DEST --v2` only when all gates pass. Final 24fps H264 production rendering, captions and audio verification remain unchanged. Run existing --final-review on the exact MP4 after full playback. No automated uploads.

## Minimal scene example (synthetic shape fixture, not a production art standard)
```json
{
  "visual_type": "CINEMATIC",
  "scene": {
    "subject": "Lever and support",
    "environment": "Workshop",
    "action": "Lever rotates around support",
    "visual_intent": "Show rotation",
    "continuity": "Same workshop as prior scene",
    "shot": "mechanism",
    "transition": "cut",
    "camera": [{"t":0},{"t":1}],
    "layers": [
      {"id":"room","kind":"image","asset":"assets/workshop.png","role":"background","box":[0,0,100,100],"keyframes":[{"t":0},{"t":1}]},
      {"id":"lever","kind":"image","asset":"assets/lever.png","role":"subject","box":[15,20,70,50],"keyframes":[{"t":0,"rotation":-12},{"t":0.6,"rotation":15},{"t":1,"rotation":15}]}
    ]
  }
}
```
For SVG layers use kind svg and svg containing namespace-qualified inline SVG with viewBox and physical object geometry (at least two path/polygon/polyline/ellipse elements, not a rectangle/text card). Use the existing safe SVG allowlist.

## Release criteria
- Existing unit and real-browser regression, both aspects and deterministic preview.
- Three distinct original thumbnail concepts and readable mobile exports.
- Each shot conveys the claim with visual evidence and meaningful motion; aim for the proposed 90%/85% story coverage and 70%/60% motion targets, **manually time** the coverage; pixel proxies cannot prove this.
- No safety instructions lacking qualified verification, no publication from test fixtures.
- Compare baseline and cinematic pilot, record render time, cash spend (default zero new paid services), creative review, and actual channel metrics after user-authorized publication. No guarantee of CTR or monetization.
- Pending local Windows runs, full production artwork/voice/preview and pilot comparison. Advanced pose rigs, simulated fluids, spline path motion, complex effects and cross-scene transitions are future enhancements beyond the transform-based engine. No claim of full production readiness.
