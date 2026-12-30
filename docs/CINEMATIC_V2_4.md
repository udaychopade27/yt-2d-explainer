# V2.3.10 stabilization + V2.4 opt-in creative director

The reusable product is the skill. V2.4 uses the existing cinematic_v2 / flat_v2_3_9 renderer with a hashed director_v24 episode contract. It is not a separate visual standard or renderer. Earlier profiles keep their validation paths. No external runtime, paid service, or renderer migration.

## Ten phases and gates
1. Freeze feature baseline and reproduce failures using small fixtures. Keep original projects/WAVs.
2. Bind character hand attachments to the real SVG hand center; reject moving attached props as stationary references. Observe actual paint and attachment in both aspects.
3. Ground by planted foot, camera-neutral; classify edge-to-edge decorative native ground separately from narrated subjects. Never exempt subject support, visibility or contact.
4. Use declared route node centers in rendered geometry; support explicit coupled_rotation (driver, follower, event, signed ratio and pivot). Verify actual sampled angle and node position, not declaration alone.
5. Reject wrong V239 style at validator entry, retry same timed-out screenshot once, re-recognize missing exact words using the original local WAV slice and never mark guessed words verified. Group repeated issues without losing observations.
6. Adopt visual direction knowledge (see skill references); plan at least three distinct treatment modes, select based on clarity/feasibility and weighted rationale; shot plan must cover every locked beat.
7. Bind storyboard states, focal, part map and script hash to compiled episode; render cheap nominal storyboard, then check creative changes before real timing. Keep source and generated contracts separate.
8. Use provenance-keyed audio cache and existing renderer cache; evidence ZIP strictly below decimal 100 MB. Preserve source/WAV and hashes, no destructive cleanup. Fail if budget exceeded; choose review extracts rather than silently drop defects.
9. Run targeted positive/negative fixtures and compare three controlled short extracts (attachment/character, mechanics, route) with identical WAV/scripts, plus two unseen topic extracts. Check 13 creative checks and inspect actual frames. If failure, fix reusable cause before long render.
10. Full existing suite + CI; only after targeted creative review render one complete Short and one long-form holdout, then widen if necessary. Human continuous audio/video review mandatory before production; no invented approval, main merge or publishing.

## Commands
From checkout (PowerShell or bash, replace paths appropriately):
```
python .agents/skills/yt-2d-explainer/scripts/director_v24.py compile SPEC.json --analysis ANALYSIS.json --director DIRECTOR.json --out project/growth_v2
python .agents/skills/yt-2d-explainer/scripts/director_v24.py board project/growth_v2/episode.json --out project/director_board
python .agents/skills/yt-2d-explainer/scripts/fasttrack_v24.py audio project --trusted trusted-model-hashes.json --whisper-model /local/whisper/model
python .agents/skills/yt-2d-explainer/scripts/fasttrack_v24.py pack curated_review review.zip
python -m unittest discover -s tests -p test_v24.py -v
```
The audio helper is for new generated narration only, never overwrite a frozen control WAV. Follow V2.3.9 guide for preparation of script, lines, packaging, preview/render and validation. Board uses nominal event timing and is not proof of word sync. For previews use normal --preview-only, and --beat for a cached specific beat; --animatic --opening-preview is a short opening. Archive curated reports, grids, thumbnails and representative clips rather than duplicate raw frames or caches. An oversize archive is rejected, not split or hidden. Human reviews and controlled full video comparisons remain separate from fixture passes.
