# Cinematic V2.3.9 reusable visual evidence and creative authoring

New opt-in standard: `flat_v2_3_9`, render profile `cinematic_v2`. Earlier profiles remain supported. Use the portable skill entry point `.agents/skills/yt-2d-explainer-v239/SKILL.md`.

## Workflow
1. Research and lock script as before. Author a separate independent narration analysis before the visual specification. It must have the script digest, exact ordered narration partitions, entity identities, evidence expectation, and mapping to distinct semantic clauses.
2. Author each shot's storyboard (start/change/end, focal tagged part, camera reason, named feature geometry) in the existing source spec. Compare visual meaning, not a quota of behaviors.
3. Compile both inputs. See the **actual** repository paths [source](examples/v239-regression-spec.json), [analysis](examples/v239-independent-analysis.json). These are small synthetic regression examples, not a full video or approval.
   ```sh
   python .agents/skills/yt-2d-explainer/scripts/authoring_v239.py docs/examples/v239-regression-spec.json --analysis docs/examples/v239-independent-analysis.json --out /tmp/v239-example
   ```
4. Follow V2.3.8 project isolation, research, packaging, TTS, word alignment, preview and full captioned animatic workflow. The new draft verdict appears in renders/v239_validation.json and can be re-evaluated independently:
   ```sh
   python .agents/skills/yt-2d-explainer/scripts/validation_v239.py --project PROJECT --episode PROJECT/growth_v2/episode.json
   ```
5. A clean technical verdict is **not** creative readiness. Actual motion manifest blockers, connected blockers and media QA issues are failures. Missing or stale evidence is blocked. Warnings require individual observations tied to hashed preview frames. Human CR-11/12 and the existing production approval gates remain mandatory.
6. Review exact weighted score (weights and minimums inherited from V2.3.8) and distinct observations. Never manufacture review data. The review requires `weighted_score` and `warning_evidence` keyed by each exact warning, with observation/artifact/sha256 fields.

## Regression and release scope
- Both aspects, actual attachment paint and deterministic backward seeking; real hand anchor required for character props. Attachment SVG root overflow is enabled only for the attached V2.3.9 layer, not the full camera. Camera clipping and safe zones still apply.
- Independent ordered narration partition, separate source lock, mapped actual visual parts; no inference of nuanced causality from words alone.
- Comparison subjects must both be visible and exhibit meaningful angular/travel motion when narrated as moving.
- Added original multipart umbrella, battery cell and suspension strut. Reuse is permitted for semantically justified continuity, not automatic multi-beat cycling.
- Repetition diagnostics detect cycles spanning chapter boundaries. Media QA continues to block existing FFmpeg freezes rather than weakening thresholds. The draft gate binds the MP4 report to exact episode, narration, lines and words hashes and records sampled encoded subject-region evidence; freeze intervals map to affected event IDs.
- Existing tests and new focused fixtures run via CI; runtime preflight with independently trusted model hashes and human creative validation remain separate.
- Limitations: no general automatic semantic parsing, IK, prop handoff/release trajectory, automatic chapter-specific art synthesis or aesthetic scoring. No wholesale simplification of all historical source contracts. Actual encoded subject-region QA samples three frames per event and warns on little change; it does not prove semantic action or continuous visibility. These are not claimed as implemented.

## Independent validation
Compare four frozen controls (differential, wallet, shipping, umbrella) with identical narration and aspect, and four undisclosed topics spanning mechanisms, character stories, science and long-form. Run both aspect formats; preserve audio hashes and all old projects. Record per-beat blockers/warnings, script and event match, 13 creative checks, thumbnails, audio/FFmpeg metrics, runtime, file integrity and costs. Mark full playback NOT TESTED when absent. Do not publish or merge main.
