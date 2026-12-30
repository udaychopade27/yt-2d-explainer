# Cinematic V2.4.1 — Creative Execution
Opt-in atop V2.4 and `flat_v2_3_9`. All prior profile identifiers remain unchanged. Use free local Python, SVG, Playwright Chromium, Pillow, FFmpeg/FFprobe, Kokoro and Faster-Whisper. Existing source attribution in CINEMATIC_V2_4.md remains applicable; no new external code is copied.

## Source → cheap evidence → expensive evidence
From repo root, use `S=.agents/skills/yt-2d-explainer/scripts` (PowerShell: `$S=".agents/skills/yt-2d-explainer/scripts"`). Substitute actual project paths. First read the V2.4 and V2.3.9 guides for research, source SPEC, analysis and director schemas. Keep source documents outside generated output; compile into a new folder. Put the episode and assignments into the project's growth_v2 folder without deleting other project evidence.

```sh
python "$S/director_v241.py" brief episode-before-scenes.json
python "$S/director_v241.py" compile SPEC.json --analysis analysis.json --director director.json --meaning meaning.json --execution execution.json --out compiled
python "$S/director_v241.py" board compiled/episode.json --out PROJECT/growth_v2/director_board
python "$S/director_v241.py" review-board compiled/episode.json --board PROJECT/growth_v2/director_board --review PROJECT/growth_v2/storyboard_review_v241.json
```

The brief accepts the raw locked episode object (id, text, claim_ids per beat), not a generated scene-based assessment. Use a separate semantic reviewer and visual author. Do not populate an approval from the compiler. Board review is nominal, not voice-aligned. After board acceptance, sync the actual full project's script using the existing render_2d --v2 --sync-script route, prepare audio using fasttrack_v24.py audio with a locally trusted model manifest, or reuse verified frozen controls. Use the existing script/audio/word integrity checks. Then:

```sh
python "$S/director_v241.py" excerpt PROJECT/growth_v2/episode.json --project PROJECT --out REVIEW/excerpt --start 0
python "$S/director_v241.py" verify-excerpt PROJECT/growth_v2/episode.json --project PROJECT --out REVIEW/excerpt
```

Optional --end is an exclusive beat index. Select whole consecutive beats totaling 15–25 seconds (start/end based on locked narration boundaries). The excerpt is a separate folder with sliced WAV, lines, words, motion/geometry manifest, ASS, decoded MP4, QA, validation report and provenance. It is never a completed production video. Excerpt does not use or relax full production duration rules. Old opening-preview remains available for prior profiles; directs V2.4.1 callers to excerpt. Full animatic still uses `render_2d.py --project PROJECT --v2 --animatic` after the board gate; follow existing CLI documentation for final rendering. The existing archive command refuses a ZIP >=100,000,000 bytes. Keep original WAV/MP4 and raw evidence locally; curate only review clips.

## New contracts
Exact top-level meaning fields: version="2.4.1", script_sha256 (same ordered text/claim lock as V2.4), reviewer, beats keyed by beat id. Each beat has an ordered list of rows: id, obligation (independent V2.3.9 obligation id), kind, entities, performer, target (empty if none), phrase (contiguous words from obligation), outcome, critical (boolean), representation (literal/diagram/analogy/implicit). Cover all words and entity identities; require observable action for action obligation, no implicit critical meaning. Kinds: presence, recognition, movement, destination, contact, attachment, ground, transformation, comparison, cause_effect, environment, acting, payoff.

Execution fields: version, meaning_sha256 (episode_schema.digest of whole meaning document), author (different from reviewer), beats. For each beat:
- viewpoint (match director: wide, medium, close, macro, overhead, cutaway, comparison, pov, diagram, reveal), camera (existing keyframes), transition (cut/fade). Compiled actual scene uses these, not merely prose.
- mappings keyed by requirement id: parts (entity → array of layer:part refs, identifying features for recognition), event (graph event id; empty only for non-timed requirements), evidence (concrete observable result), tolerance (0.001–0.05 normalized short dimension), direction (any/left/right/up/down), minimum (0–1; movement/destination ≥0.02). Travel bound to a character torso and a destination event.
- attachments: child (tagged SVG group), parent (tagged part), child_anchor, parent_anchor (SVG coordinates; for hands exact ellipse anchor), from/until (start/end or event-id:start/end), tolerance (0.001–0.03). Explicit grip/pickup/transfer/release. No overlapping parents or chained attachments. Free pose must meet the held pose at release.
- grounding: actor, support (actual tagged part), from/until normalized progress, tolerance (0.001–0.02). No overlapping intervals for one actor. One sole planted; no penetration. Supports and captions remain independently checked.
- travel: actor, event, waypoints (at least two [x,y] CSS translation percentages, start and end separated by at least 2). Destination evidence must bind the torso, not a limb.
- style: palette (exact selected treatment colors), contrast, depth, context. Qualitative visibility and contextual truth remain review requirements.

See the small synthetic JSON fixture under docs/examples/v241 (not a video or a creative approval). It is a schema reference, not a reusable topic template.

## Independent reviews
At growth_v2/storyboard_review_v241.json: episode_sha256 (digest), manifest_sha256 (file SHA-256), reviewer (distinct from semantic/visual authors), requirements keyed by "beat-id:requirement-id", with sheet filename, sha256, phase=start/change/end/all, status, observation (specific, >=8 words); defects=[] only if truly none; creative_approved=false. All sheets must be genuine PNGs and match hashes/dimensions.

At growth_v2/render_review_v241.json: episode_sha256, video_sha256 (actual full animatic), evidence_sha256 (exact validation_v239.assess evidence hash map), reviewer, defects, requirements (same keys, each status/observation/seconds within event), checks (CR-01 through CR-13, timestamp/observation/status), scores (appeal, script_alignment, storytelling, recognizability, meaningful_animation, continuity, pacing, thumbnail; score, status, observation, seconds), human (reviewer, continuous_muted, continuous_audio, video_sha256, notes). Record NOT TESTED truthfully when not performed. Human flags must be explicitly confirmed by the actual reviewer. All scores >=8 are an intended release threshold, not generated results. Existing creative and compliance reviews are still required; these new records cannot authorize publication independently.

## Acceptance and test scope
D-01 initial binding and released pose; D-02 explicit excerpt evidence; D-03 decoded dark-content vs pixel-black discrimination (warning, not creative pass); D-04 explicit opening/animatic/production FPS/size; D-05 human gate. CD-01–10: independent clause coverage, actual viewpoint, torso destination, sole contact, distinct art features, event/shot progression, treatment differences, evidence-backed critique, contextual staging, independent review. Automated contracts cannot prove artistic merit or full semantic entailment. Use actual clips and independent reviewers for those criteria. Test all prior versions, then focused real-browser excerpts, cold and warm audio cache, and only then full validation. Never suppress prior high-severity gates merely to pass benchmarks.
