# Cinematic V2.3.4 — creative direction candidate

This version is an opt-in, original flat 2D authoring/render path. V2.3.3 and older episodes remain supported. No paid provider; no topic-specific renderer branches. An authoring agent is the creative director, not a deterministic aesthetic classifier. Read this alongside V2.3.2/3 semantic and creative contracts. Technical tests cannot prove creative appeal or scientific truth.

## New authoring workflow

1. Verify research, facts, intended audience, narration and episode duration. Lock script before choosing assets. Write the existing independent semantic plan, then use `python .agents/skills/yt-2d-explainer/scripts/flat_v2.py --creative-brief <locked-episode.json>` for the exact direction-plan script digest and ordered beat list. Do not derive independent plans from existing artwork. Plan a visual hook, meaningful progression, payoff and native portrait/landscape framing. Establish one coherent palette and original visual style appropriate to the topic.
2. In flat assignments or draft assignments set `visual_standard: flat_v2_3_4`, and preserve existing `semantic_author`, `semantic_plan`, `creative_plan` and hashes. Supply `direction_plan` as described below. No automatic approval facts or review scores. Render only a draft until the review gates pass.
3. Use `flat_v2.py --catalog` to see original local components. New illustrated props: computer, network_server, phone, pump, heart (stylized exterior, **not** a medical anatomical model), car, tree_canopy, satellite. Environments: studio, office, laboratory, city, nature. Use original custom SVG when the subject differs; do not relabel a generic prop as another object. Follow established SVG allowlist, part tags, anchor and claim contracts.
4. Author each scene with a single focal question, intentionally ordered layers, native background, appropriate shot type, visible evidence for each dynamic clause, and caption placement. Use schematic/minimal treatment only when it clearly aids understanding. Reuse assets with a meaningful reason, not repeating identical layouts. Optional `pan_depth` for decorative background/foreground layers in [0,1.5] changes only translation relative to camera pan; it is not a full 3D/parallax solver.
5. Build through existing `flat_v2.py --episode ... --assignments ... --out ...` or draft materialization. Keep project copies isolated. Generate valid narration using authorized existing local narration workflow or recorded audio, word alignment, then preview and animatic; use separate `--sync-script` command. Preserve all output evidence and existing release safeguards.
6. Preview actual part-level geometry and caption-mask rectangles sampled at the same 4 Hz timestamps. Every important part in the assembly is protected. Decorative untagged backgrounds are not. Bounds are conservative rectangles, not pixel-perfect occlusion. At every sample inspect tether endpoints and relevant geometry; manually inspect transient defects between samples. Only same-script, same-geometry, same-audio evidence is accepted.
7. Design three distinct thumbnail concepts with original independently staged scene specs, real subject protection at .65 export progress, and export proof files. A split uses two purpose-composed different artworks; never crop a scene into halves if the subject would be lost. Existing history gate and mobile previews apply.
8. Complete full draft and independent creative review. Final V2.3.4 output defaults to 30 FPS at 1080×1920 or 1920×1080; earlier standards keep their 24 FPS default. Draft remains low-resolution 12 FPS. Record actual rendered quality, not a promise.

## Direction document
`direction_plan`: exact keys `script_sha256`, `direction`, `shots`. Script digest is the existing digest of [(beat id, text, claim IDs), ...]. `direction` fields:
- objective, audience, tone, style, hook, payoff: independently authored nonempty text.
- palette: 4–8 unique hex colors. Use it deliberately; new environments accept five selected colors in `options.palette`.
- mode: mechanism, character, process, comparison, environment, abstract, mixed.
- characters: map stable ID to character design; empty if not needed.

`shots` maps every beat id to exact keys:
- kind: establishing, action, detail, cutaway, comparison, reaction, reveal, payoff, transition, recap.
- chapter, world, purpose, new_information, transition_reason, composition_reason: text.
- focal: existing essential tagged part `layer:part` on subject layer.
- depth: layered (background, subject, foreground in order), diagram, minimal.
- state_in, state_out: named story-state map of string values; use stable keys and an actual narrative state, including changes in the world, object or character.
- continuity_break: empty string, or explicit reason for discontinuity.
- characters: every actor ID in that shot maps to {emotion, action, gesture, phrase}; gesture and emotion must match actual rig and expression. For reach/walk/react use uniquely quoted event phrase. Idle/hold may be incidental.
- grounded: list of existing part IDs whose assembly checks require continuous grounding, where applicable.

The independent creative plan retains its V2.3.3 fields. For art entries with form illustration, add `profile` (one of new named profiles or custom), `components` (named recognizable cues mapped to real tagged descendant geometry), and `silhouette_reason` for custom. For named profiles use all required components, described by the Python `illustration_v234.PROFILES` catalog. Do not confuse labels with painted parts. Symbols must have an explicit pedagogical reason. This is a structural guard, not an automatic image recognizer.

Use one consistent direction and character bible throughout the episode; final shot resolves with payoff/recap. Continuity checks compare shared named state in adjacent shots; do not omit state solely to bypass a mismatch. Motion review flags recurring ABAB rendered compositions; justify intentional recurrence only with identified information gain.

## Actors and animation
Generate `category: character, asset: actor` with options.identity fields id, skin, hair, shirt, trousers (hex colors), hair_style (short/long/curly/bald), proportion (adult/child), and expression neutral/happy/concerned/surprised/angry/sad. Design is exact-byte reproducible per identity and expression. Character rig supports articulated shoulder, elbow, hip, knee and head movement, blink and existing modes idle/walk/reach/react/hold. Use explicit authored expression changes between shots. Do not claim facial lip-sync, IK, costume-specific designs, or realistic walking physics; use grounding/tether checks or custom authored parts where needed.

New semantic behaviors:
- conceal: parameters {from:1,to:0}, visible starting subject, hidden ending subject. Existing reveal stays 0→1. Unambiguous disappearance language must not use reveal.
- act: parameters {gesture:"reach"|"walk"|"react",min_fraction:<.005.. .5>}; registered actor joint group subject, stationary independent visual reference, matched graph event, gesture must meet sampled observed relative motion. Avoid independent transforms on the same rig part.
- optional scene.tethers: each {line:"layer:cord", a:{part:"layer:source",point:[x,y]}, b:{part:"layer:receiver",point:[x,y]}, tolerance:<0.. .02>}. The tether must be an actual tagged SVG line, each endpoint a local SVG coordinate on a different real tagged part. It is recomputed after every frame's transforms, measured against independently transformed anchors; it does not solve rope sag, tension or arbitrary physics automatically. For complex pulley/chain mechanics retain existing typed model evidence.

Rotation evidence checks that the authored pivot lies on the subject/reference and remains stationary in camera-neutral coordinates. Intentional external pivots require the reference to represent that actual support.

## Creative acceptance
Independent creative_review.json retains V2.3.3 bindings and clause notes, warnings, thumbnail hashes and reviewer identity. Add checks object with each CR-01..CR-13 row {status:"PASS"/"N/A",evidence:"timestamp and observed reason"}; N/A permitted only for CR-03 and CR-04 in character-free episodes. Require human_review=true, muted_review=true, audio_review=true, high_severity_defects=[]; record nothing until the reviewer actually conducts the review. Creative scores apply independently: appeal 8.5, script_alignment 9, recognizability 9, continuity 8.5, meaningful_animation 8.5, sync 9, thumbnail 8.5, character_quality 8.5 when applicable. No averaged pass. CR-01 opening hook; 02 art direction; 03 identity; 04 acting; 05 environment/depth; 06 continuity; 07 meaningful progression; 08 captions; 09 pacing; 10 payoff; 11 muted comprehension; 12 audio clarity; 13 cross-topic consistency (reference independent holdout evidence). For factual or safety-critical projects follow previous research/compliance restrictions; this is not a technical substitute for scientific review.

## Phase verification and Windows handoff
1. Part bounds/captions/tethers/conceal/pivot/CLI tests.
2. Script-locked direction; malformed or stale plans rejected.
3. New multi-part illustration catalog, actual cues and generic-art negative fixtures.
4. Native environment aspects, layered order, grounding and decorative camera pan.
5. Stable identity and expressions; articulated actor gestures, browser evidence.
6. Semantic conceal/act tracks and original causal/quantity tests.
7. Recurrence, continuity, purposeful shot progression.
8. Protected thumbnail geometry and existing mobile crop/duplicate checks.
9. Independent review fields and stricter scores; no fabricated approvals.
10. Existing and new regression/real-browser smoke fixtures. Full pilots and holdouts are a separate, mandatory creative stage.

Run `runtime_preflight.py --launch-browser --model-hashes <trusted-hashes.json>` in a provisioned Windows environment and `RUN_RENDER_SMOKE=1` full unittest suite. Both GitHub CI jobs must pass for exact commit. On Windows use new detached worktree; preserve all existing project archives. Generate five fresh pilots (mechanism, technology, character-driven, biology, multi-minute long-form), then freeze code and choose two independently undisclosed topics, with at least one character-led and one new domain. Use real full-captioned MP4s, original artwork, three thumbnail variants per applicable long, no paid providers. Test both resolutions at 30 FPS without creating release approvals. Conduct independent full playback and clause audit, mobile previews, muted and audio review, CR matrix and evidence. Include defect register, cost, exact commit and archive hash. Do not patch pilot-specific code; if skill changes are needed restart holdout with new topics. No publication, no merge to main.

The technical candidate does not establish appeal, broad future-topic generalization, or completed production validation until this evidence exists.
