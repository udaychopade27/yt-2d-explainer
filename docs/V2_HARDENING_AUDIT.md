# Growth V2 second-pass source audit and hardening

Baseline feature commit: 49fa39b120c8ce1484eaefdccad169433dc6715a; main: 3c9482f92f7cd015da07d1c809130e3803cbf9e0. Previous Regression run 50970425039 completed successfully. Source tree verified against GitHub. This is a fresh review by the implementation assistant, not a third-party certification. Scope: V2 modules and their shared V1 rendering, voice, research and analytics interfaces; no real channel data or Windows installation was accessed.

| ID | Severity | Baseline finding | Correction or remaining risk |
|---|---|---|---|
| H01 | High | Editorial checks accepted fake WAV and PNG bytes in integrated fixture; did not inspect media | audio stream, duration, line and word bounds, actual PNG checks; synthetic positive test uses valid WAV/PNG |
| H02 | High | Compliance record bound only to episode, not mutable research/packaging/publish inputs | Manifest hashes all reviewed inputs and renderer; changing inputs blocks |
| H03 | High | Thumbnail exports checked existence only | Bind package, font, input and output hashes and PNG shape |
| H04 | High | Caption timings could be missing/stale, final path could skip captions | Check exact word text/order/timing; V2 requires captions and 24 FPS |
| H05 | High | Final media did not validate actual FPS or codecs or expected duration | FFprobe validation and synthetic runtime test |
| H06 | High | V2 could render from a newly regenerated unreviewed preview | V2 final consumes prior reviewed preview without regeneration; recheck input manifest before atomic replace |
| H07 | High | Publish notes used legacy metadata, not V2 package | V2 publish notes use approved source records, variants, series and chapters |
| H08 | High | Ambient and SFX rights not required; missing asset silently omitted | Project-relative V2 assets, rights records for declared sounds, failure on missing |
| H09 | High | V1 script generator manufactured fallback verified references | Removed fallback; remaining static story banks are drafts only |
| H10 | High | Legacy analytics averaged missing metrics as zero and allowed rule promotion on three records | Unknown values remain null; no automatic rule promotion |
| H11 | Medium | Title similarity alone not enough to measure content reuse | Compare transcript and opening shingles against explicit channel history; heuristic only |
| H12 | Medium | Scene retention data absent | Map actual measured points to timed beats, segment by video/source/window; no causality claims |
| H13 | Medium | No live data collection for topic candidates | Opt-in bounded read-only Data API adapter; mocked contract tests, live credential validation pending |
| H14 | Medium | No topic-specific V2 story generator | Reviewed-claim outline, question/payoff, scene intent and estimated budget; human original narration/illustration still required |
| H15 | Medium | Voice sentence split could reuse a pause and create overlapping line timing | Monotonic exclusive boundary helper and test |
| H16 | Medium | Model acceptance size-only; download reused fixed partial path | Optional trusted SHA-256, offline flag, temporary download; authoritative hashes and live inference pending |
| H17 | Medium | Unicode marks dropped, word aligner could run beyond audio | Preserve Unicode combining marks, bound alignment, require actual words for custom audio; real Whisper test pending |
| H18 | Medium | Canonical adapter discarded voice settings; V2 could overwrite legacy project | Preserve common settings, opt-in isolated new sibling project |
| H19 | Medium | A final playback review was not tied to an MP4 | Render manifest and final review checks; requires human playback |
| H20 | Medium | Browser XML validation and HTML insertion differed | Parse SVG as XML in browser and import SVG root; actual browser CI pending |
| H21 | Medium | Caption FFmpeg filter path parsing and ASS override injection risk | Fixed caption filename in working directory, escape control chars; production Windows verification pending |
| H22 | Medium | Previous CI compile/unit only | Add FFmpeg media smoke and standalone real browser smoke for two aspect ratios; new remote CI pending |
| H23 | Medium | Full dependency lock and production environment unverified | Direct CI pins; full transitive model/runtime lock remains pending |
| H24 | Low | JSON schema profile aspect/duration not aligned with Python | Add conditional format constraints |
| H25 | Medium | A claimed narrative question did not need to occur in opening | Require actual question and payoff in corresponding narration; explicit CTA labeling |

## Verification and release decision

Local Python compile and unit/contract tests pass; FFmpeg synthesized MP4 checks correct profile and rejects wrong dimensions. Browser test intentionally opt-in because local Chromium executable is unavailable. Browser job must pass remotely or on the user's machine before production release. No live API tests, no actual long-form/Short rendering with production assets, no verified source claim review, no policy approval, no monetization guarantee. Transitive lock, full ASR/TTS and Windows compatibility, substantive original script generation and visual review remain open. Do not merge until these checks are completed and the owner explicitly approves.

Rollback: original main is untouched. The owner can finish current local tests on feature baseline 49fa39b; use a separate worktree or test directory to migrate to the hardened head, never overwrite existing production project. To undo a feature change, revert its commit after review rather than force-pushing or deleting local work.
