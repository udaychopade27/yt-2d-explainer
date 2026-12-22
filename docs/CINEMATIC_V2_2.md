# Cinematic V2.2 — semantic visual storytelling / connected animation

## Scope and backward compatibility
New episodes should opt in to `render_profile: cinematic_v2`, `visual_standard: flat_v2_2`. V2.1, cinematic V2 and legacy remain supported; never silently upgrade an existing episode or approvals. All artwork, geometry, timing and validation run on the existing free local Python/Playwright/FFmpeg stack. No provider or subscription added. The authoring agent still supplies original topic-specific art and factual visual plans; this is a reusable scene graph, not a universal physics or AI semantic solver.

## Authoring workflow for any episode
1. Research and verify narration using existing Growth V2 evidence and safety gates. For each beat, identify the audience question, entity, action, observable result and whether the shot is establishing, close-up, comparison, mechanism or payoff. Avoid irrelevant decoration and changing locations without a reason. Keep the same character/object identity and scale when continuity matters.
2. Run `flat_v2.py --catalog`; select assets or author original SVGs. For V2.2 the environment and character presets use the editorial theme by default. Separate moving components (e.g. beam vs pivot, wheel vs load) into layers. Use coherent ground planes, no detached icons. Recompose vertical and landscape layouts independently. Create custom scene geometry for new subjects instead of forcing catalog assets into the episode. For a non-mechanical concept, use a diagram, comparison, or deliberately static explanatory shot with a written rationale.
3. Author `flat_assignments.json` containing `visual_standard: flat_v2_2`, canonical `episode_sha256` and exact beat-ID mapping. Use this command from the repo root (substitute paths):
   `python .agents/skills/yt-2d-explainer/scripts/flat_v2.py --episode PROJECT/growth_v2/episode.json --assignments PROJECT/growth_v2/flat_assignments.json --out PROJECT/growth_v2/connected_episode.json`
   Inspect it and promote only within a separate isolated project. The original text, claims, settings and metadata remain intact; re-record audio only if narration changes. Use `--sync-script`, voice.py, words.py and runtime preflight per existing instructions. Existing words without alignment metadata are treated as unverified, not as matched speech.
4. `--preview-only` creates normal preview/motion grids and a motion manifest with the connected report. Render `--animatic --opening-preview` and then full animatic after review. Required entity boxes must remain in frame and avoid the actual sampled caption raster. Adjust positions and author `caption_position: top` or `bottom` per beat. Manually inspect playback at normal speed and mobile size, including transitions and actions between samples; the automated report is conservative and can miss occlusion or semantic errors.
5. For thumbnails, design three original independent compositions for the title promise; provide `protected_boxes` per image as normalized source rectangles and optional focal points. A split panel has 640x720 aspect, so create panel-specific composition with all important content inside its visible crop rather than crop a crowded landscape shot. `--art-spec` can render local artwork; use V2.2 style for connected art, but standalone art has no spoken triggers. Use `growth_v2.py --thumbnails --font ...` and check all mobile versions. Text overlap with declared protected subject or subject clipping blocks V2.2. 
6. Review each beat against narration, event timing, factual meaning, actual object contacts and human-readable framing. In visual_review.json the existing approvals remain mandatory; V2.2 additionally requires explicit true `script_action_match`, `object_contact`, `mechanism_accuracy`, `captioned_playback`, `mobile_thumbnail_review`. Resolve every warning (including estimated alignment) in the written warning_resolution. No fabricated approval. Existing final playback, compliance, originality, research and release manifest gates still apply. No automatic publish.

## Graph contract
All points are percentages 0..100 **of the centered rendered SVG viewBox**, not stage coordinates. The evaluator accounts for the actual canvas aspect and SVG contain fit; pivots use this same coordinate space in V2.2. Author exact anchors on actual artwork. `entities` maps required subject layer IDs to meaningful descriptions. `events` specify unique exact spoken trigger phrase, action, result, driven layer IDs and duration seconds. Each driven layer's existing normalized keyframes run over its event window; hold first/last state outside it. One event per driven layer currently; use multiple keyframes for complex motion. Missing/ambiguous phrases and events exceeding the beat block. Timing uses script-aligned word timestamps, not audio semantic inference; interpolated or legacy metadata produces warnings. The target is within 0.3s after manual playback review, not a measured speech recognition guarantee.

Relations attach an SVG child anchor to a parent SVG anchor at each frame; optional rotation inheritance. Kinds attach, load, ground, hand express the intended contact. A child can have one parent, chains are permitted, cycles and independent child translation disallowed. For a hand contact use fixed hold pose or a custom static SVG with known hand point; this is not inverse kinematics or gait simulation. For grounded poses use static/idle feet. Parent-child positions track each other at render time. Source alpha/visual overlap/actual hand and ground accuracy must be reviewed. Connectors draw a moving rope, line or dashed flow path through declared anchors; a custom model can use these primitives for unrelated topics.

Models:
- lever: beam, load, effort, positive ratio. Required opposite-side attachments match geometric arm ratio; beam rotation about its declared fixed pivot. Attach beam to support if depicted. It does not calculate friction, weight or dynamics.
- pulley: driver, follower, signed ratio, common event with identical keyframe times, and a rope connecting the two. Enforces proportional vertical movement and sampled constant ideal polyline rope length. For compound pulley, explicitly author the full routing and moving block (repeated support segments) and review segment count; not an automatic pulley solver.
- gear: driver, follower, negative ratio, common event and identical keyframe times; proportional opposite rotation. Gear teeth mesh and physical size remain author-reviewed.
- flow / interaction / custom: description of intended behavior; uses generic attachment and connector primitives, not physics validation. A static explanation must specify static_reason. 

Example scene spec for an unrelated gear explanation (the beat contains the unique phrase “turns”; boxes are a landscape design and must be recomposed for portrait):
```json
{
  "subject": "Two gears", "environment": "Workshop",
  "action": "Driven gear turns in the opposite direction",
  "visual_intent": "Show coupled rotational movement",
  "continuity": "Same two gears", "shot": "mechanism",
  "transition": "cut", "camera": [{"t":0},{"t":1}],
  "caption_position": "bottom",
  "layers": [
    {"id":"bg","category":"environment","asset":"workshop","role":"background","box":[0,0,100,100]},
    {"id":"driver","category":"prop","asset":"gear","role":"subject","box":[20,20,26,45],"keyframes":[{"t":0},{"t":1,"rotation":60}]},
    {"id":"follower","category":"prop","asset":"gear","role":"subject","box":[48,20,30,52],"keyframes":[{"t":0},{"t":1,"rotation":-30}]}
  ],
  "graph": {
    "entities":{"driver":"Driving gear","follower":"Driven gear"},
    "events":[{"id":"turn","phrase":"turns","action":"Rotate driver","result":"Follower rotates oppositely","layers":["driver","follower"],"seconds":0.6}],
    "models":[{"kind":"gear","driver":"driver","follower":"follower","ratio":-0.5}]
  }
}
```
This is a transform fixture, not a validated gear-meshing illustration. Author the actual gear geometry, scale and labels based on verified research. Do not reuse the same background/scene in every topic.

## Phase-level verification
| Phase | Implementation | Verification |
|---|---|---|
| 1 | Prompt, semantic brief, graph contract | exact source mapping, required entities/action/phrase tests |
| 2 | Anchored scene graph | contact at multiple times in both aspects, cycle rejection |
| 3 | Connected mechanisms | lever, pulley length and ratio, gear, door interaction, flow tests |
| 4 | Editorial themes, separate beam/support/load, gear and shoreline | all catalog assets safe SVG in both aspects |
| 5 | Event timing and word provenance | unique phrase/timing/boundaries and estimated alignment tests |
| 6 | Native shot planning, composition signature | previous warning and motion regression; visual review |
| 7 | Evidence-bound structural and editorial gates | invalid scene rejection, preview hashes, human approvals |
| 8 | Actual sampled libass caption masks and top/bottom selection | overlap/reposition tests; 4 Hz samples, conservative layer bounds |
| 9 | Mandatory thumbnail protected regions, text overlap, mobile checks | source/crop/manifest tests; manual mobile review |
| 10 | Full old/new unit suite and real-browser cross-topic smoke | CI unit and render-smoke, then local creative validation |

## Rollback / limitations
Use previously validated remote commit 23e5330c045e22c7c6961d1aba5fa4fed807e13c in a separate worktree, or revert new feature commits without rewriting main. Prior preview hashes may change due to shared renderer and must be rebuilt/reviewed. Keep all original local artifacts. Do not merge/publish until owner approves. Automatic geometry checks cover declared supported relationships, not arbitrary real-world physics, artistic quality, semantic correctness, exact caption glyph collision at every frame or future CTR. Synthetic tests are not real creative validation: rerender the lever pilot plus a substantially different non-mechanical topic, compare narration and visual payoff, and report actual quality/cost. Model checksum verification and qualified safety-critical review remain required where applicable.
