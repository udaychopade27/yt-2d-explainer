# Cinematic V2.3.2: reusable script-first and rendered-action standard

**Opt-in code profile / default authoring recommendation:** cinematic_v2 + flat_v2_3_2. Existing V2.1–V2.3.1 and legacy projects remain supported. No paid provider calls; use original SVG, browser and FFmpeg, local Kokoro and Whisper, local licensed fonts. No upload or approval automation.

## Ten phases and acceptance gates

| Phase | Reusable implementation | Acceptance / tests |
|---|---|---|
| 1 | Permanent skill instructions and versioned profile | Existing suite stays green; old episode unchanged; use new profile explicitly |
| 2 | Independent script-first plan | Exact script/claim digest; clauses partition narration; separate actor/reference; number candidates covered. Reject missing/stale plans |
| 3 | Storyboard purpose, new information and continuity | Every shot declares purpose and result; identical foreground/behavior requires a rationale; reviewer evaluates reuse |
| 4 | Original native composition and tagged component catalog | Catalog adds vessels, particles, packets, nodes and pendulum; no raster dependency; each essential entity bound to actual painted tagged geometry |
| 5 | Typed animation behavior | Translation/settling, route, rotation/oscillation, scale, reveal, existing typed mechanism models. Reject whole-container movement for internal action |
| 6 | Physical interaction and layout | Existing anchored models and assembly checks, camera-neutral internal movement, clipped parts blocked; human checks physical fidelity |
| 7 | Word-event timing and numeric evidence | Exact matched phrase windows, visible result hold (120 ms), numerical requirement bound to model/check/behavior or explicit reviewed omission |
| 8 | Actual browser evidence and independent review | Dense samples per track; geometry verifies relative displacement, waypoint visits and oscillation; exact full animatic and reviewer notes per clause; no fake approvals |
| 9 | Distinct native art and mobile thumbnails | Three concepts/layouts, existing crop/text/mobile checks, exact 65% art proof for this profile, source hash reuse rejected when history is supplied |
| 10 | Regression and cost control | Content-addressed local JPEG segment cache, verified hashes, previous modes intact; bounded correction check; CI unit + browser smoke; creative pilots remain mandatory |

## Authoring workflow

Run `growth_v2.py PROJECT --semantic-brief` on the locked canonical source (or unedited script draft). If editor rewrites draft narration, compute the locked digest from editor-assigned final text, not draft text. `flat_v2.py --catalog` lists original components. Author separate semantic plan before assigning visuals; use `flat_v2.py --episode ... --assignments ... --out NEW_EPISODE.json` or `growth_v2.py PROJECT --materialize-draft ASSIGNMENTS.json` in an isolated project.

Assignments add `semantic_author` and `semantic_plan`: object with `script_sha256` = digest of ordered triples (beat ID, text, claim IDs), and `beats` mapping beat ID to the following contract. Use the repository's episode_schema.digest (sorted JSON, UTF-8, default separators). A scene must not generate its own semantic plan from its existing layers.

Per-beat plan:
- narration_sha256 = digest(final text), claim_ids exactly as locked, entities = ID-to-description map;
- clauses = ordered complete narration spans with id, phrase (exact words), entities (IDs), behavior, subject, reference (null for static), initial, result. Split narration into as many meaningful clauses as needed.
- quantities = list of phrase, numeric value, unit, explanation. Explicit number candidates must be covered; independently review implicit values and units.
- purpose = setup/mechanism/comparison/application/transition/payoff/recap; new_information, continuity, reuse_reason (empty if original composition).
- Non-factual hook/transition/CTA only may omit claim IDs with an editorial_exception. This is not a safety or fact-check bypass.

Scene spec additionally supplies:
- entity_parts: semantic entity ID to distinct layerID:partID. Each must be in visual_contract assemblies; tag SVG using data-visual-part.
- behaviors: each dynamic clause gets one track with clause, event, kind, subject, reference, parameters. The event references the acting layer and quotes a unique phrase in that clause; no unused events. Non-model tracks animate a tagged SVG group, not its outer layer. Reference stays still. Use independent groups rather than nested animated targets.
- quantity_evidence: ordered list matching quantities: kind=model/geometry/behavior, index, field, reason (explanation). A documented omission uses kind=review, index=null, field=null, reason; still needs human review.
- Existing graph, visual_contract, captions, research, packaging and native layout rules remain active.

| Behavior | Parameters (SVG user units unless stated) |
|---|---|
| translate / settle | dx, dy, min_fraction of short screen side; settle must descend |
| route | waypoints offsets starting [0,0], nodes as layerID:partID for actual visits, tolerance fraction of short side |
| rotate | pivot [x,y], degrees |
| oscillate | pivot, degrees amplitude, cycles integer 1–8 |
| scale | pivot, factor |
| reveal | from=0, to=1 |
| model | index of graph model, channel=distance/x/y/angle, min_fraction |

Use `render_2d.py PROJECT --v2 --preview-only`, then full `--animatic` (not only opening). Each dynamic action has dense camera-neutral geometry samples; existing caption/motion checks are also evaluated. These are finite sampled proxies, not proof of factual or artistic quality. Actual occlusion, semantic meaning, natural pacing, long-form pacing, sound and visual appeal require playback.

## Independent human review & correction

Retain previous visual_review.json gate and author a separate growth_v2/creative_review.json only after full playback:
- episode_sha256, animatic_sha256, motion_manifest_sha256
- reviewer (not semantic_author), full_playback=true, thumbnail_concepts_distinct=true, quantities_reviewed=true
- clauses map keyed beatID:clauseID, each with entities/action/result/factual/appealing=true, notes describing visible evidence, progress normalized to beat (dynamic timestamp within action window)
- warnings map from every exact distinct warning to substantive resolution.
No human record is generated by tooling. Failure blocks production audit. Review records bind the exact current input manifest.

For correction, use `growth_v2.py PROJECT --check-correction REVISED_EPISODE.json --attempt 1` (1..3). Keep old files, archive each attempt/readout; the guard verifies unchanged script, episode metadata and semantic hashes and reports changed scenes. This is an explicit editor-controlled retry limit, not autonomous AI optimization or an append-only attempt database. Never generate approvals or weaken tests to get a pass.

Frame cache is stored in isolated project's renders/.v232_frame_cache; fingerprints include beat, assets, inputs, renderer, browser version, timing, dimensions and FPS. Validated completed segments replay; partial or corrupt segments rebuild. Final output re-encodes audio and captions. Delete this cache if desired; no paid services needed.

## Local acceptance matrix before release

Run runtime preflight with model hashes and browser launch, then RUN_RENDER_SMOKE=1 full suite. Author four **unseen** independent topics across physical, abstract process, natural science and everyday problem domains; include both aspects and a complete 5–12 minute longform. No pilot-specific production code or hard-coded topic dispatch. No silent fallbacks. Retain full video, script, scene plan, manifests, 3 mobile thumbnails, review notes, costs, runtime, and unresolved blockers. Verify actual playback for every clause, not simply motion-grid similarity. Require author-independent human approval and zero blockers. No merge to main.

### Implementation verification (current environment)

- Python compileall and regression discovery: 87 tests, 80 passed, 7 explicitly skipped (browser smoke tests not enabled), no failures.
- `git diff --check`: passed.
- The local Chromium launcher points to a missing browser binary; real-browser smoke and local model-backed video validation are pending. CI is configured to install Playwright Chromium and run the entire suite with RUN_RENDER_SMOKE=1.
- No new production pilot, review record, model download, paid call, or main branch merge was performed. Do not interpret unit tests as proof of video quality. The four fresh-topic pilots, longform and human creative acceptance are still required.
