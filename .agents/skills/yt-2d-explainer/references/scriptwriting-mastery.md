# Scriptwriting Mastery — High-Retention Explainer Framework

Write for the **ear**, not the page. Every sentence must earn the next 5 seconds.

---

## 1. Hook Scoring First (`0:00 – 0:25`)
Never guess a single opening line. Draft **5 hook candidates** against [scripts/hooks.json](../scripts/hooks.json) and score them:
```powershell
.\.venv\Scripts\python.exe .agents\skills\yt-2d-explainer\scripts\hookscore.py --hook "<candidate>"
```
Keep only hooks scoring **STRONG** (confirming the title/thumbnail promise, naming real stakes, and opening an unresolved question in `< 8 seconds`).

### Long-Form (`16:9`, 5–8 min) Opening Structure
1. **0:00 – 0:08 (The Banger Hook):** Visceral stakes or assumption-break question matching the thumbnail. Zero channel intros, zero *"Welcome back"*, zero subscribe pitches.
2. **0:08 – 0:25 (Retention Bridge + Macro Open Loop):** Establish *why* human instinct fails here and plant **one Macro Loop** that will only be resolved in the final 60 seconds (e.g., *"The third mistake happens in hospitals every day—and 99% of people fall for it"*).

---

## 2. "But / Therefore" Causal Chaining (Ban "And Then" Lists)
Every beat transition must create friction or consequence—never a boring listicle:
- **Banned transitions:** *"Next..."*, *"Finally..."*, *"Moving on..."*, *"Number two is..."*
- **Required transitions:**
  - **Payoff → But → Escalation:** *"Switching doors doubles your odds—**but** your brain fails even harder when 23 strangers walk into one room."*
  - **Obstacle → Therefore → Action:** *"Water pressure pins the door shut with 2,000 pounds of force—**therefore**, pushing it wastes your last 30 seconds of air."*

---

## 3. Pattern Interrupts Every 45–60 Seconds
Prevent mid-video flatlining (especially near the 60% mark):
- Shift visual mode (`ILLUSTRATION` ↔ `SVG_DIAGRAM`), trigger a `countdown: 3` dilemma, or flip the viewer's assumption with a counter-intuitive reveal.
- Keep spoken beats at **8–14 words** (`3–4.5s` each) in **plain everyday English** (no textbook jargon).

---

## 4. Outro Rules (No Generic Subscribe Pitches)
- **9:16 Shorts:** End on a **seamless infinite loop** back into Beat 00 *or* a **cliffhanger** pointing to the **Related Video** anchor. Never say *"Subscribe to..."* or *"Thanks for watching"*.
- **16:9 Long-Form:** Close the **Macro Loop** cleanly with a single memorable takeaway, then give **one** frictionless end-screen pivot (*"Watch this next breakdown..."*).
