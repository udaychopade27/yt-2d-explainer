# Growth V2 — trial workflow

This is an opt-in feature branch, not production release approval. The new modules validate supplied observations and human reviews; they cannot verify scientific truth, predict CTR, determine monetization eligibility, or upload videos. The legacy generator emits *draft* research, including known topic-bank candidates, not approved advice.

Run from repository root; substitute the directory of your local episode for PROJECT:

```sh
python .agents/skills/yt-2d-explainer/scripts/growth_v2.py PROJECT --adapt --topic "Your topic" --format short --seconds 45 --dry-run
python .agents/skills/yt-2d-explainer/scripts/growth_v2.py PROJECT --adapt --topic "Your topic" --format short --seconds 45
```

This creates PROJECT/growth_v2/episode.json without editing beats.json. Formats: short (40–60s, vertical), longform (300–720s, horizontal), deep_dive (720–1080s, horizontal). Review beat text, visual assets and claim IDs; the adapter deliberately does not approve anything.

Input files under PROJECT/growth_v2:

- research.json: topic and claims array; per claim supply id, statement, source HTTPS url, locator, caveats, reviewer, reviewed_on (ISO date), status approved, safety_critical boolean, qualified_reviewer for safety-critical claims. Each beat must map claims. Review actual underlying sources externally; the validator checks records only.
- packaging.json: exactly three objects with title, thumbnail_text, concept, promise, layout (split/single/diagram), images (two local images for split, otherwise one). Run growth_v2.py PROJECT --thumbnails --font PATH_TO_LICENSED_TTF to create three 1280x720 PNGs. Review at mobile size and record real Studio experiment outcomes, not predicted CTR.
- episode.json: add open_loops objects with question, payoff (verbatim text in the payoff beat), open_beat and payoff_beat IDs. Set role=cta for optional value-based CTA after opening.
- publish.json: series, viewer_benefit, next_episode, description, related_video_id for short (actual 11-character ID); optional chapters with seconds and label.
- compliance.json: episode_sha256 from validation output, reviewer, original_contribution, advertiser_review, synthetic_disclosure, safety_review, decision approved, reviewed_on, assets list (path, rights_basis, source, license, sha256), cost (currency, production_minutes, cash_spent). Verify rights to every visual, narration, music, font and sound; current automatic asset coverage is limited.
- preview_approval.json: after inspecting the V2 contact sheet, copy key and grid_sha256 from the corresponding renders/beats_16x9 or beats_9x16/preview_manifest.json, add reviewer and approved true. Do not approve an unseen or failed render.

Render with render_2d.py PROJECT --v2 --sync-script, then existing voice.py/words.py, then render_2d.py PROJECT --v2 --preview-only. Run growth_v2.py PROJECT --audit --dry-run; any missing or stale review blocks. Once all editorial checks pass, render_2d.py PROJECT --v2. Watch full MP4, verify captions, facts, rights and disclosures before manually publishing. The editorial gate is not final release approval.

Topic ranking: growth_v2.py PROJECT --topics FILE.json; provide candidates array, each with topic and evidence mapping fit, demand, opportunity, packaging, evergreen, feasibility to objects with score (0–100), source HTTPS URL, rationale, observed_on. Optional previous array has topic and video_id. Unobserved scores stay null.

Analytics: growth_v2.py PROJECT --analytics FILE.csv. Normalize Studio exports to video_id,format,traffic_source,window_days (7/28),views,impressions,ctr_pct,first_30s_retention,apv_pct,subscribers_gained,revenue. Blank fields stay unknown; use identical units/currency within a dataset. Compare equivalent segments, not Shorts to longform. No rule is automatically applied.

Official policy references for manual review:
- https://support.google.com/youtube/answer/1311392
- https://support.google.com/youtube/answer/14328491
- https://support.google.com/youtube/answer/6162278

Rollback: main remains unchanged; switch to main and use the original workflow. V2 episode inputs stay separate; back up legacy script.json/data before running V2 sync or narration on a real project. Revert individual branch commits (no force push) if necessary. Do not merge until production playback, real research review, test results and channel-specific inputs are accepted.

## Verification scope

Local Python unit tests and compile checks run against each phase; no real channel records, subscriptions, revenues, qualified reviews, model cache or Windows D: assets accessed. Playwright's managed browser is absent; system Chromium wrapper fails because its binary is absent. Full MP4, AV timing, visual/caption/thumbnail review and Windows production workflow therefore remain pending. Some original V1 scoring, story generation and quality gate heuristics remain legacy; use V2 explicitly. Dependency locking pending a reproducible full dependency installation. The V2 gates are an initial implementation, not completion of every audit acceptance criterion.

## Hardening update — migrate existing test inputs

The original feature snapshot `49fa39b` remains available for in-progress local tests. The strengthened workflow intentionally invalidates old approvals; do not copy or fabricate approvals to pass gates.

1. Use `growth_v2.py PROJECT --prepare-isolated NEW_SIBLING` to copy the canonical episode and referenced local media and research/packaging/publish/history records into a new directory. No approvals, audio outputs or previews are copied. Run subsequent commands on the new directory. Keep V1 and V2 projects separate.
2. Optional research-backed outline: `growth_v2.py PROJECT --outline --format short --seconds 45 --question "Your actual question?" --payoff-claim CLAIM_ID --dry-run`. It plans scenes using existing approved claims; write original narration/visuals yourself. The outline never invents factual claims or qualifies as a ready-to-render episode. For nonfactual hook, transition, or CTA beats, record `editorial_exception` explaining why no claim IDs apply; substantive facts still need mapping.
3. Optional live public discovery: set `YOUTUBE_DATA_API_KEY` in the shell, then run `growth_v2.py PROJECT --discover "your topic" --region IN --language en --limit 25`. This makes at most two read-only API calls and prints observed results; it does not infer search volume or CTR. No API credentials are saved by the script. Refresh observations rather than treating them as permanent. Official reference: https://developers.google.com/youtube/data/reference/rest/v3/search/list and https://developers.google.com/youtube/data/reference/rest/v3/videos/list.
4. In the canonical episode, each curiosity question and payoff must appear verbatim (case-insensitive) in their specified beats; label subscriber requests as CTA. For V2 ambient and SFX, copy licensed files into the isolated project and use project-relative paths. Sync the script; generate narration and words. `voice.py --offline --model-hashes PATH.json` optionally uses separately sourced trusted SHA-256 checksums for both model files. Do not generate checksum claims from an untrusted download.
5. Place a licensed TTF inside the project (e.g. assets/font.ttf). Run `growth_v2.py PROJECT --thumbnails --font PROJECT/assets/font.ttf`. It writes a hash manifest. Changing package inputs invalidates the export. Check all three images manually at mobile size.
6. Provide `growth_v2/history.json` with reviewer, scope and videos array (video_id, transcript, opening). For a genuinely empty channel supply empty_reason. The comparison is a heuristic, not proof of originality. Inspect flagged overlap and revise content; don't delete history to pass.
7. Render a preview as before, then inspect and record the preview approval. Run `growth_v2.py PROJECT --review-manifest` and put the printed input_manifest_sha256 into compliance.json after reviewing all the inputs. Include asset rights entries for all illustrations, thumbnail sources, thumbnail font, narration WAV and all declared ambient/SFX. This binds the record to episode, current research, history, publishing data, reviewed preview, audio and rendered thumbnails. Run the audit again. Any changed input requires renewed review.
8. Run `render_2d.py PROJECT --v2`. V2 requires 24 FPS and captions; narration duration must fit the selected profile. Final output is probed for both streams, dimensions, codecs, FPS and stream durations. The renderer writes growth_v2/render_manifest.json and a manual V2 publish_notes.md using the actual package.
9. After watching the entire video, record `growth_v2/final_review.json`: approved (true only after review), reviewer, reviewed_on ISO date, input_manifest_sha256 and video_sha256 from render_manifest.json, playback, captions, facts, rights, disclosures (all boolean true only if verified). Run `growth_v2.py PROJECT --final-review PATH_TO_FINAL_MP4`. This is a recorded human review, not an upload or platform approval.
10. Scene analytics: `growth_v2.py PROJECT --scene-retention POINTS.json`. File contains video_id, window_days (7/28), traffic_source and points array of position_pct/retention_pct; use data for this exact published edit. Missing samples remain unknown. Do not infer causation from retention changes.

CI now includes a browser/FFmpeg smoke job with pinned direct test dependencies. Full runtime model/environment dependency locking still requires successful installation and certification on the target Windows platform. No live API credential, real channel history, analytics export, or production media was available to the remote implementation environment.
