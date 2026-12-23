# Cinematic V2.3.3: reusable creative and causal quality

The skill, not its test videos, is the product. Use the new opt-in standard for new episodes and preserve old projects. No paid APIs, image generation, or remote inference required. This release adds deterministic checks, not automatic open-ended visual understanding.

## Ten phases and acceptance evidence

| Phase | New contract | Acceptance |
|---|---|---|
| 1 | Duration | Narration estimate at 90–180 WPM intersects profile and target ±10%; actual audio is in range. Test 24-second fake longform rejection. |
| 2 | Independent creative brief | Hash locked narration and map article-led mention candidates, clauses, entities and visible payoff; missing mention fails. |
| 3 | Editorial art | Illustration requires multiple painted shapes; symbol must be justified. Independently review recognizability. |
| 4 | Vector extensions | Catalog includes original laptop, server rack, refrigerator, coil, hydraulic cylinder, valve, router and fixed-axis planet; tags validate and legacy profiles reject new assets. |
| 5 | Causal behavior | Independent groups coupled by signed displacement; contact, containment, fixed orientation and closed route available. Check actual sampled geometry. |
| 6 | Scientific models | Co-located light and orbit center, fixed orientation, orbital period and elapsed-time evidence; ideal volume/displacement ratio consistency. |
| 7 | Editorial structure | Declare shot purpose, visual question, payoff and per-clause result; human review composition, narrative variety and continuity. |
| 8 | Timing and visibility | Match equivalent observed cardinal spans and preserve script spelling; localized pixel change and topmost paint probes flag likely issues. |
| 9 | Thumbnails | Local history scan, exact and near-duplicate checks and independent review of current three thumbnail bytes. |
| 10 | Review and release | Independent review binds episode, full animatic, motion manifest and thumbnails; all critical defects resolved and score thresholds met. |

## Workflow

1. Before creating art, lock research and narration. Estimate length and run `render_2d.py PROJECT --v2 --sync-script` once an episode exists. Full drafts outside the duration range fail. Explicit `--smoke-clip` can accompany sync, preview or animatic for engineering tests; it creates `DRAFT_smoke.mp4`, never a full review artifact. An opening preview remains partial. Never submit either as a full production video.
2. Independently create the V2.3.2 semantic plan. Additionally supply `creative_plan` in assignments as a separate document with `script_sha256` (same script digest as semantic plan) and `beats` mapping beat ID to the following:
   - `narration_sha256`, `shot` (problem/demonstration/closeup/cutaway/comparison/process/application/recap/transition), `visual_question`, `visible_payoff`.
   - `mentions` maps each distinct word after a/an/the (conservative detector in creative_v333.py) to an `entity` whose semantic description includes the candidate, or a specific `review_reason`. Independently identify implicit entities too; heuristic does not find all nouns.
   - `art` maps every semantic entity to `form` (illustration or symbol) and `recognition_cue`; symbols require `review_reason`. Multiple SVG shapes are not proof of realism or recognizability.
   - `outcomes` maps clause ID to `entities` and `observable_result`. Explicit causal phrases need a causal check or reason requiring independent review.
3. Add scene `causal_checks` list (empty only if not applicable): each has `kind`, `clause`, `a`, `b`, `tolerance`. Use semantic entity-part bindings. `coupled` adds signed `ratio`, optional `area_ratio` for ideal incompressible mechanics (absolute displacement ratio × area ratio = 1); driver is a translate/settle track, follower is a separate untracked group in the same coordinate space. Neither nested nor independent conflicting tracks are allowed. Contact/containment use bounding boxes, fixed_orientation compares the sampled angle of a in radians. These are simplified geometry proxies. A closed route repeats first node/waypoint at end with distinct intermediate nodes.
4. Model seasons with one light/center entity, the `planet_axis` asset, `fixed_angle`, `period`, `period_unit`, and sweep. `orbit_elapsed` quantity evidence uses model index and field `period` to compare elapsed time to sweep. Fixed-axis planet art deliberately does not claim to render illumination; show light direction separately and review the physical explanation. Other orbit models retain the light-facing sphere.
5. Run local voice and words. Cardinal grouping supports 0–99, including compound words, not arbitrary units/decimals. Normalized alignment marks a matched observed span; individual component word boundaries within a span remain estimates. Review audio alignment against actual playback.
6. Run preview and motion reports. Inspect actual action crops and topmost paint probe warnings; thin outlines may miss probes, so they require review not automatic creative failure. Make each visual understandable with audio muted.
7. Before thumbnail generation run `python scripts/thumbnail_history.py PROJECTS_ROOT PROJECT`. Scan past projects' packaging sources, then inspect scope/completeness. Missing or invalid files fail. Cross-archive completeness is a human responsibility; scan a combined library. Exact and near matches fail; create distinct, relevant compositions. Perceptual hashes can miss crops or flag coincidentally similar art.
8. Render full `DRAFT_animatic.mp4` with aligned captions. Existing independent review fields remain required. V2.3.3 adds `creative_scores` (appeal ≥7.5, script_alignment ≥8.5, recognizability ≥7.5, continuity ≥7.5), `thumbnail_hashes` mapping variant_1 through variant_3 to exact PNG SHA-256, and `critical_defects: []`. Human score only; never fabricate. Independently verify thumbnails communicate actual script topic.
9. Run full regression including real browser/FFmpeg on both aspects. Use new unrelated topics and at least one real 5–12-minute longform. Do not confuse smoke clips with that acceptance pilot. Verify actual clause alignment and play through entire draft. No approval file until real independent review.
10. Preserve prior projects, branch and main. No automatic posting. Stop after three ineffective correction attempts; improve reusable capabilities, not pilot-specific content.

## Known limits

The tests establish contract mechanics, not universal concept comprehension or artistic quality. Article candidates, shape counts, hit sampling and fingerprints are heuristics; quantitative scientific accuracy beyond implemented models and the human creative standard remain independently reviewed. Longform render, trusted TTS model verification and human creative validation must run in a suitable environment before release.
