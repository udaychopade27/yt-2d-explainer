---
name: yt-2d-explainer
description: Produce deterministic, illustrated and animated-SVG 2D explainer videos (16:9 long-form and 9:16 Shorts) for Applied Logic, Survival Scenarios, Riddles, and Historical Engineering Failures using an audio-first beat sheet, Playwright CSS/SVG templates, and FFmpeg stitching.
---

# YT 2D Explainer (Hybrid Illustration + Animated SVG)

Lean 3-stage pipeline for `@SurvivalLogic` faceless 2D explainer videos with **zero text-only slides** and **zero script-to-visual drift**.

## V2.4.1 creative execution (opt-in)
For new directed drafts use [V2.4.1 skill](../yt-2d-explainer-v241/SKILL.md) and [implementation guide](../../../docs/CINEMATIC_V2_4_1.md). The connected V2.3.9 renderer remains the rendering foundation; this is a separately locked creative execution profile, not a replacement for earlier projects.

## V2.4 creative director (opt-in)
For new directed drafts, use the [V2.4 skill](../yt-2d-explainer-v24/SKILL.md) and [V2.4 guide](../../../docs/CINEMATIC_V2_4.md). The existing V2.3.9 renderer and older projects remain supported.

## New cinematic projects (V2.3.9)
Use the portable [V2.3.9 entry point](../yt-2d-explainer-v239/SKILL.md) and [implementation guide](../../../docs/CINEMATIC_V2_3_9.md) for new opt-in flat_v2_3_9 projects, not the legacy examples below. The skill—not session history—defines the creative workflow. Preserve all earlier profiles and approval gates.

## Channel Memory & Brand Standards (Read-In-Place)
Read your existing channel memory directly from `D:\video` rather than duplicating it:
- **Channel Memory & Pacing:** `D:\video\channel\CHANNEL_MEMORY.md` (5th-grade spoken English, 8–14 words/sentence, everyday toy analogies, ~50/50 `[A]` vs `[B]` answer randomization).
- **Voice Profile:** `D:\video\voice.md` — **Kokoro-82M `af_bella` at `speed: 1.05`**.
- **Brand Palette & Safe Zones:** `D:\video\channel\BRAND_GUIDELINES.md` (`#0A0F1D` slate, `#38BDF8` cyan, `#EF4444` hazard red, `#10B981` survival green, `#F2B23E` electric gold; 9:16 keeps top 12% and bottom 20% clear).
- **Sources & Fact-Check Policy:** `D:\video\channel\SOURCES_POLICY.md` (Tier-1 sources only: NTSB, OSHA, FEMA, PubMed, ASME; list `"sources": [...]` in `beats.json`).
- **YPP Strategy & Weekly Cadence (Mon–Sun @ 8:00 PM IST):** Publish **2 Long-Form Anchors/week (Monday & Thursday, `16:9`, 8–11 min)** to build watch hours before Feb 1, 2027, supported by **daily linked `9:16` Shorts** (Tue–Wed → Mon Anchor; Fri–Sun → Thu Anchor) routed via YouTube's **Related Video** link.
- **Monetization-Safe Shorts Rules:**
  - Every Short **must** set `"anchor_video"` and link to its `16:9` anchor in YouTube Studio.
  - **No Lazy Repackaging:** Write a fresh hook and `9:16` cliffhanger/paradox arc (never copy-paste the exact Long-Form Beat 00) to comply with YouTube's **Inauthentic Content** policy.
  - Toggle **Altered or synthetic content** in Studio whenever realistic AI illustrations are used.

## Prerequisites
- `.venv` with `playwright`, `pillow`, `kokoro-onnx`, `faster-whisper`, `numpy`, `scipy`, plus `playwright install chromium`.
- `ffmpeg` and `ffprobe` on `PATH`.

---

## Stage 0: Weekly Topic & Retention Research (Before Scripting)

Before creating `beats.json`, run a **Weekly Topic & Retention Research** pass using the existing modules in-place:
1. **Inputs:** Read `D:\video\channel\CHANNEL_MEMORY.md`, `D:\video\channel\SOURCES_POLICY.md`, and existing `projects/` folders (to avoid repeating hooks or topics).
2. **Research Modules:** Use [references/topic-scout.md](references/topic-scout.md), [references/survival-research.md](references/survival-research.md), [references/science-research.md](references/science-research.md), `scripts/research_dossier_generator.py`, and [references/fact-check.md](references/fact-check.md).
3. **Weekly Output (`2` Long-Form `5–8 min` + Linked Shorts):**
   - **2 Long-Form Anchors (16:9, 5–8 min):** Multi-step decision trees, survival gauntlets, or engineering failure breakdowns with chapter beats and retention teasers.
   - **Linked Shorts (9:16, 35–55s):** Isolated paradoxes, `[A]` vs `[B]` traps, or cliffhanger clips pointing to the anchor video (`"anchor_video"`).
   - **Visual Mapping:** Specify which beats use `ILLUSTRATION` vs `SVG_DIAGRAM` (target `3–4.5s` per beat).
4. **3-Point Retention & Fact Gate (Pass Required):**
   - **0–5s Visual Hook:** Concrete stakes question + immediate diagram/scene shift.
   - **Diagram Necessity:** At least 3 distinct `SVG_DIAGRAM` or `ILLUSTRATION` states (no text-only filler).
   - **Tier-1 Verifiability:** Confirmed NTSB/OSHA/FEMA/PubMed/ASME sources + zero overlap with recent `projects/`.

---

## Stage 1: Research, Script & Hybrid Beat Sheet (`beats.json`)

1. **Research & Retention Scripting:**
   - Topic discovery: [references/topic-scout.md](references/topic-scout.md)
   - Physics & engineering research: [references/survival-research.md](references/survival-research.md), [references/science-research.md](references/science-research.md), `scripts/research_dossier_generator.py`
   - **Scriptwriting & Hook Scoring (Mandatory):** Follow [references/scriptwriting-mastery.md](references/scriptwriting-mastery.md) (Hook → Hold → Payoff, Macro Open Loop, *But/Therefore* causal transitions, pattern interrupts) and [references/survival-storytelling.md](references/survival-storytelling.md). Score **5 hook options** with `scripts/hookscore.py` (`scripts/hooks.json`) before locking Beat 00.
   - Fact-checking: [references/fact-check.md](references/fact-check.md)

2. **Author `<project>/beats.json` (No Text-Only Slides):**
   Every beat **must** use one of two visual modes:

   - **`ILLUSTRATION` mode** (Narrative setups, physical disasters, survival environments):
     - Generate `assets/beat_XX.png` using `image-generator` with this **locked master style prefix**:
       > *"Flat 2D vector editorial illustration in Vox and Kurzgesagt explainer style, deep navy-slate background (#0A0F1D), high-contrast cyan (#38BDF8), electric gold (#F2B23E), and hazard crimson (#EF4444) accents, crisp geometric shapes, clean shading, zero embedded text or letters."*
     - Renders full-bleed with subtle Ken Burns drift (`scale(1.0)` → `scale(1.06)`), dark vignette edges, and at most **one** compact `hud_label` (max 4 words, e.g., `FLIGHT 781 • 1954`).
     - **Quota/Tool Fallback:** If image generation fails or hits rate limits, fall back to a high-contrast `SVG_DIAGRAM` beat rather than leaving a broken or blank frame.

   - **`SVG_DIAGRAM` mode** (Stress concentration, decision trees, timelines, probability splits, cross-sections):
     - **Object-First Rule:** Draw physical/visual objects (people icons, dot grids, vault doors, balance scales, pipes, force arrows) instead of rounded-rectangle text boxes. Aim for ~40–50% `ILLUSTRATION` beats per episode.
     - **Plain-English Rule:** Never use textbook jargon (*combinatorics*, *pairwise*, *Bayes*, *base rate*, *hydrostatic*) in narration, `hud_label`, `headline`, or `<svg>` labels—use everyday words (`hidden matches`, `false alarms`, `water pressure`).
     - Embed custom inline `<svg viewBox="0 0 800 450">...</svg>` in `svg_code` paired with a short `headline` (max 5 words) and `hud_label` (max 4 words).
     - Use CSS classes `.draw-line`, `.fade-in`, `.pulse-danger`, `.pulse-safe`, and `.pulse-gold` so `render_2d.py` animates them deterministically at 24 fps.

   - **Hard Length & Pacing Floors (Enforced by `retention_quality_gate.py` via `"format"`):**
     - **Long-Form (`"format": "long"`, `16:9`, 8–11 min):** **95–130 beats** and **1,300–1,800 spoken words** (`af_bella` 1.05x ≈ 160 wpm). Structure multi-case episodes into **6 scenarios × 16–18 beats each** (`~90s` per scenario: Hook/Setup → False Instinct → Physics/Engineering Mechanism → Aftermath/Lesson) + 6-beat Intro + 6-beat Scorecard Outro.
     - **Tight Dilemma Short (`"format": "short_tight"`, `9:16`, 50–65s):** **11–13 beats** (`130–170` words).
     - **Story Escalation Short (`"format": "short_story"`, `9:16`, 85–115s):** **17–23 beats** (`225–300` words: Hook → 3 Escalations → Countdown Dilemma → Wrong Choice Consequence → Right Choice Physics → Loop/Related Video CTA).
   - Run `retention_quality_gate.py <project>` **before** `voice.py` to verify beat/word floors.

   - **Optional Retention & Monetization Fields in `beats.json`:**
     - `"ambient": "amb_tension_drone.wav"` & per-beat `"sfx": "sfx_impact.wav"` (from `YT_SFX_DIR`, default `D:\video\channel-assets\sfx\`, mixed & normalized to `-14 LUFS`).
     - `"countdown": true` (or `3`) on dilemma beats to render a deterministic `3s → 0s` timer badge.
     - `"thumbnail": { "hook": "...", "imgA": "...", "imgB": "...", "labelA": "...", "labelB": "..." }` to generate `renders/thumbnail_16x9.png` (`1280×720` split-choice standard).
     - `"seo": { "titles": [...], "description": "...", "tags": [...] }` to populate `publish_notes.md` with ready-to-paste titles, timestamped description, and tags.
     - `"anchor_video": "<Long-Form Title>"` on Shorts to track the **Shorts-to-Long-Form Funnel** in `publish_notes.md`.

---

## Stage 2: Audio-First Timing

Generate narration (`af_bella` × `1.05`) and exact word timestamps **before** rendering visuals:

```powershell
.\.venv\Scripts\python.exe .agents\skills\yt-2d-explainer\scripts\render_2d.py <project> --sync-script
.\.venv\Scripts\python.exe .agents\skills\yt-2d-explainer\scripts\voice.py <project>
.\.venv\Scripts\python.exe .agents\skills\yt-2d-explainer\scripts\words.py <project>
```

---

## Stage 3: Anti-Repetition, Contact Sheet Gate & 24 fps Render

1. **Anti-Repetition & Fact-Check Gate:**
   ```powershell
   .\.venv\Scripts\python.exe .agents\skills\yt-2d-explainer\scripts\retention_quality_gate.py <project>
   ```
   Verifies `beats.json` varies its opening hook, beat sequence, and topic from the last 5 episodes (preventing YouTube "Inauthentic Content" flags) and checks for Tier-1 `sources`.

2. **Inspect `renders/preview_grid.png`:**
   ```powershell
   .\.venv\Scripts\python.exe .agents\skills\yt-2d-explainer\scripts\render_2d.py <project> --aspect 16:9 --preview-only
   .\.venv\Scripts\python.exe .agents\skills\yt-2d-explainer\scripts\render_2d.py <project> --aspect 9:16 --preview-only
   ```
   Verify illustrations, SVG `viewBox` scaling, and top/bottom safe zones before encoding.

3. **Encode 24 fps MP4 + `publish_notes.md` + YouTube `.srt`:**
   ```powershell
   .\.venv\Scripts\python.exe .agents\skills\yt-2d-explainer\scripts\render_2d.py <project> --aspect 16:9
   .\.venv\Scripts\python.exe .agents\skills\yt-2d-explainer\scripts\render_2d.py <project> --aspect 9:16
   .\.venv\Scripts\python.exe .agents\skills\yt-2d-explainer\scripts\title.py --title "<Title>" --thumb "<Thumb Hook>"
   ```
   Outputs `<project>/renders/<title-slug>_16x9.mp4` (or `_9x16.mp4`) with gold active-word captions, `<project>/renders/subtitles/<title-slug>.srt` (for YouTube Studio multi-language subtitles/auto-dubbing), `<project>/renders/<title-slug>_thumbnail_16x9.png`, and `<project>/publish_notes.md`.

## Selective Retry & Asset Caching
Keep valid `assets/beat_XX.png` and `data/narration.wav` cached—only re-run the failing layer:
- **Weak hook / phrasing:** Edit `beats.json` → re-run `retention_quality_gate.py` + Stage 2 (`voice.py` / `words.py`).
- **Single bad SVG or illustration:** Fix that beat's `svg_code` or `assets/beat_XX.png` → run `render_2d.py <project> --beat <idx> --aspect 16:9` to refresh `preview_grid.png` without re-rendering other beats or TTS.
- **Caption / styling tweak:** Edit `scene.html` → re-run `render_2d.py <project> --aspect <16:9|9:16>` (no TTS or image regeneration).

## Growth V2 (opt-in feature branch)
For a V2 episode, use the repository's docs/GROWTH_V2.md workflow and scripts/growth_v2.py. Treat static research and legacy scripts as unverified drafts. Never infer or invent analytics, claim approvals, expected CTR, or policy eligibility. V2 requires explicit human review and uses render_2d.py --v2. No automatic publishing.

## Cinematic Growth V2 (recommended for new production; no paid API)
For new episodes use `render_profile: cinematic_v2` in the canonical episode, not the legacy SVG/card workflow. Follow [Cinematic V2 workflow](../../../docs/CINEMATIC_V2.md) (repository root docs). Generate original artwork with already available tools or author meaningful object SVG; never purchase or call a paid provider automatically. Missing art blocks production. Keep backgrounds, subjects and relevant effects separately layered. Use native 9:16 or 16:9 framing, no dashboard counters, and no generic text cards. Approve motion samples and mobile thumbnails before final render; never fabricate review records. Legacy projects remain supported for comparison only. Keep projects and assets local.

## Budget-friendly Cinematic V2.1/V2.2 (legacy opt-in)
Follow [original flat vector art direction](references/visual-style.md) and repository [FLAT_V2.1 workflow](../../../docs/FLAT_V2_1.md). For existing V2.2 projects use `visual_standard: flat_v2_2` with `render_profile: cinematic_v2`; follow [Cinematic V2.2 connected scene workflow](../../../docs/CINEMATIC_V2_2.md). Each beat needs required entities, voice-timed actions and observable results, anchored contacts and physical relationships where relevant. Author original topic-specific art; no unrelated moving icons, floating objects, false mechanism motion or decorative zoom-only explanation. Verify captions and thumbnail protected subjects; review the actual captioned animatic against the script. Never invent quality approvals. The original local SVG catalog, scene materializer and rig avoid mandatory image generation. Author scene-specific compositions and action; do not use repetitive generic templates. No additional paid tool or API without explicit owner authorization. Preserve legacy and earlier cinematic projects; never auto-upgrade approved artifacts. Follow existing evidence, compliance, preview and final human gates.

## Cinematic V2.3 (legacy opt-in, zero paid API)
Follow [the V2.3 workflow](../../../docs/CINEMATIC_V2_3.md). Author original, emotionally readable, topic-specific 2D scenes; no photorealism requirement and no paid API. Lock the factual script and its claims BEFORE art. For every beat independently write an intent contract with exact narration digest, entities and distinct appearances, physical interactions, numeric constraints, observable action and result. Do not infer that a matching word or a spinning icon demonstrates understanding. Choose a complete mechanism or create original SVG components if the catalog lacks it; do not substitute an unrelated icon. Keep a consistent scene world and ground plane. Use wide setups, intentional close-ups, comparisons and payoff; purposeful static diagrams are acceptable. Generate native portrait and landscape artwork, protected subject regions and independent thumbnail concepts. Render the full captioned draft and review every beat, including event-specific before/during/after frames and all scientific claims. Automation checks declared relationships, not open-ended truth or artistic merit. Never fabricate approvals. Prior standards remain opt-in for existing projects; don't change or render approved source projects in place.

## Cinematic V2.3.1 (new projects; zero paid API)
Use `render_profile: cinematic_v2` and `visual_standard: flat_v2_3_1`. Read [V2.3.1 implementation and authoring guide](../../../docs/CINEMATIC_V2_3_1.md) before authoring. Preserve existing projects. First verify source claims, units, approximations and viewpoint. Map every narrated claim to concrete visible evidence; plan a meaningful setup/action/result sequence. Build native aspect SVG assemblies with mandatory components, tagged geometry, physical contact and measured relationships. Use complete topical artwork, adult editorial characters, grounded locations, readable visual hierarchy, independently composed thumbnails and purposeful changes rather than repeated generic icons. If the library cannot depict the subject, author original SVG, never substitute an unrelated asset. Sample actual browser geometry and event frames before reviewing full captioned playback. Correct every blocker, resolve warnings with evidence. A passed test or generated report is not human approval. Never fabricate approval, publish automatically, or spend money on APIs.

## Cinematic V2.3.2 — previous standard
Use this standard only for existing V2.3.2 projects or explicit compatibility tests. Earlier standards remain opt-in and immutable. Follow [Cinematic V2.3.2](../../../docs/CINEMATIC_V2_3_2.md). The reusable skill is the deliverable: never patch only a pilot, hard-code a topic, or treat an attractive still as successful animation.
1. Lock final narration and verified claims **before** selecting artwork. Run the read-only semantic brief; independently author clauses in sequence, essential entities, acting subject, stationary reference, observable initial/result states, quantities, and storyboard purpose. Reject unsupported actions rather than substituting a generic icon.
2. Author native-aspect, original vector compositions with distinct foreground, background and targeted animated parts; use actual contact, model and camera-neutral behavior evidence. Use direct manipulation, routes, oscillations and connected models rather than translating a whole diagram. Keep essential geometry legible; preserve educational caveats.
3. Generate the full captioned animatic and distinct thumbnail concepts, inspect playback against each narrated clause, resolve every flagged warning individually. Require independent creative review of exact artifacts. No generated approval records, no automatic publication, no paid APIs.
4. Correct reusable capabilities in scripts/catalog/contracts/tests; re-render affected isolated scenes only, retain the locked script and semantic plan, and stop after three failed correction attempts for human direction. Never merge feature work into main without separate authorization.


## Cinematic V2.3.3 — new authoring standard (zero paid API)
For newly authored projects use `render_profile: cinematic_v2`, `visual_standard: flat_v2_3_3`. Read [V2.3.3 authoring and validation](../../../docs/CINEMATIC_V2_3_3.md) alongside the V2.3.2 semantic contract. Do not upgrade old projects.
- Lock the full duration, script and research first. Independently author both semantic and creative plans; cover named objects, visible outcomes, causal relationships, quantities, and shot purpose. Reject disconnected stock primitives unless an explicitly justified symbol communicates better.
- Design original vector scenes using topic-appropriate silhouettes, native compositions, clear focal subjects and camera-neutral mechanisms. Extend reusable assets and models when required; never special-case a pilot. Use coupled motion, contact, containment, fixed axes and closed routes only when physically appropriate. Check claims, including numeric relationships, before rendering.
- Run the local thumbnail history scan before creating new thumbnail proofs. Independently review conceptual relevance, diversity, mobile readability, and exact bytes. Generate a full-duration captioned animatic, not a smoke clip, before creative review. Technical pass is not creative approval.
- Use local tools only. Resolve every warning; require independent review and exact artifact hashes, plus minimum creative scores and no critical defects. No fabricated approvals or automated publication. Push only the requested feature branch; never merge main without authorization.
