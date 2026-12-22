# Cinematic V2.1 — original flat 2D, offline-first

Baseline remote cf7d0a44f7ced63fa987191855a2ec3e0e38d117. Keep existing legacy and cinematic project modes. For new productions use `render_profile: cinematic_v2` plus `visual_standard: flat_v2_1`. No new dependency or paid API; actual artwork selection, scripting, fact verification, and final human review remain mandatory. The library is a starter set, not a complete animated cartoon generator.

## Phases and verification
| Phase | Implementation | Verification |
|---|---|---|
| 1 | Skill and original style guide | Read workflow and review prompt |
| 2 | svg_factory and asset_library; native vector catalog | all assets both aspects |
| 3 | Character poses, expressions, five articulated parts | rig validation and browser smoke |
| 4 | Original water/smoke/flame/wind artwork and keyframe presets | scene validation and actual frame changes |
| 5 | Author-controlled composition and local scene materialization | preserve text/claims, exact mapping |
| 6 | CSS fit/position, protected source region validation | landscape-to-portrait crop fixtures |
| 7 | Structural warnings for repeated framing, static primary subject and caption zone | warning fixtures plus existing motion gates |
| 8 | Larger captions and thicker outline, thumbnail focal/protected region controls | ASS and thumbnail tests, captioned smoke |
| 9 | Read-only optional artwork queue, no paid provider calls | missing/available and reject paid flags |
| 10 | Legacy/cinematic and new flat browser smoke | GitHub unit + render-smoke; real creative pilot on Windows remains pending |

## Authoring workflow
Use the existing isolated worktree/project workflow in CINEMATIC_V2.md. Read references/visual-style.md. Keep original narration, claim references and approval artifacts separate. Run these commands with the existing virtualenv Python (paths shown relative to repository):
- `python .agents/skills/yt-2d-explainer/scripts/flat_v2.py --catalog`
- Create `flat_assignments.json` with episode_sha256 (canonical digest, not raw file SHA; use episode_schema.digest/load), beats mapping by id and one authored scene spec per beat. Every beat must have a meaningful subject and actual visual action. Example below.
- `python .../flat_v2.py --episode PROJECT/growth_v2/episode.json --assignments PROJECT/growth_v2/flat_assignments.json --out PROJECT/growth_v2/flat_episode.json`
- Read generated episode; explicitly promote it to episode.json only in the isolated project after backing up the previous file. It preserves the narration, claim mappings, metadata and open loops; it does not approve them.
- Optional artwork queue: `python .../flat_v2.py --requests PROJECT/requests.json --project PROJECT`. Input list e.g. [{"path":"assets/optional.png","paid_allowed":false}]. Rerun when files are available. No provider integration or automated retries: the agent may use existing included tools manually, or create local vector art instead. A missing required file still blocks rendering. The report counts this command's provider calls, not all activity outside it.
- Use existing --asset-inventory, --preview-only, --animatic --opening-preview, and --animatic workflows. New visual standard requires native vector background aspect; raster cover that crops >10% requires a protected_box source rectangle contained in the visible crop. Fit contain is permitted with intentional background fill; review blank regions. focal_point [0..1,0..1] is CSS object-position. Protected boxes are author declarations, not automatic subject detection; camera motion and caption overlap must still be checked in the actual draft.
- Create three distinct thumbnail compositions as scene specs in 16:9. Use `python .../flat_v2.py --art-spec PROJECT/thumb_A.json --project PROJECT --out PROJECT/assets/thumb_A.png` (actual local browser rasterization, no paid API); repeat with distinct artwork. Split layouts need two distinct source images. Then use packaging.json and existing --thumbnails with licensed local font. Optional protected_boxes (one normalized source rectangle per image) and focal_points protect art from cropping. Inspect mobile previews, avoid clickbait, and review actual title/thumbnail promise. No predicted CTR.
- Existing visual_review and compliance approval remain mandatory; resolve all warnings. The checks flag repeated identical backgrounds/framing across 3+ shots and missing independent primary-subject action, but do not prove artistic or semantic quality. Static shots can be justified manually. Larger caption style uses 82px portrait / 64px landscape ASS at full resolution, stronger outline and shorter phrases; inspect actual mobile draft. Only after human approval and qualified safety review render production. No automatic publish or merge.

## Example authored scene spec (neutral workshop fixture)
```json
{
  "subject":"Workshop presenter and lever",
  "environment":"Workshop",
  "action":"Presenter gestures toward the lever",
  "visual_intent":"Illustrate a lever moving around its support",
  "continuity":"Same presenter and workshop",
  "shot":"mechanism","transition":"cut",
  "camera":[{"t":0},{"t":1}],
  "layers":[
    {"id":"room","category":"environment","asset":"workshop","role":"background","box":[0,0,100,100]},
    {"id":"presenter","category":"character","asset":"person","role":"subject","box":[8,16,38,48],"rig":"reach","motion":"approach","options":{"expression":"concerned","pose":"reach"}},
    {"id":"lever","category":"prop","asset":"lever","role":"subject","box":[47,25,50,45],"motion":"rotate","pivot":[50,71]}
  ]
}
```
This is a technical composition fixture, not a verified physics animation or finished creative episode. Author pivot/relative motion to match the actual subject. Available assets: room/coast/workshop, person (neutral/concerned/surprised; three outfits; stand/reach/walk poses), door/window/lever/wheel/boat/tree, smoke/flame/water/wind. Motion presets still/enter/approach/reveal/rotate/rise/flicker/flow/sway; custom keyframes override them. Rigs idle/walk/reach/react animate five known groups. Original inline SVG with existing safe allowlist can be authored for anything outside the starter catalog. Avoid using the same assets and arrangements in every episode.

## Release and rollback
Retain all test results, report actual cash cost, time and artwork provenance. No additional paid subscriptions required by code; included provider quota, hardware and time still apply. Do not switch main or publish. Roll back the new commits or use baseline worktree; old previews must be regenerated after renderer/hash changes. No automatic rigging of arbitrary illustrations, physics simulation, semantic scene generation, or guaranteed retention/CTR. Local hands-on pilot and visual acceptance still required.
