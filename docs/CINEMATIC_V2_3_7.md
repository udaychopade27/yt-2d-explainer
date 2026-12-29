# Cinematic V2.3.7 — reusable action-first candidate

Entry point: .agents/skills/yt-2d-explainer-v237/SKILL.md. render_profile: cinematic_v2, visual_standard: flat_v2_3_7. V2.3.6 remains compatible. No paid services; no publication or main merge. Technical tests are not creative acceptance.

## Implementation and verification matrix

| Phase | Reusable change | Verification |
|---|---|---|
| 1 | Script-locked action intent and source locator cross-check | stale/claim/lexical mismatch negatives |
| 2 | Action families, explicit incompatible behavior rejection, directional deformation | incorrect family and inverse deformation negatives |
| 3 | Spoken or fixed event timing, long hold rationale, measured anchor relations; preserve existing causal/tether/model checks | timing, hold, anchor and camera-neutral evidence tests |
| 4 | Responsive native support art avoiding square-viewBox letterbox; inherit richer catalog and caption/geometry checks | portrait/landscape aspect test |
| 5 | Walk needs leg movement and actual world travel; actor grounding decision, actual grounded check, head occlusion evidence | render and independent character review required |
| 6 | Concrete before/after and shot purpose, inherit narrative first frame and payoff | contract and review tests |
| 7 | Geometry + action signature and repeated 2–8 shot cycles | synthetic cycle/duplicate negatives |
| 8 | Single explicit authored spec compiler; deterministic, no auto-invented decisions | deterministic compile and incomplete spec rejection |
| 9 | Evidence hashes, independent source verification, additional creative scores and actual listening; incomplete thumbnail archive diagnostic | negative archive, review and existing media QA tests |
| 10 | Existing Linux unit and full browser CI; independent Windows validation | regression and real browser tests; creative benchmark pending |

## Authoring without multiple separate hand-edited files

Run python .agents/skills/yt-2d-explainer/scripts/authoring_v237.py SPEC.json --out NEW_DIRECTORY. The directory must not exist. Without --out, validate only. The compiler outputs flat_assignments.json (for normal materializer) and episode.json, never approvals. It compiles existing contracts rather than generating arbitrary decisions; keep the source spec in project records. SPEC.json exactly contains episode (locked narration-only episode), semantic_author, direction (V234 direction), story (V236 narrative story), beats (map ID to row). Each row: semantic (V232 semantic plan), creative (V233 creative plan), editorial (V234 shot), visual_story (V235), narrative (V236 shot), intent (below), scene (graph/layers/behaviors). Existing documentation describes each prior contract. Compiler computes script and episode hashes. flat_v2.py also accepts regular complete assignments with action_intent: {script_sha256, beats}. No creative information is inferred from artwork.

Each beat intent has exactly clauses, claims, grounding, shot_purpose. Claims map actual claim IDs to source_url, locator (must match research), support (why the source supports the visual), limitations (including simplifications). Every clause row includes:
- family: transport, flow, rotation, compression, expansion, opening, closing, reveal, conceal, contact, acting, static, model. Must match actual semantic behavior. Context detector flags common explicit conflicting verbs. Literal incompatibilities fail; diagram/abstract exceptions need concrete independently reviewed context. This is not NLP verification.
- trigger: exact unique words in clause, must match graph event. before, after: concrete observable states, not generic stage numbering. representation: literal, diagram, abstract. context: explain nonliteral/negated candidate conflicts; otherwise empty.
- timing: null for static; for dynamic {mode: "spoken", tail: 0.25, reason: "Show the change across spoken action"} or fixed with tail 0 (uses event.seconds). Spoken follows actual aligned trigger end plus tail in seconds. Shared events must agree. More than 2.5s without action needs a specific narrative hold reason; do not pad with arbitrary motion. Preserve at least 120ms visible result. Never stretch narration.
- relationships: list of {a,b,anchor_a:[x,y],anchor_b:[x,y],kind:"contact" or "separation",when:"start"/"end"/"all",tolerance:0.01}. Real part IDs and local SVG anchor points. Measured at relevant samples in camera-neutral coordinates; tolerance fraction of shorter frame dimension. Contact/opening/closing require relationship evidence. Existing causal models and tethers continue to apply.
- grounding: map every actor layer ID to "grounded" (requires actual all-time ground check) or concrete reason for airborne/close-up/etc. Walk cannot use grounding exception. No character required for a mechanism.

New typed deform track uses parameters: {pivot:[x,y], factors:[sx,sy]} with positive factors .15–4. Animated SVG group must be independently tagged, reference stationary. Camera-neutral matrix and pivot checked. Illustrative compression/expansion must match chosen direction. Complex physics, articulated multi-object transfer, facial acting and arbitrary shape morphing may require additional reusable models; do not misrepresent unsupported mechanisms as solved.

Support art: use catalog category prop, asset native_support, native box. Art is computed for physical aspect. Ensure actual contact via existing ground check. Original topic-specific artwork is still necessary when catalog is inappropriate.

## Review and media

The existing 13 creative checks, score floors and full preview/animatic/final media gates remain mandatory. In creative_review.json add action_evidence keyed beat:clause with intent_correct, source_verified, visible_progression, context_verified (actual reviewer decisions), observation (specific before/during/after), evidence_hashes (actual event_III_JJ_0/1/2.png SHA-256 or geometry_III.json for static). Add creative_scores.storytelling, meaningful_animation, visual_comprehension >=8.5 and audio_listened true only after continuous playback. Existing review binds current MP4 and motion manifest. No automatic approval, no scores asserted by geometry. Native FFmpeg QA retains existing thresholds. Periodic repetition warnings must be individually resolved with observed chapter evidence, not waived. Legacy incomplete archives: thumbnail_history_v235.py --project PROJECT --out UNUSED --archive OLD.zip --diagnose emits gaps and nonzero exit; strict history collection remains unchanged. Recover missing source art from verified backups; never silently omit an archive.

## Independent Windows validation (after CI)

Pin exact pushed commit in detached worktree; hash tracked files and confirm main unchanged. Use trusted independent Kokoro hash manifest, preflight, RUN_RENDER_SMOKE=1, free tools. Frozen controls E1 differential, E2 wallet, E3 shipping: reuse exact prior locked audio/scripts, preserve original artifacts. Three undisclosed holdouts across new mechanism, narrative character and technology/biology; include long-form among controls/holdouts. New agent sees only skill and topic/duration, no manually prepared creative scenes or prompt tricks. Assess actual MP4 full playback (mark NOT TESTED if unavailable), clause-to-action mapping, physical cause/effect, absence of generic translation, meaningful progression, contact, distinct shots, mobile thumbnails, cost, time and artifact hashes. Compare with V236 matched controls and report genuine changes. No critical/high unresolved defects, all QA and CR checks pass (only justified N/A), no unverified timing, no unexplained freezes, scores above existing floors. If not met, conditional/no-go, not automatic launch. Use same reviewer rubric and blind order where possible. No modifications or merges in validation.
