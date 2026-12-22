#!/usr/bin/env python3
"""
Survival Logic - Automated Retention Quality Gate & Analytics Feedback Loop.
Evaluates scripts against the 100-point weighted retention rubric (min 85/100)
AND 8 independent mandatory gates (high numerical score never overrides a gate failure).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional


PROHIBITED_OPENING_PHRASES = [
    "welcome back to",
    "hello everyone",
    "hey guys",
    "subscribe to our channel before",
    "in today's video we will",
    "let's start with a quick intro",
]

WEAK_TRANSITION_PHRASES = [
    "let's move to the next question",
    "here comes another challenge",
    "now let's see the next riddle",
    "moving on to number",
    "next question",
]

CLICHE_TWIST_PHRASES = [
    "but here's the twist",
    "here is the twist",
    "plot twist",
]

DIFFICULTY_RANK = {
    "easy": 1,
    "medium": 2,
    "hard": 3,
    "very_hard": 4,
    "extreme": 5,
}


class RetentionQualityGate:
    """Weighted 100-point retention auditor + 8 independent mandatory gates."""

    MIN_SCORE = 85

    def audit(self, script_data: Dict[str, Any]) -> Dict[str, Any]:
        fmt = script_data.get("format", "short")
        is_long = fmt in ("long", "longform", "16:9")

        lines = script_data.get("lines", [])
        riddles = script_data.get("riddle_sequence", [])
        bridges = script_data.get("curiosity_bridges", [])
        open_loops = script_data.get("open_loops", [])

        feedback: List[str] = []

        # ---------------------------------------------------------
        # 1. Weighted 100-Point Scoring
        # ---------------------------------------------------------
        # A. Opening Hook (15)
        hook_text = (script_data.get("opening_hook") or script_data.get("hook") or (lines[0]["text"] if lines else "")).strip()
        hook_lower = hook_text.lower()
        has_bad_open = any(p in hook_lower for p in PROHIBITED_OPENING_PHRASES)
        opening_score = 15 if (len(hook_text.split()) >= 6 and not has_bad_open) else 5
        if has_bad_open:
            feedback.append("Opening contains prohibited greeting or channel-intro phrasing.")

        # B. Curiosity Generation (15)
        curiosity_score = 15 if (len(open_loops) >= 1 and (not is_long or len(bridges) >= 4)) else 7
        if is_long and len(bridges) < 4:
            feedback.append("Insufficient curiosity loops/bridges for long-form retention.")

        # C. Narrative Continuity (15)
        unresolved = [
            lp for lp in open_loops
            if lp.get("resolution_status") != "resolved" and lp.get("resolution_status") != "intentional_cliffhanger"
        ]
        # Also fail if resolved status is claimed without an actual_payoff
        missing_payoff = [
            lp for lp in open_loops
            if lp.get("resolution_status") != "intentional_cliffhanger" and not str(lp.get("actual_payoff", "")).strip()
        ]
        continuity_score = 15 if (not unresolved and not missing_payoff) else 4
        if unresolved or missing_payoff:
            feedback.append(f"Detected {len(unresolved) + len(missing_payoff)} unresolved open loop(s) missing payoff.")

        # D. Riddle Quality (10)
        distinct_mechs = {r.get("cognitive_mechanism") for r in riddles if r.get("cognitive_mechanism")}
        riddle_ok = all(
            len(r.get("decision_choices", [])) >= 2 and r.get("survival_explanation") and r.get("practical_takeaway")
            for r in riddles
        )
        riddle_score = 10 if (riddle_ok and (not is_long or len(distinct_mechs) >= 5)) else 5
        if is_long and len(distinct_mechs) < 5:
            feedback.append("Riddles repeat cognitive decision mechanisms too often.")

        # E. Difficulty Progression (10)
        ranks = [DIFFICULTY_RANK.get(r.get("difficulty_level", "medium"), 2) for r in riddles]
        if is_long and len(ranks) >= 2:
            non_decreasing = all(ranks[i] <= ranks[i + 1] for i in range(len(ranks) - 1)) and ranks[-1] > ranks[0]
            diff_score = 10 if non_decreasing else 4
            if not non_decreasing:
                feedback.append("Difficulty progression must escalate from easy toward hard/extreme.")
        else:
            diff_score = 10

        # F. Curiosity Bridges (15)
        bridge_texts = [b.get("text", "").strip().lower() for b in bridges]
        bridge_cats = [b.get("category", "") for b in bridges]
        has_weak_bridge = any(any(w in bt for w in WEAK_TRANSITION_PHRASES) for bt in bridge_texts)
        consecutive_cat = any(bridge_cats[i] == bridge_cats[i + 1] for i in range(len(bridge_cats) - 1))
        duplicate_bridge_text = len(bridge_texts) != len(set(bridge_texts))
        if is_long:
            min_bridges = max(1, (len(riddles) - 1) // 2)
            bridge_ok = (len(bridges) >= min_bridges) and not has_weak_bridge and not consecutive_cat and not duplicate_bridge_text
            bridge_score = 15 if bridge_ok else 4
            if has_weak_bridge:
                feedback.append("Weak generic transition phrase detected in curiosity bridge.")
            if consecutive_cat:
                feedback.append("Same curiosity bridge category repeated consecutively.")
            if duplicate_bridge_text:
                feedback.append("Duplicate curiosity bridge text detected.")
        else:
            bridge_score = 15

        # G. Pacing & Repetition Control (10)
        all_text = " ".join(l.get("text", "") for l in lines).lower()
        twist_count = sum(all_text.count(p) for p in CLICHE_TWIST_PHRASES)
        question_marks = all_text.count("?")
        line_openers = [
            " ".join(l.get("text", "").lower().split()[:3])
            for l in lines if len(l.get("text", "").split()) >= 3
        ]
        repeated_openers = sum(1 for _, cnt in Counter(line_openers).items() if cnt >= 4)

        rep_issues = []
        if twist_count >= 2:
            rep_issues.append(f"Repeated cliché twist phrasing ({twist_count}x).")
        if duplicate_bridge_text or has_weak_bridge:
            rep_issues.append("Repetitive or generic bridge phrasing detected.")
        if repeated_openers > 0:
            rep_issues.append("Repeated opening sentence structures across multiple lines.")
        if is_long and question_marks > len(riddles) * 3:
            rep_issues.append("Excessive rhetorical questions detected.")

        pacing_score = 10 if not rep_issues else 3
        feedback.extend(rep_issues)

        # H. Ending & Payoff (5)
        closing = (script_data.get("closing_payoff") or (lines[-1]["text"] if lines else "")).strip()
        ending_score = 5 if len(closing.split()) >= 6 else 2

        # I. Visual Alignment (5)
        visual_ok = all(
            bool(l.get("visual_direction") or l.get("scene_brief"))
            for l in lines
        )
        visual_score = 5 if visual_ok else 2

        breakdown = {
            "opening_hook": opening_score,
            "curiosity_generation": curiosity_score,
            "narrative_continuity": continuity_score,
            "riddle_quality": riddle_score,
            "difficulty_progression": diff_score,
            "curiosity_bridges": bridge_score,
            "pacing_and_repetition": pacing_score,
            "ending_and_payoff": ending_score,
            "visual_alignment": visual_score,
        }
        total_score = sum(breakdown.values())

        # ---------------------------------------------------------
        # 2. Eight Independent Mandatory Gates
        # ---------------------------------------------------------
        total_dur = sum(float(l.get("duration_estimate_s", 0)) for l in lines)
        total_words = sum(len(l.get("text", "").split()) for l in lines)

        # Gate 1: Scientific accuracy (no absolute single winner when conditional trade-offs exist without rationale)
        sci_ok = bool(script_data.get("source_references"))
        for r in riddles:
            if r.get("answer_type") == "conditional" and r.get("correct_answer") != "CONDITIONAL":
                sci_ok = False
                feedback.append(f"Riddle {r.get('riddle_number')} has conditional trade-offs but forced a single absolute answer.")

        # Gate 2: Required riddles present
        riddles_present = (8 <= len(riddles) <= 10) if is_long else (len(riddles) >= 1)

        # Gate 3: Required curiosity bridges present
        if is_long:
            bridges_present = len(bridges) >= max(1, (len(riddles) - 1) // 2) and not has_weak_bridge and not duplicate_bridge_text
        else:
            bridges_present = True

        # Gate 4: No accidental unresolved open loops
        loops_resolved = (len(unresolved) == 0 and len(missing_payoff) == 0)

        # Gate 5: Opening meets format requirements
        opening_valid = (not has_bad_open) and (len(hook_text.split()) >= 5)

        # Gate 6: Architecture compatibility (lines[] present with index & text)
        arch_ok = isinstance(lines, list) and len(lines) > 0 and all("text" in l and "index" in l for l in lines)

        # Gate 7: Duration within intended range
        if is_long:
            dur_ok = 840.0 <= total_dur <= 1140.0  # 15-18 min target (with +/-1 min tolerance)
        else:
            dur_ok = (35.0 <= total_dur <= 60.0) and (85 <= total_words <= 150)

        # Gate 8: Output schema validation
        required_fields = ["title", "format", "opening_hook", "riddle_sequence", "open_loops", "closing_payoff", "source_references", "lines"]
        schema_ok = all(k in script_data for k in required_fields)

        mandatory_gates = {
            "scientific_accuracy_passed": sci_ok,
            "required_riddles_present": riddles_present,
            "required_curiosity_bridges_present": bridges_present,
            "no_accidental_unresolved_open_loops": loops_resolved,
            "opening_meets_format_requirements": opening_valid,
            "no_prohibited_architecture_changes": arch_ok,
            "duration_in_range": dur_ok,
            "output_schema_validated": schema_ok,
        }

        for g_name, g_ok in mandatory_gates.items():
            if not g_ok:
                feedback.append(f"Mandatory gate failed: {g_name} (duration={total_dur:.1f}s, words={total_words}).")

        all_gates_passed = all(mandatory_gates.values())
        passed = (total_score >= self.MIN_SCORE) and all_gates_passed

        return {
            "verdict": "PASS" if passed else "FAIL",
            "total_score": total_score,
            "min_required_score": self.MIN_SCORE,
            "breakdown": breakdown,
            "mandatory_gates": mandatory_gates,
            "all_mandatory_gates_passed": all_gates_passed,
            "metrics": {
                "format": fmt,
                "riddle_count": len(riddles),
                "bridge_count": len(bridges),
                "open_loop_count": len(open_loops),
                "estimated_duration_s": round(total_dur, 1),
                "word_count": total_words,
            },
            "feedback": feedback,
        }


class RetentionAnalyticsMapper:
    """
    Maps real YouTube Studio retention exports to conservative script diagnostics.
    Requires multi-video evidence before recommending permanent rule changes.
    """

    def analyze(self, analytics_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not analytics_records:
            return {"status": "no_analytics_provided", "recommendations": [], "promote_to_rule": False}

        sample_size = len(analytics_records)
        avg_30s = sum(r.get("first_30s_retention", 0) for r in analytics_records) / sample_size
        avg_30_60 = sum(r.get("retention_30_60s", 0) for r in analytics_records) / sample_size
        avg_apv = sum(r.get("apv_pct", 0) for r in analytics_records) / sample_size

        recs: List[str] = []
        if avg_30s < 65.0:
            recs.append("First 30s retention below 65%: tighten cold open and move central dilemma earlier.")
        if avg_30_60 < 55.0:
            recs.append("30-60s drop detected: reduce setup narration before Riddle 1 decision window.")
        if any(r.get("reveal_drops", 0) > 5.0 for r in analytics_records):
            recs.append("Post-reveal drop observed: pair answer reveal with immediate curiosity bridge.")

        # Never auto-promote a rule from a single video
        promote_ready = sample_size >= 3
        return {
            "status": "analyzed",
            "videos_analyzed": sample_size,
            "averages": {
                "first_30s_retention": round(avg_30s, 2),
                "retention_30_60s": round(avg_30_60, 2),
                "apv_pct": round(avg_apv, 2),
            },
            "recommendations": recs,
            "promote_to_permanent_rule_allowed": promote_ready,
            "note": "Minimum 3 comparable videos required before promoting observed patterns to permanent scripting rules." if not promote_ready else "Multi-video threshold met for human rule review.",
        }


def _jaccard_tokens(a: str, b: str) -> float:
    sa = set(re.findall(r"[a-z0-9]+", a.lower()))
    sb = set(re.findall(r"[a-z0-9]+", b.lower()))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def check_episode_variety(project_dir: Path, lookback: int = 5) -> Dict[str, Any]:
    """
    Anti-repetition & fact-check gate for YouTube Inauthentic Content compliance.
    Compares <project>/beats.json against up to `lookback` sibling projects.
    """
    project_dir = project_dir.resolve()
    beats_path = project_dir / "beats.json"
    if not beats_path.exists():
        raise SystemExit(f"Missing {beats_path}")

    data = json.loads(beats_path.read_text(encoding="utf-8"))
    beats = data.get("beats", [])
    hook = str(beats[0].get("text", "") if beats else "").strip()
    seq = [b.get("visual_type", b.get("layout", "")) for b in beats]
    sources = data.get("sources", [])
    has_fact_check = bool(sources) or (project_dir / "fact-check").exists()

    warnings: List[str] = []
    failures: List[str] = []

    if not has_fact_check:
        warnings.append("No 'sources' list in beats.json and no fact-check/ folder found. Add Tier-1 sources before publishing.")

    beat_count = len(beats)
    total_words = sum(len(str(b.get("text", "")).split()) for b in beats)
    est_sec = round((total_words / 160.0) * 60.0, 1)
    fmt = str(data.get("format", "")).lower().strip()

    if fmt in ("long", "16:9", "longform"):
        if beat_count < 95:
            failures.append(f"Long-form requires >= 95 beats (got {beat_count}). Target 95-130 beats (8-11 min).")
        if total_words < 1300:
            failures.append(f"Long-form requires >= 1,300 words (got {total_words}, ~{est_sec}s). Target 1,300-1,800 words.")
    elif fmt == "short_tight":
        if not (11 <= beat_count <= 13):
            warnings.append(f"Tight Dilemma Short target is 11-13 beats (got {beat_count}).")
        if total_words < 130:
            failures.append(f"Tight Dilemma Short requires >= 130 words (got {total_words}).")
        if not data.get("anchor_video"):
            warnings.append("Short missing 'anchor_video'. Link every Short to a 16:9 anchor for YPP watch hours.")
    elif fmt == "short_story":
        if beat_count < 17:
            failures.append(f"Story Escalation Short requires >= 17 beats (got {beat_count}). Target 17-23 beats.")
        if total_words < 225:
            failures.append(f"Story Escalation Short requires >= 225 words (got {total_words}). Target 225-300 words.")
        if not data.get("anchor_video"):
            warnings.append("Short missing 'anchor_video'. Link every Short to a 16:9 anchor for YPP watch hours.")

    long_beats = [i for i, b in enumerate(beats) if len(str(b.get("text", "")).split()) > 16]
    if long_beats:
        warnings.append(f"Beats {long_beats} exceed 16 words (~5s+ hold). Split long beats to keep 3-4.5s visual pacing.")

    jargon_terms = (
        "combinatorics", "pairwise", "bayes", "base rate", "base-rate", "cognitive",
        "hydrostatic", "probabilistic", "pulmonary", "barotrauma", "avulsion",
    )
    listicle_starts = ("next,", "next ", "finally,", "finally ", "moving on", "secondly,", "thirdly,")
    weak_outros = ("subscribe to", "thanks for watching", "don't forget to", "like and subscribe")

    for i, b in enumerate(beats):
        txt = str(b.get("text", "")).strip()
        low = txt.lower()
        blob = " ".join([
            txt,
            str(b.get("hud_label", "")),
            str(b.get("headline", "")),
            str(b.get("svg_code", "")),
        ]).lower()
        hits = [t for t in jargon_terms if t in blob]
        if hits:
            warnings.append(f"Beat {i} uses textbook jargon {hits}. Replace with plain everyday English.")
        if any(low.startswith(p) for p in listicle_starts):
            warnings.append(f"Beat {i} starts with listicle transition ('{txt[:24]}...'). Use 'But/Therefore' causal chaining instead.")
        if any(p in low for p in weak_outros):
            warnings.append(f"Beat {i} uses weak outro phrase ('{txt}'). Use a seamless loop or single next-video pivot.")

    siblings = sorted(
        [
            p for p in project_dir.parent.iterdir()
            if p.is_dir() and p != project_dir and (p / "beats.json").exists()
        ],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )[:lookback]

    for sib in siblings:
        try:
            sdata = json.loads((sib / "beats.json").read_text(encoding="utf-8"))
        except Exception:
            continue
        sbeats = sdata.get("beats", [])
        shook = str(sbeats[0].get("text", "") if sbeats else "").strip()
        sseq = [b.get("visual_type", b.get("layout", "")) for b in sbeats]

        if _jaccard_tokens(project_dir.name.replace("-", " "), sib.name.replace("-", " ")) >= 0.65:
            failures.append(f"Topic slug too similar to recent episode '{sib.name}'.")
        if hook and shook and _jaccard_tokens(hook, shook) >= 0.55:
            warnings.append(f"Opening hook phrasing overlaps heavily with '{sib.name}'.")
        if seq and seq == sseq:
            warnings.append(f"Visual beat sequence {seq} is identical to '{sib.name}'. Vary beat order to avoid template repetition.")

    # Also check legacy D:\video produced folders to prevent re-uploading old topics
    legacy_dirs: List[Path] = []
    for legacy_root in (Path(r"D:\video"), Path(r"D:\video\projects"), Path(r"D:\video\sprint-two-week-production")):
        if legacy_root.exists():
            legacy_dirs.extend(
                p for p in legacy_root.iterdir()
                if p.is_dir() and p.name not in {".agent", ".agents", "analytics", "audit", "backups", "channel", "channel-assets", "config", "orchestrator", "production", "projects", "reports", "research", "schemas", "scripts", "templates", "tools", "sprint-two-week-production"}
            )

    slug_tokens = project_dir.name.replace("-", " ").replace("_", " ")
    for leg in legacy_dirs:
        if _jaccard_tokens(slug_tokens, leg.name.replace("-", " ").replace("_", " ")) >= 0.55:
            failures.append(f"Topic overlaps with already-produced legacy folder '{leg}'. Pick a fresh topic.")

    return {
        "project": project_dir.name,
        "format": fmt or "unspecified",
        "beat_count": beat_count,
        "word_count": total_words,
        "estimated_duration_s": est_sec,
        "checked_against": [s.name for s in siblings],
        "has_fact_check": has_fact_check,
        "passed": len(failures) == 0,
        "failures": failures,
        "warnings": warnings,
    }


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Check episode variety and fact-check readiness")
    ap.add_argument("project", help="Project folder containing beats.json")
    ap.add_argument("--lookback", type=int, default=5)
    args = ap.parse_args()

    res = check_episode_variety(Path(args.project), lookback=args.lookback)
    print(json.dumps(res, indent=2))
    if not res["passed"]:
        raise SystemExit(1)
