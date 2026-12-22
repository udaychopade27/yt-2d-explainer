# Cinematic V2.3 — original offline visual direction
Use `render_profile: cinematic_v2` and `visual_standard: flat_v2_3` only in new or isolated projects. No migration of approvals, no paid APIs, no auto-publish. V2.2 and earlier remain supported. Start with the existing research, safety, rights and retention checks. Follow CINEMATIC_V2_2.md for the materialization and render commands, with the V2.3 standard selected in assignments.

## Authoring checklist
1. Read the final script and verified evidence. List each entity, action, comparison, quantity and result independently before choosing art. For each action describe what visibly changes; for a static shot document why. Align visual viewpoint, scale and units with the claim; label illustrative/non-scale views. Do not use an asset whose meaning merely matches a keyword.
2. Design an original style board: coherent palette, expressive silhouettes, contrast and layered environments. Use purpose-built art for unfamiliar objects; author complete scene assemblies, not disconnected icons. A character and objects must stand on declared surfaces; use ground/hand/load relations with art-specific anchors. A single layer may contain purpose-built components. For complex articulated interactions, author segmented SVG and keyframes; the rig is not inverse kinematics. Keep identity across shots and arrange subjects natively in each aspect.
3. Each scene has the existing graph plus `intent`: exact narration digest (episode_schema.digest(beat["text"])), matching claim_ids, entity/action/parameter/contact bindings, distinct asset pairs and review notes. The brief appears in draft/storyboard commands. Example fields for a hypothetical turn (replace phrases with actual unique words):
```json
{
  "narration_sha256": "<digest>",
  "claim_ids": ["C-01"],
  "entities": [
    {"phrase":"wheel", "layer":"wheel", "meaning":"drive wheel"}
  ],
  "actions": [
    {"phrase":"turns", "event":"turn", "layer":"wheel", "channel":"rotation", "delta_min":30, "direction":"increase"}
  ],
  "parameters": [],
  "contacts": [],
  "distinct": [],
  "review_notes":"Explain all claims, units, omitted visual details, viewpoint and result."
}
```
Use parameters `{"phrase":"four times","model_index":0,"field":"ratio","value":4}` for narrated quantities. Explicit numeric words zero–twelve and digits are checked against quoted values; conversions or other relationships require manual review. Each declared model value must equal the requirement. Contact entries have child, parent and kind; distinct is a list of two-layer-ID pairs. Every graph entity and event must be mapped. Observable delta tests compare beginning/end of the selected event (x/y percentages, degrees, scale, opacity). For an action returning to its start, split into beats or author a meaningful net state. This contract is author-supplied: reviewers must independently check completeness and factual meaning. No semantic inference or guarantees for arbitrary topics.

## New tools
- `prop/brass_weight` distinct from boulder; `prop/sprocket` option teeth 8..80; `prop/lit_sphere` left-half-lit reference sphere. Original SVGs can be authored without catalog constraints.
- `chain` model: driver, follower, ratio, driver_teeth, follower_teeth. Two fixed-center roots use generated sprocket assets with consistent pitch radii; same-direction proportional angle tracks in a shared event. The renderer draws an ideal closed tangent chain with animated links. This is not a real chain dynamics simulation. Include two wheels, frame, crank, rider and grounding for actual bicycle scenes.
- `orbit` model: center, body, light, radius (% of short stage side), start_angle, sweep (degrees). Body uses lit_sphere, rotation keyframes 0..sweep, no free translation. The evaluator places the body on the circular orbit and turns its lit hemisphere toward the light. Author a separate observer-view phase inset; this is not a full 3D eclipse/phase solver.
- Existing lever/pulley/gear/flow/attachment models retained. Use actual pivot relocation in a distinct shot or supported geometry; a fixed pivot demo must not claim it slides. Compound pulleys need complete authored routing/moving blocks and correct count of supporting segments. Require geometric and human review. Do not use direct gear models for bicycle chains.
- Event-specific before/during/after PNGs are saved with the motion manifest in addition to the ordinary 3-sample grid. For V2.3 all must match evidence at final gate. Existing 4Hz safety and caption checks still apply.

## Thumbnail and full draft
Create separate artwork for each promise (three unique concepts, protected boxes, focal regions). Split artwork should be composed for narrow panels; the existing crop gate rejects protected clipping. Art-spec supports native portrait or landscape art. Use an existing licensed local font and inspect 320x180 output; never distribute proprietary font files. Run the existing thumbnail workflow. Run both `--preview-only` and `--animatic` (without opening-preview) in each isolated native-format project. V2.3 review requires exact full animatic SHA-256, matching duration, and `beat_reviews` mapping every beat ID to `{"approved":true,"notes":"actual observed evidence"}`, alongside all previous visual-review fields. Human reviewers check audio, pronunciation, full playback, correctness, caption placement, and warning resolution. Do not create fake approvals.

## Phase verification matrix
| Phase | Implemented artifact | Verification |
|---|---|---|
| 1 | SKILL and storyboard/draft briefs | legacy tests and explicit author workflow |
| 2 | visual_intent contract | stale/missing bindings, observable action tests |
| 3 | numeric model agreement | 3:1 vs 4:1 rejection |
| 4 | connected chain and orbit | ratio, radius, lighting tests, prior contact tests |
| 5 | new local prop art, author style requirements | catalog tests; human creative review outstanding |
| 6 | event-specific evidence and rig timing | sample and browser smoke fixtures |
| 7 | native layouts, existing caption checks | both aspect tests |
| 8 | review gate, exact evidence | validation and existing release checks |
| 9 | native art option, prior crop/contrast gates, portable system font test | existing thumbnail tests |
| 10 | full suite, cross-topic synthetic fixtures | CI smoke plus actual local pilot review outstanding |

The tests do not establish creative quality or generalization to all future topics. Run full pilot animatics for the previous three topics and an unrelated, independently researched new topic, then manually inspect and sign off. Keep generated projects local. No automatic publication.
