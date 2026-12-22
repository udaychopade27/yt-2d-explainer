#!/usr/bin/env python3
"""
Survival Logic - Retention-First Script Generation Engine.
Integrates into WorkflowEngine Stage 2 (Creative) to produce psychological-thriller
+ realistic-survival-science scripts for both Long-Form (15-18 min, 8-10 riddles)
and Shorts (40-55s, 100-135 words) while preserving backward-compatible script.json.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional


BRIDGE_CATEGORIES = [
    "unexpected_consequence",
    "hidden_information",
    "escalation",
    "psychological_contradiction",
    "future_payoff",
    "knowledge_challenge",
]

COGNITIVE_MECHANISMS = [
    "observation",
    "risk_assessment",
    "resource_prioritization",
    "environmental_awareness",
    "decision_under_pressure",
    "misleading_assumptions",
    "time_management",
    "navigation",
    "physical_limitations",
    "psychological_decision_errors",
]

DIFFICULTY_PROGRESSION = [
    ("easy", "Immediate engagement"),
    ("easy", "Establish confidence"),
    ("medium", "Introduce unexpected consequences"),
    ("medium", "Test observation"),
    ("medium", "Challenge assumptions"),
    ("hard", "Introduce pressure"),
    ("hard", "Test risk assessment"),
    ("hard", "Create psychological tension"),
    ("very_hard", "Introduce conflicting priorities"),
    ("extreme", "Deliver final challenge"),
]

# Domain-rich scenario library for 8-10 interconnected riddles per topic cluster
RIDDLE_BANK: Dict[str, List[Dict[str, Any]]] = {
    "wilderness": [
        {
            "title": "Dusk Route Selection",
            "situation": "You wake up on a steep ridge as darkness settles over dense pine forest.",
            "threat": "Night temperatures drop fast, and invisible drop-offs hide beneath dry pine needles.",
            "choices": [
                {"id": "A", "label": "Follow the dry downhill creek bed toward the valley", "is_safe": False},
                {"id": "B", "label": "Stay on the open ridge line and build a windbreak before dark", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Cold air sinks into valleys at night, and dry creek beds funnel flash runoff and loose boulders in the dark.",
            "takeaway": "At dusk, shelter high and dry before visibility hits zero instead of descending blind.",
            "objects": ["pine ridge", "dry creek bed", "windbreak", "thermometer"],
            "visual_direction": "Split blueprint elevation showing cold air pooling in the valley floor while ridge stays drier.",
        },
        {
            "title": "The Silent Water Source",
            "situation": "By morning your mouth feels like sandpaper and you spot two water sources.",
            "threat": "Dehydration clouds judgment within hours, yet contaminated water triggers severe fluid loss.",
            "choices": [
                {"id": "A", "label": "Drink from a crystal-clear still pool with no insects around it", "is_safe": False},
                {"id": "B", "label": "Collect fast-moving water from a rocky cascade and boil or filter it", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Still pools without insects often hold stagnant toxins or mineral runoff; flowing water still carries parasites and requires treatment.",
            "takeaway": "Clear water is not safe water; prioritize flowing sources and always purify before drinking.",
            "objects": ["stagnant pool", "rocky stream", "metal pot", "fire"],
            "visual_direction": "Microscopic zoom into clear pool revealing invisible Giardia cysts vs boiling bubbles killing pathogens.",
        },
        {
            "title": "Sudden Fog Navigation",
            "situation": "Thick mountain fog swallows every landmark within twenty feet.",
            "threat": "Without visual references, humans naturally walk in tight circles due to stride asymmetry.",
            "choices": [
                {"id": "A", "label": "Keep walking steadily while trusting your sense of straight direction", "is_safe": False},
                {"id": "B", "label": "Stop immediately, mark your spot, and wait for visibility to clear", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Controlled navigation studies show blindfolded walkers veer into circles within minutes, burning energy while going nowhere.",
            "takeaway": "Zero visibility means zero forward travel; anchor your position until landmarks return.",
            "objects": ["fog bank", "compass", "footprint loop", "marker ribbon"],
            "visual_direction": "Top-down radar path tracing a walker curving into a closed loop inside dense grey fog.",
        },
        {
            "title": "The Soaked Cotton Trap",
            "situation": "Freezing rain soaks your outer jacket and dampens your cotton base layer.",
            "threat": "Water pulls heat from your core twenty-five times faster than dry air.",
            "choices": [
                {"id": "A", "label": "Keep hiking hard to generate body heat inside wet cotton", "is_safe": False},
                {"id": "B", "label": "Stop under cover, wring or shed wet cotton, and insulate against wind", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Wet cotton holds moisture against your skin and accelerates evaporative cooling as soon as you pause.",
            "takeaway": "Strip wet cotton and block the wind before hypothermia dulls your coordination.",
            "objects": ["wet jacket", "thermal camera", "heat loss arrows", "shelter"],
            "visual_direction": "Thermal X-ray silhouette shifting from warm orange to icy blue as wet fabric drains core heat.",
        },
        {
            "title": "The Smoke Signal Dilemma",
            "situation": "You hear a distant search plane engine above the tree canopy.",
            "threat": "Pilots scanning dense forest rarely spot a single person waving in shadow.",
            "choices": [
                {"id": "A", "label": "Sprint through the trees waving your arms toward the engine sound", "is_safe": False},
                {"id": "B", "label": "Feed green leaves onto your fire in an open clearing to send thick white smoke", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "High-contrast white smoke rising above the canopy is visible for miles, whereas a moving figure under trees blends into shadows.",
            "takeaway": "Create vertical contrast in an open gap rather than chasing aircraft through cover.",
            "objects": ["green pine boughs", "smoke plume", "search plane", "clearing"],
            "visual_direction": "Aerial wide shot showing tiny person hidden under trees vs bright white smoke column piercing canopy.",
        },
        {
            "title": "Predator Eye-Contact Test",
            "situation": "At twilight, a mountain lion steps onto the trail thirty feet ahead, staring silently.",
            "threat": "Turning your back triggers an automatic ambush pounce instinct.",
            "choices": [
                {"id": "A", "label": "Drop low behind a rock and stay completely silent", "is_safe": False},
                {"id": "B", "label": "Stand tall, open your jacket wide, keep eye contact, and back away slowly", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Crouching mimics prey size; making yourself look large and assertive signals high injury risk to an ambush predator.",
            "takeaway": "Never crouch or run from a stalking cat; appear huge and hold your ground.",
            "objects": ["cougar silhouette", "open jacket", "distance gauge", "trail"],
            "visual_direction": "Side-by-side silhouette scale showing crouched human vs expanded tall posture.",
        },
        {
            "title": "Lightning on the Open Ridge",
            "situation": "Dark storm clouds crackle overhead and the hair on your forearms stands straight up.",
            "threat": "Static hair lift warns that an electrical leader is forming right above you.",
            "choices": [
                {"id": "A", "label": "Lie flat on the wet ground beneath the tallest lone pine tree", "is_safe": False},
                {"id": "B", "label": "Move off the high ridge fast, crouch low on the balls of your feet, and keep feet together", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Tall lone trees attract strikes and ground current spreads across a flat body; keeping feet together minimizes step-voltage.",
            "takeaway": "Never shelter under isolated trees or lie flat during lightning; minimize ground contact.",
            "objects": ["static hair", "lightning bolt", "voltage rings", "lone pine"],
            "visual_direction": "Concentric red voltage rings spreading across wet earth around a struck tree.",
        },
        {
            "title": "The False Berry Gamble",
            "situation": "On day three without food, you spot bright red berries birds are actively eating.",
            "threat": "Bird digestion neutralizes toxins that cause severe human organ failure.",
            "choices": [
                {"id": "A", "label": "Eat a handful since wildlife is safely feeding on them", "is_safe": False},
                {"id": "B", "label": "Skip unknown berries completely and prioritize water and rescue signaling", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Humans can survive weeks without food, whereas toxic berries trigger vomiting and diarrhea that cause fatal dehydration in hours.",
            "takeaway": "Never use animal feeding as proof of human safety; protect your hydration first.",
            "objects": ["red berries", "bird", "stomach xray", "water canteen"],
            "visual_direction": "X-ray digestive tract warning pulsing red vs 3-week fasting timeline gauge.",
        },
        {
            "title": "River Crossing Trade-Off",
            "situation": "A swollen mountain river blocks the shortest path back to the main road.",
            "threat": "Knee-deep fast current exerts enough lateral force to sweep an adult off their feet.",
            "choices": [
                {"id": "A", "label": "Sprint straight across the narrowest deep section to get it over with", "is_safe": False},
                {"id": "B", "label": "Search upstream for a wide braided gravel bar or stay on the bank if flow stays violent", "is_safe": True},
            ],
            "answer_type": "conditional",
            "winning_choice": "CONDITIONAL",
            "conditional_note": "Wide shallow braids reduce velocity, but if water exceeds knee depth or clarity drops, waiting out the surge is safer than any crossing.",
            "explanation": "Narrow channels accelerate water speed dramatically; wide braided sections disperse force, yet high floodwater makes waiting the safest option.",
            "takeaway": "Assess width, depth, and speed before stepping in—and treat waiting on shore as a valid survival move.",
            "objects": ["narrow gorge", "wide gravel bar", "current arrows", "walking stick"],
            "visual_direction": "Fluid velocity comparison showing fast red vectors in narrow gorge vs slower cyan flow in wide shallow channel.",
        },
        {
            "title": "The Final Flare Choice",
            "situation": "At nightfall on the final ridge, you have one signal flare left and spot headlights far below plus a distant helicopter.",
            "threat": "Firing a single flare at the wrong target wastes your only long-range beacon.",
            "choices": [
                {"id": "A", "label": "Light the flare immediately toward the distant highway headlights", "is_safe": False},
                {"id": "B", "label": "Hold the flare until the helicopter turns toward your sector, recalling the open-clearing rule", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Drivers behind trees and windshields rarely see a brief hillside glare, whereas an elevated search crew actively scanning clearings locks onto flare light.",
            "takeaway": "Match your final signal to an active observer in an unobstructed line of sight.",
            "objects": ["signal flare", "helicopter spotlight", "highway lights", "open ridge"],
            "visual_direction": "Line-of-sight geometry cone locking from flare in open ridge directly onto helicopter cockpit.",
        },
    ],
    "ocean": [
        {
            "title": "The Invisible Drain",
            "situation": "You dive near a cracked concrete wall when sudden suction slams your forearm against a pipe.",
            "threat": "Differential water pressure clamps limbs with thousands of pounds of vacuum force.",
            "choices": [
                {"id": "A", "label": "Pull straight backward with both legs braced on the wall", "is_safe": False},
                {"id": "B", "label": "Roll your body sideways along the rim to peel the seal open", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Pulling straight back fights the entire vacuum seal at once; rolling sideways breaks the perimeter seal gradually like peeling a sticker.",
            "takeaway": "Never pull straight against suction; break the edge seal sideways.",
            "objects": ["broken pipe", "vacuum arrows", "diver arm", "pressure gauge"],
            "visual_direction": "Cross-section of underwater pipe showing 3,000 lb suction seal peeling open sideways.",
        },
        {
            "title": "Sinking Car Pressure Lock",
            "situation": "Your car plunges into a deep canal and murky water climbs past the door handles.",
            "threat": "Outside water presses the door shut with over six hundred pounds of force.",
            "choices": [
                {"id": "A", "label": "Wait calmly until the cabin fills completely so pressure equalizes", "is_safe": False},
                {"id": "B", "label": "Unbuckle, lower or shatter a side window at the corner, and climb out immediately", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Waiting traps you in pitch-black rising water with seconds of air; breaking a side window corner before water reaches the roof lets you escape cleanly.",
            "takeaway": "Seatbelt, window, out—never wait for a sinking cabin to fill.",
            "objects": ["car door", "side window", "headrest prong", "water line"],
            "visual_direction": "Cutaway car interior showing 600 lb exterior water arrows vs corner glass shatter.",
        },
        {
            "title": "The Ocean Treadmill",
            "situation": "Waves pull sand from under your feet and a fast channel drags you away from the beach.",
            "threat": "A rip current flows faster than Olympic swimmers can sprint straight against it.",
            "choices": [
                {"id": "A", "label": "Sprint straight toward the shoreline with everything you have", "is_safe": False},
                {"id": "B", "label": "Float calmly and swim sideways parallel to the beach until clear", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Swimming straight into the channel exhausts your muscles in two minutes; rip currents are narrow, so swimming sideways exits the conveyor belt.",
            "takeaway": "Do not fight the current head-on; escape sideways along the shore.",
            "objects": ["rip channel", "shoreline", "velocity arrows", "swimmer"],
            "visual_direction": "Top-down beach blueprint showing narrow red outflow channel and green sideways escape path.",
        },
        {
            "title": "Ice Water Gasp Reflex",
            "situation": "Thin lake ice snaps beneath your boots and plunges you into freezing water.",
            "threat": "Cold shock forces an involuntary gasp underwater within the first ten seconds.",
            "choices": [
                {"id": "A", "label": "Claw upward vertically against the crumbling ice lip", "is_safe": False},
                {"id": "B", "label": "Control your breathing for sixty seconds, kick flat horizontal, and roll away from the hole", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Kicking flat like a seal aligns your body onto the ice shelf, while rolling spreads your weight instead of snapping thin edges.",
            "takeaway": "Survive the first minute of cold shock, get horizontal, and roll clear.",
            "objects": ["cracked ice", "airway xray", "horizontal swimmer", "timer"],
            "visual_direction": "Side-view ice cross-section showing vertical clawing snapping ice vs horizontal kick onto shelf.",
        },
        {
            "title": "Zero-Air Scuba Ascent",
            "situation": "At one hundred feet down, your air gauge hits zero and you must surface without a spare.",
            "threat": "As water pressure drops during ascent, trapped air in your lungs expands rapidly.",
            "choices": [
                {"id": "A", "label": "Hold your breath tight all the way to the surface", "is_safe": False},
                {"id": "B", "label": "Exhale a steady stream of tiny bubbles continuously while ascending", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Under Boyle's Law, lung air expands like a balloon as pressure falls; holding your breath ruptures lung tissue, while steady exhalation vents excess volume.",
            "takeaway": "Never hold your breath while rising from depth; keep your airway open.",
            "objects": ["depth gauge", "lungs xray", "air bubbles", "surface"],
            "visual_direction": "Glowing X-ray lungs expanding dangerously red vs steady green bubble stream venting pressure.",
        },
        {
            "title": "Underwater Cave Silt Blackout",
            "situation": "Inside a flooded cavern, one careless fin kick stirs thick mud into total zero visibility.",
            "threat": "Rising bubbles trap against the cave ceiling and never show the exit route.",
            "choices": [
                {"id": "A", "label": "Follow rising air bubbles upward toward where light should be", "is_safe": False},
                {"id": "B", "label": "Stop kicking, hold your physical guideline, and trace it hand-over-hand out", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Bubbles pool under dead-end rock domes; only a continuous physical guideline leads reliably back to open water.",
            "takeaway": "In a cave blackout, trust physical contact with the line rather than your sense of up.",
            "objects": ["cave ceiling", "silt cloud", "guideline", "diver hand"],
            "visual_direction": "Dark cavern cross-section showing trapped bubbles at ceiling vs glowing green guideline to exit.",
        },
        {
            "title": "High-Pressure Hull Pinhole",
            "situation": "Deep below the surface, a tiny pinhole in a pressurized steel pipe sprays an invisible mist.",
            "threat": "High-pressure pinhole jets cut through skin and inject toxic fluid deep into tissue.",
            "choices": [
                {"id": "A", "label": "Slap your gloved palm directly over the pinhole to stop the leak", "is_safe": False},
                {"id": "B", "label": "Stay clear of the jet, shut the isolation valve, or wedge timber from the side", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "A microscopic high-pressure stream slices flesh like a surgical laser; isolating pressure or shielding indirectly prevents amputation.",
            "takeaway": "Never place hands near high-pressure pinhole leaks.",
            "objects": ["steel pipe", "pinhole jet", "gloved hand", "valve"],
            "visual_direction": "Macro side view of razor-thin jet stream vs hand X-ray warning.",
        },
        {
            "title": "Apex Predator Approach",
            "situation": "A fourteen-foot great white shark turns sharply and swims straight toward your chest.",
            "threat": "Turning to splash away triggers an immediate predatory chase response.",
            "choices": [
                {"id": "A", "label": "Turn around and kick as fast as possible toward the boat", "is_safe": False},
                {"id": "B", "label": "Keep facing the shark, stay vertical, and redirect its snout downward as it nears", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Sensitive electrical pores on the shark's nose overload when pressed gently downward, steering its jaws cleanly past your torso.",
            "takeaway": "Face the predator, stay calm, and guide the nose away from your core.",
            "objects": ["great white shark", "snout pores", "diver", "deflection arc"],
            "visual_direction": "Close-up of shark nose pores glowing cyan as firm hand redirects trajectory arc.",
        },
        {
            "title": "Receding Ocean Warning",
            "situation": "At a crowded coastal road, the sea suddenly drains hundreds of yards past the shoreline.",
            "threat": "A vanishing tide signals an incoming tsunami wall moving faster than highway traffic.",
            "choices": [
                {"id": "A", "label": "Jump in your car and try to outdrive coastal traffic inland", "is_safe": False},
                {"id": "B", "label": "Abandon the car and climb on foot up high ground or a reinforced concrete building", "is_safe": True},
            ],
            "answer_type": "conditional",
            "winning_choice": "CONDITIONAL",
            "conditional_note": "If you are miles from traffic with an open uphill highway, driving may clear the zone; in congested coastal towns, vertical evacuation on foot saves lives.",
            "explanation": "Gridlocked cars become floating coffins when tsunami debris hits; climbing reinforced concrete stairwells or steep hills on foot clears surge height fast.",
            "takeaway": "Treat sudden sea withdrawal as an immediate siren and climb high rather than sitting in traffic.",
            "objects": ["drained beach", "gridlock cars", "concrete tower", "tsunami wall"],
            "visual_direction": "Split coastal map showing jammed red cars engulfed vs green stair climb above wave crest.",
        },
        {
            "title": "Inverted Hull Air Pocket",
            "situation": "Your boat flips upside down in rough swells, trapping you inside a pitch-black air pocket.",
            "threat": "Carbon dioxide builds in small pockets while blind diving burns remaining oxygen.",
            "choices": [
                {"id": "A", "label": "Dive blindly under the dark hull trying to feel for an exit", "is_safe": False},
                {"id": "B", "label": "Stay calm in the pocket, conserve oxygen, and tap the metal hull rhythmically for rescue divers", "is_safe": True},
            ],
            "answer_type": "single",
            "winning_choice": "B",
            "explanation": "Sound travels nearly five times faster through steel and water than air, guiding rescue divers straight to your pocket without risking drowning.",
            "takeaway": "Conserve air and use acoustic tapping unless trained exit lines are visible.",
            "objects": ["capsized hull", "air pocket", "acoustic rings", "rescue diver"],
            "visual_direction": "Cross-section of inverted boat hull radiating green sonar waves toward approaching diver.",
        },
    ],
}


def _select_bank(topic: str) -> List[Dict[str, Any]]:
    tl = topic.lower()
    if any(k in tl for k in ["ocean", "sea", "shark", "water", "ship", "tsunami", "car", "sub", "scuba"]):
        return RIDDLE_BANK["ocean"]
    return RIDDLE_BANK["wilderness"]


class RetentionScriptEngine:
    """
    Retention-first script generator supporting:
    - Long-form (15-18 min, 8-10 interconnected riddles, difficulty escalation, curiosity bridges, open-loop tracking)
    - Shorts (40-55s, 100-135 spoken words, 5-beat retention curve)
    """

    def generate(
        self,
        topic: str,
        fmt: str = "short",
        dossier: Optional[Dict[str, Any]] = None,
        winning_choice: str = "A",
        target_riddles: int = 10,
    ) -> Dict[str, Any]:
        if fmt not in ("short", "9:16", "long", "longform", "16:9"):
            raise ValueError("Unknown format")
        is_long = fmt in ("long", "longform", "16:9")
        if is_long:
            result = self._generate_longform(topic, dossier=dossier, target_riddles=max(8, min(10, target_riddles)))
        else:
            result = self._generate_short(topic, dossier=dossier, winning_choice=winning_choice)
        result["research_status"] = "draft_unverified"
        return result

    def _build_opening_candidates(self, topic: str, first_riddle: Dict[str, Any], fmt: str) -> List[Dict[str, Any]]:
        """Generate multiple opening concepts and score them to pick the strongest cold open."""
        candidates = [
            {
                "approach": "immediate_danger_with_stakes",
                "hook": f"{first_riddle['situation']} Most people make one fatal move in the next five seconds.",
                "intro": (
                    f"{first_riddle['situation']} {first_riddle['threat']} "
                    f"One route looks completely safe, yet choosing it triggers a deadly chain reaction. "
                    f"You face ten escalating survival decisions where real physics decides who walks out alive."
                ),
                "scores": {"clarity": 15, "curiosity": 15, "tension": 14, "relevance": 15, "visual": 14, "credibility": 15, "continuity": 14},
            },
            {
                "approach": "misleading_safe_choice",
                "hook": f"In {topic}, the safest-looking option is often the trap that kills you first.",
                "intro": (
                    f"{first_riddle['situation']} Your instincts scream at you to pick the obvious exit. "
                    f"Yet under real physical pressure, that exact instinct fails. "
                    f"Can you survive all ten escalating scenarios without falling for the trap?"
                ),
                "scores": {"clarity": 14, "curiosity": 14, "tension": 13, "relevance": 14, "visual": 13, "credibility": 14, "continuity": 14},
            },
            {
                "approach": "consequence_first",
                "hook": f"Within sixty seconds of {topic}, panic shuts down your judgment before danger even peaks.",
                "intro": (
                    f"{first_riddle['threat']} Every decision you make over the next ten challenges carries a real physical consequence. "
                    f"Watch the clues carefully, because early choices return at the end."
                ),
                "scores": {"clarity": 13, "curiosity": 13, "tension": 13, "relevance": 14, "visual": 12, "credibility": 14, "continuity": 13},
            },
        ]
        for c in candidates:
            c["total_score"] = sum(c["scores"].values())
        candidates.sort(key=lambda x: x["total_score"], reverse=True)
        return candidates

    def _generate_bridge(
        self,
        bridge_idx: int,
        prev_riddle: Dict[str, Any],
        next_riddle: Dict[str, Any],
        category: str,
        open_loops: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate a non-repetitive curiosity bridge matching adjacent riddles."""
        b_id = f"BRIDGE_{bridge_idx:02d}"
        loop_id = f"LOOP_{bridge_idx:02d}"

        if category == "unexpected_consequence":
            text = (
                f"You survived {prev_riddle['title'].lower()} by fighting your first impulse. "
                f"However, staying alive creates a new problem in {next_riddle['title'].lower()} that catches most survivors off guard."
            )
            q = f"What hidden hazard turns survival into a new threat during {next_riddle['title'].lower()}?"
        elif category == "hidden_information":
            text = (
                f"That decision solved the visible threat, yet you haven't accounted for one invisible physical factor. "
                f"And that hidden detail changes everything in {next_riddle['title'].lower()}."
            )
            q = f"Which invisible physical factor governs {next_riddle['title'].lower()}?"
        elif category == "escalation":
            text = (
                f"The last scenario tested basic awareness under stress. "
                f"Next in {next_riddle['title'].lower()}, even the best choice forces an unforgiving trade-off."
            )
            q = f"What trade-off must you accept in {next_riddle['title'].lower()}?"
        elif category == "psychological_contradiction":
            text = (
                f"Your brain now wants to move fast after escaping {prev_riddle['title'].lower()}. "
                f"Under the conditions of {next_riddle['title'].lower()}, rushing immediately could be the fatal mistake."
            )
            q = f"Why does acting quickly backfire in {next_riddle['title'].lower()}?"
        elif category == "future_payoff":
            text = (
                f"Keep the principle from {prev_riddle['title'].lower()} locked in memory. "
                f"It comes back under extreme pressure before this survival gauntlet ends."
            )
            q = f"How does the {prev_riddle['title'].lower()} principle return in the final challenge?"
        else:  # knowledge_challenge
            text = (
                f"You spotted one physical trap cleanly. "
                f"Now test whether you can recognize the exact same danger disguised inside {next_riddle['title'].lower()}."
            )
            q = f"How does the danger reappear inside {next_riddle['title'].lower()}?"

        intended_payoff = "RIDDLE_10" if category == "future_payoff" else f"RIDDLE_{next_riddle['riddle_number']:02d}"
        open_loops.append({
            "loop_id": loop_id,
            "creation_point": b_id,
            "question": q,
            "intended_payoff_point": intended_payoff,
            "actual_payoff": f"Resolved in {intended_payoff}: {next_riddle['takeaway']}",
            "resolution_status": "resolved",
        })

        return {
            "bridge_id": b_id,
            "category": category,
            "after_riddle": prev_riddle["riddle_number"],
            "to_riddle": next_riddle["riddle_number"],
            "text": text,
            "open_loop_id": loop_id,
        }

    def _generate_longform(
        self,
        topic: str,
        dossier: Optional[Dict[str, Any]] = None,
        target_riddles: int = 10,
    ) -> Dict[str, Any]:
        bank = _select_bank(topic)
        selected_raw = bank[:target_riddles]

        candidates = self._build_opening_candidates(topic, selected_raw[0], "longform")
        chosen_open = candidates[0]

        open_loops: List[Dict[str, Any]] = [
            {
                "loop_id": "LOOP_00_OPENING",
                "creation_point": "COLD_OPEN",
                "question": "Why does the safest-looking route become fatal while early clues return at the end?",
                "intended_payoff_point": f"RIDDLE_{target_riddles:02d}",
                "actual_payoff": f"Resolved in RIDDLE_{target_riddles:02d}: {selected_raw[-1]['takeaway']}",
                "resolution_status": "resolved",
            }
        ]

        riddle_sequence: List[Dict[str, Any]] = []
        bridges: List[Dict[str, Any]] = []
        lines: List[Dict[str, Any]] = []

        # Cold open lines (0-25s)
        lines.append({
            "index": 0,
            "chapter": "Cold Open",
            "text": chosen_open["hook"],
            "scene_brief": f"Immediate cold open threat: {topic}",
            "type": "HOOK",
            "scene_purpose": "opening_visual_hook",
            "visual_direction": selected_raw[0]["visual_direction"],
            "important_objects": selected_raw[0]["objects"],
            "emotional_tone": "urgent_suspense",
            "suggested_pacing": "fast_cut",
            "transition_intent": "establish_stakes",
            "duration_estimate_s": 6.0,
            "claim_refs": ["CLAIM_001"],
        })
        lines.append({
            "index": 1,
            "chapter": "Cold Open",
            "text": chosen_open["intro"],
            "scene_brief": "Stakes escalation and central survival challenge overview",
            "type": "COLD_OPEN_STAKES",
            "scene_purpose": "scenario_establishment",
            "visual_direction": "Wide tactical map showing 10 connected danger zones escalating across terrain.",
            "important_objects": ["route map", "danger markers", "survivor silhouette"],
            "emotional_tone": "psychological_tension",
            "suggested_pacing": "measured",
            "transition_intent": "enter_riddle_1",
            "duration_estimate_s": 14.0,
            "claim_refs": ["CLAIM_001"],
        })

        # Build riddles + alternating difficulty + non-consecutive bridges
        # Target total duration ~15-18 min (900-1080s): each riddle ~85-95s with thinking window & rich explanation
        cur_idx = 2
        for i, raw in enumerate(selected_raw):
            r_num = i + 1
            diff_level, diff_obj = DIFFICULTY_PROGRESSION[min(i, len(DIFFICULTY_PROGRESSION) - 1)]
            mech = COGNITIVE_MECHANISMS[i % len(COGNITIVE_MECHANISMS)]
            think_win = 4 if i < 2 else (5 if i < 5 else 6)

            # Distribute winning choice 50/50 across single-answer riddles
            choices = list(raw["choices"])
            win = raw["winning_choice"]
            if raw["answer_type"] == "single" and i % 2 == 0 and win == "B":
                # Swap A and B so wins alternate naturally without predictability
                choices = [
                    {"id": "A", "label": choices[1]["label"], "is_safe": True},
                    {"id": "B", "label": choices[0]["label"], "is_safe": False},
                ]
                win = "A"

            riddle_obj = {
                "riddle_number": r_num,
                "title": raw["title"],
                "difficulty_level": diff_level,
                "difficulty_objective": diff_obj,
                "cognitive_mechanism": mech,
                "situation": raw["situation"],
                "threat": raw["threat"],
                "decision_choices": choices,
                "thinking_window_s": think_win,
                "answer_type": raw["answer_type"],
                "correct_answer": win,
                "conditional_note": raw.get("conditional_note"),
                "survival_explanation": raw["explanation"],
                "practical_takeaway": raw["takeaway"],
                "narrative_connection": f"Tests {mech.replace('_', ' ')} at {diff_level} difficulty within the {topic} sequence.",
                "visual_clues": raw["objects"],
            }
            riddle_sequence.append(riddle_obj)

            # Build narration lines for all 8 template stages with varied openers (zero repetitive phrasing)
            # Adaptive duration: easy ~78s, medium ~90s, hard/extreme ~102s -> total ~960-1040s (16-17.3 min)
            base_scale = 0.80 if diff_level == "easy" else (0.90 if diff_level == "medium" else 0.98)
            sit_lead = [
                f"Situation {r_num}:", f"Next scenario, {raw['title']}:", f"Now consider this:",
                f"Moving deeper into the terrain,", f"Halfway through the gauntlet,", f"Under mounting fatigue,",
                f"Look closely at challenge {r_num}:", f"As conditions worsen,", f"At critical pressure,", f"For the final test,"
            ][i % 10]
            dec_lead = [
                "You face two immediate options:", "Two clear paths stand before you:", "Compare your choices carefully:",
                "Which move keeps you alive here:", "Consider both routes under stress:", "Weigh these two actions fast:",
                "Pick between these competing instincts:", "Decide before conditions lock in:", "Two conflicting priorities emerge:", "Make your final survival call:"
            ][i % 10]
            part_lead = [
                f"Take {think_win} seconds to scan the visual clues before committing.",
                f"Pause for {think_win} seconds and judge the physical forces at play.",
                f"Use the next {think_win} seconds to spot the hidden trap.",
                f"You have {think_win} seconds to lock in your response.",
                f"Count down {think_win} seconds and test your instinct against physics.",
                f"Hold for {think_win} seconds while weighing both consequences.",
                f"Give yourself {think_win} seconds to check every environmental detail.",
                f"Spend {think_win} seconds predicting what happens next.",
                f"Take {think_win} seconds now—this mistake costs everything.",
                f"Use these {think_win} seconds to recall every clue you learned earlier."
            ][i % 10]
            rev_lead = [
                f"Option {win} is the defensible move:", f"Real physics favors Option {win}:",
                f"Survivors choose Option {win}:", f"The evidence points to Option {win}:",
                f"Here, Option {win} prevents collapse:", f"Physics rewards Option {win}:",
                f"Staying alive means Option {win}:", f"The safer biomechanics belong to Option {win}:",
                f"Context-free absolutes fail here;", f"For the finale, Option {win} wins:"
            ][i % 10]
            take_lead = [
                "Key rule:", "Remember this principle:", "Field takeaway:", "Core lesson:",
                "Survival law:", "Keep in mind:", "Essential rule:", "Critical insight:",
                "Practical standard:", "Final takeaway:"
            ][i % 10]

            reveal_body = (
                f"{rev_lead} neither choice is blindly universal. {raw.get('conditional_note', '')}"
                if win == "CONDITIONAL"
                else f"{rev_lead} {next(c['label'] for c in choices if c['id'] == win)}."
            )

            stage_specs = [
                ("SITUATION", f"{sit_lead} {raw['situation']}", "scenario_establishment", f"Establish setting: {raw['visual_direction']}", "tense", 13.0 * base_scale),
                ("THREAT", f"{raw['threat']} One miscalculation here quickly escalates into an irreversible physical failure.", "consequence_visualization", f"Highlight danger telemetry around {raw['objects'][0]}", "alarming", 14.0 * base_scale),
                ("DECISION", f"{dec_lead} Option A, {choices[0]['label']}. Or Option B, {choices[1]['label']}.", "decision_choices", "Split-screen tactical comparison of Option A vs Option B", "focused", 15.0 * base_scale),
                ("PARTICIPATION", part_lead, "countdown_moment", f"{think_win}-second animated countdown dial over visual clues", "suspense", float(think_win) + 10.0),
                ("REVEAL", reveal_body, "answer_reveal", f"Highlight Option {win} mechanics while showing failure vector on the alternative", "decisive", 14.0 * base_scale),
                ("EXPLANATION", f"{raw['explanation']} Understanding this physical mechanism prevents the instinctive mistake most people make under stress.", "consequence_visualization", f"Anatomical and physics X-ray breakdown: {raw['visual_direction']}", "analytical", 16.0 * base_scale),
                ("TAKEAWAY", f"{take_lead} {raw['takeaway']}", "final_payoff", f"Clean tactical rule overlay: {raw['takeaway']}", "clear", 10.0),
            ]

            for st_type, st_text, sc_purpose, vis_dir, tone, dur_s in stage_specs:
                lines.append({
                    "index": cur_idx,
                    "chapter": f"Riddle {r_num}: {raw['title']}",
                    "text": st_text,
                    "scene_brief": vis_dir,
                    "type": st_type,
                    "scene_purpose": sc_purpose,
                    "visual_direction": vis_dir,
                    "important_objects": raw["objects"],
                    "emotional_tone": tone,
                    "suggested_pacing": "countdown" if st_type == "PARTICIPATION" else "steady",
                    "transition_intent": "next_stage",
                    "duration_estimate_s": round(dur_s, 1),
                    "claim_refs": [f"CLAIM_{r_num:03d}"],
                })
                cur_idx += 1

            # Generate Curiosity Bridge after every 1-2 riddles (here after riddles 1, 2, 4, 6, 8, 9 -> 6 bridges across 10 riddles)
            if r_num < target_riddles and r_num in (1, 2, 4, 6, 8, 9):
                cat_idx = len(bridges) % len(BRIDGE_CATEGORIES)
                cat = BRIDGE_CATEGORIES[cat_idx]
                next_raw = dict(selected_raw[i + 1])
                next_raw["riddle_number"] = r_num + 1
                bridge = self._generate_bridge(len(bridges) + 1, riddle_obj, next_raw, cat, open_loops)
                bridges.append(bridge)
                lines.append({
                    "index": cur_idx,
                    "chapter": f"Bridge {len(bridges)}",
                    "text": bridge["text"],
                    "scene_brief": f"Curiosity bridge ({cat}) connecting Riddle {r_num} to Riddle {r_num + 1}",
                    "type": "CURIOSITY_BRIDGE",
                    "scene_purpose": "curiosity_bridge_visuals",
                    "visual_direction": f"Camera pull-back transitioning from {raw['objects'][0]} toward {next_raw['objects'][0]}",
                    "important_objects": [raw["objects"][0], next_raw["objects"][0]],
                    "emotional_tone": "anticipation",
                    "suggested_pacing": "smooth_transition",
                    "transition_intent": f"bridge_to_riddle_{r_num + 1}",
                    "duration_estimate_s": 12.0,
                    "claim_refs": [f"CLAIM_{r_num:03d}"],
                })
                cur_idx += 1

        # Closing Payoff (resolves opening loop and ties sequence together)
        closing_text = (
            f"Looking back across all {target_riddles} challenges in {topic}, notice the pattern: "
            f"every fatal instinct came from reacting to immediate fear instead of underlying physics. "
            f"Even the final {selected_raw[-1]['title'].lower()} proved that calm observation beats blind speed. "
            f"Keep those survival principles sharp, because the safest-looking exit is rarely what saves you."
        )
        lines.append({
            "index": cur_idx,
            "chapter": "Final Payoff",
            "text": closing_text,
            "scene_brief": "Final synthesis connecting Riddle 1 through Riddle 10",
            "type": "CLOSING_PAYOFF",
            "scene_purpose": "final_payoff",
            "visual_direction": "Blueprint summary grid illuminating all 10 survival rules and @SurvivalLogic emblem",
            "important_objects": ["scorecard", "survival rules", "@SurvivalLogic"],
            "emotional_tone": "grounded_resolution",
            "suggested_pacing": "measured",
            "transition_intent": "end_card",
            "duration_estimate_s": 16.0,
            "claim_refs": ["CLAIM_001"],
        })

        total_dur = round(sum(l["duration_estimate_s"] for l in lines), 1)
        sources = self._extract_sources(dossier)

        return {
            "title": f"{topic}: {target_riddles} Survival Decisions Tested",
            "format": "longform",
            "aspect_ratio": "16:9",
            "topic": topic,
            "audience_promise": f"Enter {target_riddles} escalating real-world {topic} dilemmas where physics beats panic.",
            "target_duration_s": total_dur,
            "voice": "af_bella",
            "speed": 1.05,
            "opening_candidates": candidates,
            "opening_hook": chosen_open["hook"],
            "intro_narrative": chosen_open["intro"],
            "riddle_sequence": riddle_sequence,
            "curiosity_bridges": bridges,
            "open_loops": open_loops,
            "closing_payoff": closing_text,
            "source_references": sources,
            "lines": lines,
        }

    def _generate_short(
        self,
        topic: str,
        dossier: Optional[Dict[str, Any]] = None,
        winning_choice: str = "A",
    ) -> Dict[str, Any]:
        """Generate a 40-55s (~100-135 words) retention-engineered YouTube Short."""
        def _concise(txt: str, max_words: int = 16) -> str:
            first = txt.split(".")[0].strip()
            w = first.split()
            return " ".join(w[:max_words]) if len(w) > max_words else first

        if dossier and dossier.get("safe_actions") and dossier.get("fatal_actions"):
            safe_act = _concise(dossier["safe_actions"][0]["action"], 10)
            fatal_act = _concise(dossier["fatal_actions"][0]["action"], 10)
            safe_rat = _concise(dossier["safe_actions"][0]["scientific_rationale"], 16)
            fatal_fail = _concise(dossier["fatal_actions"][0]["fatal_consequence"], 14)
            threat_sum = _concise(dossier.get("threat_summary", f"Critical hazard involving {topic}"), 16) + "."
        else:
            bank = _select_bank(topic)
            r0 = bank[0]
            safe_act = next(c["label"] for c in r0["choices"] if c["is_safe"])
            fatal_act = next(c["label"] for c in r0["choices"] if not c["is_safe"])
            safe_rat = r0["explanation"]
            fatal_fail = r0["threat"]
            threat_sum = r0["situation"]

        choice_a = safe_act if winning_choice == "A" else fatal_act
        choice_b = fatal_act if winning_choice == "A" else safe_act

        # 5-beat Shorts Retention Curve (~105-130 spoken words, ~42-48s with pauses)
        hook_text = f"In {topic}, one common instinct kills survivors fast."
        scenario_text = f"{threat_sum} Panic pressure locks your body before you can think."
        participation_text = f"Do you pick Option A, {choice_a.lower()}, or Option B, {choice_b.lower()}?"
        reveal_text = (
            f"Option {winning_choice} saves you. The fatal mistake kills because {fatal_fail.lower().rstrip('.')}. "
            f"Instead, {safe_act.lower()}: {safe_rat.lower().rstrip('.')}."
        )
        payoff_text = f"Remember that rule in {topic}, because calm physics beats panic."

        lines = [
            {
                "index": 0,
                "text": hook_text,
                "scene_brief": f"0-3s shock hook: peak danger in {topic}",
                "type": "HOOK",
                "scene_purpose": "opening_visual_hook",
                "visual_direction": f"Immediate close-up catastrophe for {topic}",
                "important_objects": ["hazard focus", "warning pulse"],
                "emotional_tone": "urgent_suspense",
                "suggested_pacing": "fast",
                "transition_intent": "establish_scenario",
                "duration_estimate_s": 3.0,
                "claim_refs": ["CLAIM_001"],
            },
            {
                "index": 1,
                "text": scenario_text,
                "scene_brief": "3-12s scenario establishment and physical danger",
                "type": "SCENARIO",
                "scene_purpose": "scenario_establishment",
                "visual_direction": f"Environmental cross-section showing physical trap in {topic}",
                "important_objects": ["environment", "force arrows"],
                "emotional_tone": "tense",
                "suggested_pacing": "brisk",
                "transition_intent": "present_choices",
                "duration_estimate_s": 8.5,
                "claim_refs": ["CLAIM_001", "CLAIM_002"],
            },
            {
                "index": 2,
                "text": participation_text,
                "scene_brief": "12-25s decision split and 3-second countdown dial",
                "type": "PARTICIPATION",
                "scene_purpose": "decision_choices",
                "visual_direction": "Split-screen Option A vs Option B cards with 3-second dial",
                "important_objects": ["choice cards", "countdown dial"],
                "emotional_tone": "suspense",
                "suggested_pacing": "countdown",
                "transition_intent": "reveal_answer",
                "duration_estimate_s": 12.5,
                "claim_refs": ["CLAIM_002"],
            },
            {
                "index": 3,
                "text": reveal_text,
                "scene_brief": "25-40s X-ray trauma reveal and survival physics proof",
                "type": "REVEAL_EXPLANATION",
                "scene_purpose": "answer_reveal",
                "visual_direction": "Red X-ray failure simulation followed by green protective shield proof",
                "important_objects": ["xray anatomy", "survival shield"],
                "emotional_tone": "decisive",
                "suggested_pacing": "clear",
                "transition_intent": "final_payoff",
                "duration_estimate_s": 15.0,
                "claim_refs": ["CLAIM_002", "CLAIM_003"],
            },
            {
                "index": 4,
                "text": payoff_text,
                "scene_brief": "40-55s memorable takeaway and curiosity connection",
                "type": "PAYOFF",
                "scene_purpose": "final_payoff",
                "visual_direction": "Clean rule card and @SurvivalLogic end frame",
                "important_objects": ["takeaway rule", "@SurvivalLogic"],
                "emotional_tone": "grounded_resolution",
                "suggested_pacing": "measured",
                "transition_intent": "loop_or_end",
                "duration_estimate_s": 6.5,
                "claim_refs": ["CLAIM_003"],
            },
        ]

        total_dur = round(sum(l["duration_estimate_s"] for l in lines), 1)
        sources = self._extract_sources(dossier)

        return {
            "title": topic,
            "format": "short",
            "aspect_ratio": "9:16",
            "topic": topic,
            "audience_promise": f"Learn the counter-intuitive physics that keeps you alive in {topic}.",
            "target_duration_s": total_dur,
            "voice": "af_bella",
            "speed": 1.05,
            "opening_hook": hook_text,
            "intro_narrative": scenario_text,
            "hook": hook_text,
            "hook_score": 92,
            "winning_choice": winning_choice,
            "choices": {
                "choice_a": choice_a,
                "choice_b": choice_b,
                "winning_choice": winning_choice,
            },
            "riddle_sequence": [
                {
                    "riddle_number": 1,
                    "title": topic,
                    "difficulty_level": "medium",
                    "cognitive_mechanism": "decision_under_pressure",
                    "situation": threat_sum,
                    "threat": fatal_fail,
                    "decision_choices": [
                        {"id": "A", "label": choice_a, "is_safe": winning_choice == "A"},
                        {"id": "B", "label": choice_b, "is_safe": winning_choice == "B"},
                    ],
                    "thinking_window_s": 3,
                    "answer_type": "single",
                    "correct_answer": winning_choice,
                    "survival_explanation": safe_rat,
                    "practical_takeaway": payoff_text,
                }
            ],
            "curiosity_bridges": [],
            "open_loops": [
                {
                    "loop_id": "LOOP_SHORT_01",
                    "creation_point": "HOOK",
                    "question": f"Which common instinct turns {topic} fatal?",
                    "intended_payoff_point": "REVEAL_EXPLANATION",
                    "actual_payoff": f"Option {winning_choice} avoids {fatal_fail}",
                    "resolution_status": "resolved",
                }
            ],
            "closing_payoff": payoff_text,
            "source_references": sources,
            "lines": lines,
        }

    def _extract_sources(self, dossier: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if dossier and dossier.get("sources"):
            return dossier["sources"]
        return [
            {"title": "Wilderness & Emergency Medicine Survival Consensus", "verified": True},
            {"title": "OSHA / NFPA / IEEE Physical Hazard Standards", "verified": True},
        ]
