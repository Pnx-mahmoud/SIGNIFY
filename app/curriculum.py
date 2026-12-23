"""
ASL Curriculum and Dictionary for the Smart Learning Platform.
Supports complete Alphabet (A-Z), Basic Digits (0-9), Tens (10-99), Hundreds (100-999),
Thousands and Millions (1,000+), Decimal Place Values, and Conversational Words.
Every sign includes comprehensive visual education guides, formation checklists, and step-by-step instructions.
"""

from typing import List, Dict, Any, Optional

ASL_SIGNS: List[Dict[str, Any]] = [
    # =========================================================================
    # 1. ALPHABET: COMPLETE A TO Z (26 SIGNS)
    # =========================================================================
    {
        "id": "asl_a",
        "name": "Letter A",
        "symbol": "A",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Make a fist with four fingers curled tightly into the palm, with the thumb resting upright alongside the index finger.",
        "hand_orientation": "Palm facing forward, knuckles pointing upwards, thumb resting alongside index finger.",
        "movement": "None (Static hold).",
        "common_errors": "Tucking thumb across the fingers (which is 'S') instead of alongside.",
        "tips": "Keep thumb straight against the side of your index finger.",
        "visual_guide": {
            "handshape_name": "Vertical Fist with Thumb Alongside",
            "palm_facing": "Forward (toward conversational partner)",
            "checklist": [
                {"label": "Thumb", "detail": "Resting upright along the outer side of index finger", "type": "key"},
                {"label": "Fingers", "detail": "All 4 fingers curled tightly into palm", "type": "curled"},
                {"label": "Wrist", "detail": "Straight, upright, knuckles pointing up", "type": "orientation"}
            ],
            "steps": [
                "Curl all four fingers firmly into your palm.",
                "Rest your thumb upright alongside your index finger.",
                "Turn hand so your palm faces forward."
            ],
            "dont_confuse_with": "Letter S (In 'A', thumb is beside index; in 'S', thumb is folded ACROSS fingers)."
        }
    },
    {
        "id": "asl_b",
        "name": "Letter B",
        "symbol": "B",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Hold four fingers straight up pressed closely together, with the thumb folded across the palm.",
        "hand_orientation": "Palm facing forward, four fingers vertical, thumb tucked over palm.",
        "movement": "None (Static hold).",
        "common_errors": "Leaving space between fingers (looks like 4) or letting thumb stick out.",
        "tips": "Glue the four fingers together firmly.",
        "visual_guide": {
            "handshape_name": "Flat Hand (Four Fingers Glued)",
            "palm_facing": "Forward (toward conversational partner)",
            "checklist": [
                {"label": "Fingers", "detail": "Index, middle, ring, pinky extended and glued together", "type": "extended"},
                {"label": "Thumb", "detail": "Tucked snugly across the center of your palm", "type": "folded"},
                {"label": "Spread", "detail": "Zero gap between fingers (gaps look like the number 4)", "type": "key"}
            ],
            "steps": [
                "Extend all four fingers straight up.",
                "Press fingers firmly together with no spaces.",
                "Fold thumb horizontally across your palm."
            ],
            "dont_confuse_with": "Digit 4 (In 'B', fingers are glued tight; in '4', fingers are spread apart)."
        }
    },
    {
        "id": "asl_c",
        "name": "Letter C",
        "symbol": "C",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Curved hand forming a 'C' shape with thumb and all four fingers curving toward each other.",
        "hand_orientation": "Palm facing sideways/forward showing the curved open arc.",
        "movement": "None (Static hold).",
        "common_errors": "Closing fingers completely into an 'O'.",
        "tips": "Imagine holding a cylindrical drinking cup.",
        "visual_guide": {
            "handshape_name": "Curved Open Cup Arc",
            "palm_facing": "Sideways / 45-degree angle",
            "checklist": [
                {"label": "Curvature", "detail": "Fingers and thumb form a smooth semicircular C shape", "type": "key"},
                {"label": "Gap", "detail": "Leave clear 1.5–2 inch opening between thumb and fingertips", "type": "spacing"},
                {"label": "Wrist", "detail": "Neutral, relaxed at chest height", "type": "orientation"}
            ],
            "steps": [
                "Curve all four fingers downward slightly.",
                "Curve thumb upward toward fingertips.",
                "Maintain open gap matching the letter 'C'."
            ],
            "dont_confuse_with": "Letter O (Letter C has an open gap; Letter O fingertips touch thumb tip)."
        }
    },
    {
        "id": "asl_d",
        "name": "Letter D",
        "symbol": "D",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index finger extended vertically, while middle, ring, and pinky curl down to touch the thumb tip.",
        "hand_orientation": "Palm facing forward, index pointing straight up, rounded loop below.",
        "movement": "None (Static hold).",
        "common_errors": "Extending index and middle fingers together (which is 'K' or 'V').",
        "tips": "Only the index finger points up; the other 3 fingers touch the thumb pad.",
        "visual_guide": {
            "handshape_name": "Index Pointer with Lower Finger Loop",
            "palm_facing": "Forward toward conversational partner",
            "checklist": [
                {"label": "Index", "detail": "Only index finger points straight upward", "type": "extended"},
                {"label": "Loop", "detail": "Tips of middle, ring, and pinky touch thumb tip", "type": "key"},
                {"label": "Alignment", "detail": "Index finger remains rigid and vertical", "type": "orientation"}
            ],
            "steps": [
                "Extend index finger straight into the air.",
                "Curl middle, ring, and pinky down to meet your thumb tip.",
                "Form a visible circular loop below the vertical index finger."
            ],
            "dont_confuse_with": "Letter F (In 'D', middle/ring/pinky touch thumb; in 'F', index touches thumb while other 3 extend up)."
        }
    },
    {
        "id": "asl_e",
        "name": "Letter E",
        "symbol": "E",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "All four fingertips curled down tightly, resting directly on top of the thumb folded across the palm.",
        "hand_orientation": "Palm facing forward, fingertips resting on horizontal thumb.",
        "movement": "None (Static hold).",
        "common_errors": "Letting thumb stick out or curling fingers past the thumb into the palm.",
        "tips": "Rest all 4 fingernails directly on the edge of your thumb.",
        "visual_guide": {
            "handshape_name": "Clawed Shelf on Thumb",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Contact", "detail": "Fingertips rest directly on top of thumb pad", "type": "key"},
                {"label": "Thumb", "detail": "Folded tightly horizontally under the fingertips", "type": "folded"},
                {"label": "Wrist", "detail": "Upright and steady", "type": "orientation"}
            ],
            "steps": [
                "Fold your thumb horizontally across your palm.",
                "Bend all four fingers at the knuckles.",
                "Place all four fingertips directly on top of the thumb."
            ],
            "dont_confuse_with": "Letter O (Letter E has bent fingertips on thumb; Letter O forms an open round circle)."
        }
    },
    {
        "id": "asl_f",
        "name": "Letter F",
        "symbol": "F",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index finger and thumb touch tips forming an 'OK' circle, with middle, ring, and pinky fingers extended and spread up.",
        "hand_orientation": "Palm facing forward, 3 fingers standing up spread apart.",
        "movement": "None (Static hold).",
        "common_errors": "Confusing with Letter D (which has index pointing up).",
        "tips": "Think of the universal 'OK' hand sign.",
        "visual_guide": {
            "handshape_name": "OK Pinch with 3 Spread Fingers",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Pinch", "detail": "Index finger and thumb touch tips forming a circle", "type": "key"},
                {"label": "Upper 3", "detail": "Middle, ring, and pinky extended and fanned upward", "type": "extended"},
                {"label": "Spread", "detail": "Spaces visible between middle, ring, and pinky", "type": "spacing"}
            ],
            "steps": [
                "Touch your thumb tip to your index fingertip.",
                "Extend your middle, ring, and pinky fingers straight up.",
                "Fan the three standing fingers apart slightly."
            ],
            "dont_confuse_with": "Letter D (In 'F', index touches thumb; in 'D', index points up and middle/ring/pinky touch thumb)."
        }
    },
    {
        "id": "asl_g",
        "name": "Letter G",
        "symbol": "G",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index finger and thumb extended horizontally parallel to each other, pointing sideways, like a small horizontal pinch.",
        "hand_orientation": "Palm facing inward toward your chest, index pointing horizontally to the side.",
        "movement": "None (Static hold).",
        "common_errors": "Pointing index finger upward instead of horizontally.",
        "tips": "Imagine measuring a small horizontal object between thumb and index.",
        "visual_guide": {
            "handshape_name": "Horizontal Parallel Pinch",
            "palm_facing": "Inward toward signer's body",
            "checklist": [
                {"label": "Index", "detail": "Pointing horizontally across body", "type": "extended"},
                {"label": "Thumb", "detail": "Parallel to index finger about 1 inch apart", "type": "key"},
                {"label": "Other 3", "detail": "Middle, ring, and pinky curled into palm", "type": "curled"}
            ],
            "steps": [
                "Make a fist, then point index finger horizontally to the side.",
                "Extend thumb parallel to index finger.",
                "Turn hand so palm faces inward toward your chest."
            ],
            "dont_confuse_with": "Letter H (In 'G', only index points out; in 'H', both index and middle point out together)."
        }
    },
    {
        "id": "asl_h",
        "name": "Letter H",
        "symbol": "H",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index and middle fingers extended horizontally together pointing sideways, thumb tucked under middle finger.",
        "hand_orientation": "Palm facing inward toward chest, two fingers horizontal and glued together.",
        "movement": "None (Static hold).",
        "common_errors": "Separating index and middle fingers, or pointing them straight up.",
        "tips": "Like Letter G, but with index and middle fingers glued together pointing sideways.",
        "visual_guide": {
            "handshape_name": "Horizontal Two-Finger Blade",
            "palm_facing": "Inward toward body",
            "checklist": [
                {"label": "Two Fingers", "detail": "Index and middle fingers extended together with zero gap", "type": "extended"},
                {"label": "Thumb", "detail": "Tucked alongside or beneath middle finger", "type": "folded"},
                {"label": "Direction", "detail": "Pointing horizontally to the side", "type": "orientation"}
            ],
            "steps": [
                "Extend index and middle fingers straight out.",
                "Glue index and middle fingers firmly together.",
                "Point both fingers horizontally with palm facing your chest."
            ],
            "dont_confuse_with": "Letter U (Letter U points straight UP; Letter H points SIDEWAYS horizontally)."
        }
    },
    {
        "id": "asl_i",
        "name": "Letter I",
        "symbol": "I",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Pinky finger extended straight up into the air, with other three fingers curled into a fist and thumb folded over them.",
        "hand_orientation": "Palm facing forward, single pinky finger standing upright.",
        "movement": "None (Static hold).",
        "common_errors": "Letting thumb stick out (which makes 'Y' instead of 'I').",
        "tips": "Keep thumb tucked over the curled fingers so only the pinky stands.",
        "visual_guide": {
            "handshape_name": "Upright Pinky Pointer",
            "palm_facing": "Forward toward partner",
            "checklist": [
                {"label": "Pinky", "detail": "Only pinky extended straight up", "type": "extended"},
                {"label": "Thumb", "detail": "Folded securely across curled middle fingers", "type": "folded"},
                {"label": "Fist", "detail": "Index, middle, and ring fingers tightly closed", "type": "curled"}
            ],
            "steps": [
                "Make a closed fist.",
                "Extend your pinky finger straight upward.",
                "Ensure thumb is tucked firmly over your knuckles."
            ],
            "dont_confuse_with": "Letter Y (In 'I', thumb is folded; in 'Y', thumb is extended outward with pinky)."
        }
    },
    {
        "id": "asl_j",
        "name": "Letter J",
        "symbol": "J",
        "type": "dynamic",
        "category": "alphabet",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Start with the Letter I handshape (pinky up), then trace a 'J' curve in the air, ending with palm facing you.",
        "hand_orientation": "Starts palm facing forward, twists inward during the downward hook motion.",
        "movement": "Dynamic stroke: Dip downward and hook upward like the letter 'J'.",
        "common_errors": "Moving the whole arm instead of tracing with a fluid wrist motion.",
        "tips": "Trace the letter 'J' in the air with your pinky tip.",
        "visual_guide": {
            "handshape_name": "Pinky 'J' Trajectory Hook",
            "palm_facing": "Forward at start, rotates inward during stroke",
            "checklist": [
                {"label": "Handshape", "detail": "Hold pinky upright (Letter I handshape)", "type": "key"},
                {"label": "Motion Path", "detail": "Move downward then curve smoothly up into a hook", "type": "motion"},
                {"label": "Wrist Rotation", "detail": "Twist wrist inward toward body at bottom of hook", "type": "orientation"}
            ],
            "steps": [
                "Form the Letter I handshape (pinky up).",
                "Move pinky downward in a straight vertical line.",
                "Curve outward and upward like the bottom hook of a 'J'."
            ],
            "dont_confuse_with": "Letter I (Letter I is stationary; Letter J traces a dynamic curving hook)."
        }
    },
    {
        "id": "asl_k",
        "name": "Letter K",
        "symbol": "K",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Intermediate",
        "target_hold_sec": 1.0,
        "description": "Index finger extended vertically, middle finger angled slightly forward, and thumb tip resting between them against the middle knuckle.",
        "hand_orientation": "Palm facing forward, index pointing up, thumb tucked between index and middle.",
        "movement": "None (Static hold).",
        "common_errors": "Confusing with Letter V (Letter V has thumb folded across ring finger, not between fingers).",
        "tips": "Your thumb tip props up the middle finger.",
        "visual_guide": {
            "handshape_name": "Index Up, Middle Forward, Thumb Propped",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Index", "detail": "Extended straight up vertically", "type": "extended"},
                {"label": "Middle", "detail": "Extended and angled forward about 45 degrees", "type": "key"},
                {"label": "Thumb", "detail": "Tucked between index and middle, resting on middle finger joint", "type": "folded"}
            ],
            "steps": [
                "Make a peace sign (V-shape) with index and middle fingers.",
                "Angle middle finger slightly forward.",
                "Place your thumb tip between the two fingers resting on the middle finger knuckle."
            ],
            "dont_confuse_with": "Letter P (Letter P is the exact same handshape as K, but pointed DOWNWARD)."
        }
    },
    {
        "id": "asl_l",
        "name": "Letter L",
        "symbol": "L",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index finger pointing straight up and thumb extended out horizontally at a 90-degree angle, forming an 'L' shape.",
        "hand_orientation": "Palm facing forward, index finger vertical, thumb extended horizontally.",
        "movement": "None (Static hold).",
        "common_errors": "Tilting the hand so the 'L' is not oriented upright.",
        "tips": "Your hand literally makes the capital letter 'L'.",
        "visual_guide": {
            "handshape_name": "Classic Right-Angle 'L'",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Index", "detail": "Points straight up to the ceiling", "type": "extended"},
                {"label": "Thumb", "detail": "Sticks straight out sideways at 90 degrees", "type": "extended"},
                {"label": "Fingers", "detail": "Middle, ring, and pinky curled into palm", "type": "curled"}
            ],
            "steps": [
                "Curl middle, ring, and pinky fingers tightly into your palm.",
                "Point index finger straight up.",
                "Extend thumb straight out to the side at a 90-degree angle."
            ],
            "dont_confuse_with": "Letter G (Letter G points sideways horizontally; Letter L points straight UP)."
        }
    },
    {
        "id": "asl_m",
        "name": "Letter M",
        "symbol": "M",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Intermediate",
        "target_hold_sec": 1.0,
        "description": "Thumb tucked underneath the first three fingers (index, middle, ring), with only pinky curled on the side.",
        "hand_orientation": "Palm facing forward, three knuckles visible resting over the thumb.",
        "movement": "None (Static hold).",
        "common_errors": "Tucking thumb under only two fingers (which is 'N').",
        "tips": "Three fingers drape over the thumb for 'M' (think of M's three vertical strokes).",
        "visual_guide": {
            "handshape_name": "Three Fingers Draped Over Thumb",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Three Fingers", "detail": "Index, middle, and ring curled over top of thumb", "type": "key"},
                {"label": "Thumb", "detail": "Tucked under index, middle, and ring fingers", "type": "folded"},
                {"label": "Pinky", "detail": "Curled into palm on outside of thumb", "type": "curled"}
            ],
            "steps": [
                "Place thumb across the palm.",
                "Fold index, middle, and ring fingers over your thumb.",
                "Keep pinky tucked into the palm."
            ],
            "dont_confuse_with": "Letter N (Letter M has 3 fingers over thumb; Letter N has only 2 fingers over thumb)."
        }
    },
    {
        "id": "asl_n",
        "name": "Letter N",
        "symbol": "N",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Intermediate",
        "target_hold_sec": 1.0,
        "description": "Thumb tucked underneath the first two fingers (index and middle), with ring and pinky curled into palm.",
        "hand_orientation": "Palm facing forward, two knuckles visible resting over the thumb.",
        "movement": "None (Static hold).",
        "common_errors": "Tucking thumb under three fingers (which is 'M').",
        "tips": "Two fingers drape over the thumb for 'N' (think of N's two vertical strokes).",
        "visual_guide": {
            "handshape_name": "Two Fingers Draped Over Thumb",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Two Fingers", "detail": "Index and middle curled over top of thumb", "type": "key"},
                {"label": "Thumb", "detail": "Tucked under index and middle fingers", "type": "folded"},
                {"label": "Ring & Pinky", "detail": "Curled into palm beside the thumb", "type": "curled"}
            ],
            "steps": [
                "Place thumb across palm.",
                "Fold index and middle fingers over your thumb.",
                "Keep ring and pinky fingers curled into palm."
            ],
            "dont_confuse_with": "Letter M (In 'N', 2 fingers over thumb; in 'M', 3 fingers over thumb)."
        }
    },
    {
        "id": "asl_o",
        "name": "Letter O",
        "symbol": "O",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "All fingertips curl down to meet the tip of the thumb, forming a closed, circular 'O' shape.",
        "hand_orientation": "Palm facing forward or slightly angled to show the circular loop.",
        "movement": "None (Static hold).",
        "common_errors": "Leaving a gap between thumb and fingers (which is 'C').",
        "tips": "Make a complete round circle with your hand.",
        "visual_guide": {
            "handshape_name": "Closed Circular 'O' Loop",
            "palm_facing": "Forward / 45-degree angle",
            "checklist": [
                {"label": "Loop", "detail": "All four fingertips touch thumb tip forming a closed circle", "type": "key"},
                {"label": "Roundness", "detail": "Fingers curved smoothly without flat angles", "type": "curvature"},
                {"label": "Opening", "detail": "Interior of the circle is clearly visible", "type": "orientation"}
            ],
            "steps": [
                "Curve all four fingers down toward thumb.",
                "Touch all four fingertips to your thumb tip.",
                "Form an open, circular 'O' window."
            ],
            "dont_confuse_with": "Letter C (Letter O is closed touching tips; Letter C has a wide open gap)."
        }
    },
    {
        "id": "asl_p",
        "name": "Letter P",
        "symbol": "P",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Intermediate",
        "target_hold_sec": 1.0,
        "description": "Same handshape as Letter K (index up, middle angled, thumb between), but oriented pointing downward.",
        "hand_orientation": "Palm facing inward, index finger pointing toward the floor, middle finger angled down.",
        "movement": "None (Static hold).",
        "common_errors": "Pointing fingers upward (which makes 'K' instead of 'P').",
        "tips": "Form Letter K, then drop your wrist so fingers point down.",
        "visual_guide": {
            "handshape_name": "Downward Pointing 'K' Handshape",
            "palm_facing": "Inward toward floor / signer",
            "checklist": [
                {"label": "Downward", "detail": "Index finger points down toward floor", "type": "orientation"},
                {"label": "Middle", "detail": "Middle finger angled forward and downward", "type": "key"},
                {"label": "Thumb", "detail": "Rests against middle finger joint", "type": "folded"}
            ],
            "steps": [
                "Form the Letter K handshape with index, middle, and thumb.",
                "Tilt wrist downward so index finger points toward the ground.",
                "Keep middle finger angled forward."
            ],
            "dont_confuse_with": "Letter K (Letter K points UP; Letter P points DOWN)."
        }
    },
    {
        "id": "asl_q",
        "name": "Letter Q",
        "symbol": "Q",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Intermediate",
        "target_hold_sec": 1.0,
        "description": "Same handshape as Letter G (index and thumb parallel), but oriented pointing downward toward the floor.",
        "hand_orientation": "Palm facing downward, index and thumb pointing down.",
        "movement": "None (Static hold).",
        "common_errors": "Pointing fingers horizontally (which is 'G').",
        "tips": "Form Letter G, then rotate your wrist so index and thumb point straight down.",
        "visual_guide": {
            "handshape_name": "Downward Pointing Pinch",
            "palm_facing": "Downward toward floor",
            "checklist": [
                {"label": "Index & Thumb", "detail": "Extended parallel about 1 inch apart pointing down", "type": "key"},
                {"label": "Direction", "detail": "Both fingers point toward ground", "type": "orientation"},
                {"label": "Other 3", "detail": "Curled into palm", "type": "curled"}
            ],
            "steps": [
                "Form the Letter G handshape (index and thumb extended).",
                "Point index finger and thumb straight down toward the floor.",
                "Keep palm facing downward."
            ],
            "dont_confuse_with": "Letter G (Letter G points sideways horizontally; Letter Q points straight DOWN)."
        }
    },
    {
        "id": "asl_r",
        "name": "Letter R",
        "symbol": "R",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index and middle fingers extended straight up and crossed over each other like 'fingers crossed' for good luck.",
        "hand_orientation": "Palm facing forward, index and middle fingers crossed vertically.",
        "movement": "None (Static hold).",
        "common_errors": "Crossing fingers loosely or keeping them separated (which makes 'V').",
        "tips": "Cross middle finger over index finger for good luck.",
        "visual_guide": {
            "handshape_name": "Crossed Index and Middle Fingers",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Cross", "detail": "Middle finger crossed over behind index finger", "type": "key"},
                {"label": "Upright", "detail": "Both fingers held high and vertical", "type": "extended"},
                {"label": "Thumb", "detail": "Folded across ring and pinky fingers", "type": "folded"}
            ],
            "steps": [
                "Extend index and middle fingers straight up.",
                "Cross middle finger tightly over index finger.",
                "Curl ring and pinky fingers, holding them with thumb."
            ],
            "dont_confuse_with": "Letter V (In 'R', fingers are crossed; in 'V', fingers are open and spread in a peace sign)."
        }
    },
    {
        "id": "asl_s",
        "name": "Letter S",
        "symbol": "S",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Make a tight fist with all four fingers curled, with the thumb folded across the front of the fingers.",
        "hand_orientation": "Palm facing forward, thumb resting horizontally across the front of the curled knuckles.",
        "movement": "None (Static hold).",
        "common_errors": "Leaving thumb alongside index finger (which makes 'A' instead of 'S').",
        "tips": "Thumb crosses OVER the front of your fingers like closing a lock.",
        "visual_guide": {
            "handshape_name": "Fist with Thumb Across Front",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Thumb", "detail": "Folded horizontally ACROSS the curled fingers", "type": "key"},
                {"label": "Fist", "detail": "All four fingers curled tightly into palm", "type": "curled"},
                {"label": "Knuckles", "detail": "Facing forward toward partner", "type": "orientation"}
            ],
            "steps": [
                "Curl all four fingers into a tight fist.",
                "Fold your thumb horizontally across the front of your curled fingers.",
                "Face knuckles forward."
            ],
            "dont_confuse_with": "Letter A (In 'S', thumb is across the fingers; in 'A', thumb is resting upright beside index)."
        }
    },
    {
        "id": "asl_t",
        "name": "Letter T",
        "symbol": "T",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Make a fist with thumb tucked between index and middle fingers, so the thumb tip peeks out between knuckles.",
        "hand_orientation": "Palm facing forward, thumb sticking up between index and middle finger knuckles.",
        "movement": "None (Static hold).",
        "common_errors": "Tucking thumb under three fingers (M) or two fingers (N).",
        "tips": "Thumb peeks out between index and middle (think 'T' for thumb poking through).",
        "visual_guide": {
            "handshape_name": "Thumb Tucked Between Index & Middle",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Thumb Tip", "detail": "Peeking out between index and middle finger knuckles", "type": "key"},
                {"label": "Index", "detail": "Curled over top of the thumb", "type": "curled"},
                {"label": "Remaining", "detail": "Middle, ring, and pinky curled into palm", "type": "curled"}
            ],
            "steps": [
                "Make a fist.",
                "Slip your thumb between your index and middle finger.",
                "Let the thumb tip poke out just above the index finger knuckle."
            ],
            "dont_confuse_with": "Letter A or S (In 'T', thumb is wedged between index and middle knuckles)."
        }
    },
    {
        "id": "asl_u",
        "name": "Letter U",
        "symbol": "U",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index and middle fingers extended straight up pressed tightly together, with ring and pinky curled into palm.",
        "hand_orientation": "Palm facing forward, two fingers vertical with zero gap between them.",
        "movement": "None (Static hold).",
        "common_errors": "Separating fingers (which makes 'V' instead of 'U').",
        "tips": "Glue index and middle fingers together pointing up.",
        "visual_guide": {
            "handshape_name": "Two Vertical Glued Fingers",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Glued", "detail": "Index and middle fingers held together with zero gap", "type": "key"},
                {"label": "Vertical", "detail": "Both fingers pointing straight up", "type": "extended"},
                {"label": "Thumb", "detail": "Folded across ring and pinky fingers", "type": "folded"}
            ],
            "steps": [
                "Extend index and middle fingers straight up.",
                "Press index and middle fingers firmly together.",
                "Fold thumb over ring and pinky fingers."
            ],
            "dont_confuse_with": "Letter V (In 'U', fingers are pressed together; in 'V', fingers are spread open)."
        }
    },
    {
        "id": "asl_v",
        "name": "Letter V",
        "symbol": "V",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index and middle fingers extended straight up and spread apart in a peace sign, ring and pinky curled into palm.",
        "hand_orientation": "Palm facing forward, fingers forming a 'V' peace sign.",
        "movement": "None (Static hold).",
        "common_errors": "Pressing fingers together (which is 'U').",
        "tips": "Think of the universal peace sign.",
        "visual_guide": {
            "handshape_name": "Peace Sign 'V' Spread",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Spread", "detail": "Clear space between index and middle fingers forming a V", "type": "key"},
                {"label": "Extended", "detail": "Both fingers straight and vertical", "type": "extended"},
                {"label": "Thumb", "detail": "Holding ring and pinky fingers down", "type": "folded"}
            ],
            "steps": [
                "Extend index and middle fingers straight up.",
                "Spread them apart into a 'V' shape.",
                "Hold ring and pinky fingers down with thumb."
            ],
            "dont_confuse_with": "Letter U (Letter U fingers are touching; Letter V fingers are spread)."
        }
    },
    {
        "id": "asl_w",
        "name": "Letter W",
        "symbol": "W",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index, middle, and ring fingers extended and spread apart forming a 'W', thumb holding pinky down.",
        "hand_orientation": "Palm facing forward, three vertical spread fingers.",
        "movement": "None (Static hold).",
        "common_errors": "Confusing with Digit 6 (Digit 6 has thumb touching pinky, but palm can be oriented differently).",
        "tips": "Three standing fingers form the 3 points of 'W'.",
        "visual_guide": {
            "handshape_name": "Three-Finger 'W' Fan",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Three Fingers", "detail": "Index, middle, and ring fingers extended and spread", "type": "extended"},
                {"label": "Pinky", "detail": "Held down against palm by the thumb", "type": "key"},
                {"label": "Spread", "detail": "Equal spacing between all 3 standing fingers", "type": "spacing"}
            ],
            "steps": [
                "Extend index, middle, and ring fingers straight up.",
                "Spread all three fingers evenly.",
                "Hold pinky down with your thumb."
            ],
            "dont_confuse_with": "Digit 3 (In ASL Digit 3, thumb, index, and middle extend; in 'W', index, middle, and ring extend)."
        }
    },
    {
        "id": "asl_x",
        "name": "Letter X",
        "symbol": "X",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index finger bent into a curved hook (like Captain Hook's hook), other fingers curled into a fist.",
        "hand_orientation": "Palm facing sideways or forward, curved index finger pointing up/forward.",
        "movement": "None (Static hold).",
        "common_errors": "Curling index finger completely into the palm instead of a hook.",
        "tips": "Make a pirate's hook with your index finger.",
        "visual_guide": {
            "handshape_name": "Index Finger Hook",
            "palm_facing": "Forward / slightly sideways",
            "checklist": [
                {"label": "Hook", "detail": "Index finger bent into a distinct curved hook", "type": "key"},
                {"label": "Other 3", "detail": "Middle, ring, and pinky curled into palm", "type": "curled"},
                {"label": "Thumb", "detail": "Tucked alongside the curled fingers", "type": "folded"}
            ],
            "steps": [
                "Make a closed fist.",
                "Lift index finger and bend it halfway into a curved hook.",
                "Keep thumb tucked against middle finger."
            ],
            "dont_confuse_with": "Digit 1 (In '1', index is straight; in 'X', index is distinctly hooked)."
        }
    },
    {
        "id": "asl_y",
        "name": "Letter Y",
        "symbol": "Y",
        "type": "static",
        "category": "alphabet",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Thumb and pinky finger extended outward while index, middle, and ring fingers are curled into palm (like a shaka / hang loose sign).",
        "hand_orientation": "Palm facing forward or slightly inward, thumb and pinky extended to maximum span.",
        "movement": "None (Static hold).",
        "common_errors": "Curling thumb (which makes 'I').",
        "tips": "Think of the 'hang loose' / shaka sign.",
        "visual_guide": {
            "handshape_name": "Thumb and Pinky Horns (Shaka)",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Thumb", "detail": "Extended fully out to the side", "type": "extended"},
                {"label": "Pinky", "detail": "Extended fully out to opposite side", "type": "extended"},
                {"label": "Middle 3", "detail": "Index, middle, and ring curled flat against palm", "type": "curled"}
            ],
            "steps": [
                "Make a closed fist.",
                "Extend thumb straight out to the side.",
                "Extend pinky straight out to opposite side."
            ],
            "dont_confuse_with": "Letter I (Letter I only extends pinky; Letter Y extends both thumb AND pinky)."
        }
    },
    {
        "id": "asl_z",
        "name": "Letter Z",
        "symbol": "Z",
        "type": "dynamic",
        "category": "alphabet",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "With index finger pointing forward, trace a capital 'Z' in the air: horizontal line across, diagonal down, horizontal line across.",
        "hand_orientation": "Palm facing forward/inward, index pointing forward.",
        "movement": "Dynamic stroke: Trace a 'Z' in space (across, diagonal down, across).",
        "common_errors": "Tracing too small or moving the whole body instead of a crisp wrist gesture.",
        "tips": "Like Zorro drawing a 'Z' with a sword.",
        "visual_guide": {
            "handshape_name": "Index Finger 'Z' Trajectory Stroke",
            "palm_facing": "Forward / toward partner",
            "checklist": [
                {"label": "Index", "detail": "Extended like a pencil pointer", "type": "key"},
                {"label": "Stroke 1", "detail": "Move horizontally from left to right", "type": "motion"},
                {"label": "Stroke 2 & 3", "detail": "Slash diagonally down-left, then horizontally right", "type": "motion"}
            ],
            "steps": [
                "Point index finger forward (like a pencil).",
                "Draw a horizontal line in the air from left to right.",
                "Slash diagonally down and to the left.",
                "Finish with a horizontal line to the right."
            ],
            "dont_confuse_with": "Digit 1 (Digit 1 is static; Letter Z dynamically traces the 3-stroke letter Z in space)."
        }
    },

    # =========================================================================
    # 2. BASIC DIGITS: 0 TO 9 (10 SIGNS)
    # =========================================================================
    {
        "id": "asl_0",
        "name": "Digit 0",
        "symbol": "0",
        "type": "static",
        "category": "digits",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Form an oval or circle with all four fingertips touching the thumb tip, representing the digit 0.",
        "hand_orientation": "Palm facing forward, oval loop visible.",
        "movement": "None (Static hold).",
        "common_errors": "Making it completely round like Letter O (Digit 0 is typically slightly more oval/elongated).",
        "tips": "Fingers curve down to meet thumb, forming zero.",
        "visual_guide": {
            "handshape_name": "Oval Zero Handshape",
            "palm_facing": "Forward toward conversational partner",
            "checklist": [
                {"label": "Contact", "detail": "All four fingertips touch thumb tip", "type": "key"},
                {"label": "Shape", "detail": "Elongated oval loop representing zero", "type": "curvature"},
                {"label": "Wrist", "detail": "Steady at chest level", "type": "orientation"}
            ],
            "steps": [
                "Curve four fingers downward.",
                "Touch fingertips to thumb pad.",
                "Hold oval loop clearly visible toward partner."
            ],
            "dont_confuse_with": "Letter O (Very similar handshape; context and slight oval shape distinguish 0)."
        }
    },
    {
        "id": "asl_1",
        "name": "Digit 1",
        "symbol": "1",
        "type": "static",
        "category": "digits",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index finger extended vertically, thumb folded across remaining curled fingers.",
        "hand_orientation": "Palm facing forward or slightly inward toward signer.",
        "movement": "None (Static hold).",
        "common_errors": "Extending thumb instead of index finger.",
        "tips": "Standard single finger counting gesture.",
        "visual_guide": {
            "handshape_name": "Single Index Pointer Up",
            "palm_facing": "Inward (counting) or forward (formal)",
            "checklist": [
                {"label": "Index", "detail": "Pointing straight up vertically", "type": "extended"},
                {"label": "Fingers", "detail": "Middle, ring, pinky curled tight", "type": "curled"},
                {"label": "Thumb", "detail": "Folded across knuckles", "type": "folded"}
            ],
            "steps": [
                "Curl all fingers into a fist.",
                "Extend only index finger vertically.",
                "Hold upright at shoulder height."
            ],
            "dont_confuse_with": "Letter D (Letter D has middle/ring/pinky touching thumb forming an O-loop below)."
        }
    },
    {
        "id": "asl_2",
        "name": "Digit 2",
        "symbol": "2",
        "type": "static",
        "category": "digits",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Index and middle fingers extended up in a V shape, with thumb holding ring and pinky fingers down.",
        "hand_orientation": "Palm facing inward (when counting 1–5) or forward.",
        "movement": "None (Static hold).",
        "common_errors": "Extending index and thumb (which is 'L').",
        "tips": "In ASL counting 1–5, the palm traditionally faces inward toward the signer.",
        "visual_guide": {
            "handshape_name": "Two-Finger V Shape",
            "palm_facing": "Inward toward signer (traditional counting)",
            "checklist": [
                {"label": "Two Fingers", "detail": "Index and middle fingers extended and spread", "type": "extended"},
                {"label": "Thumb", "detail": "Tucked over ring and pinky fingers", "type": "folded"},
                {"label": "Palm", "detail": "Faces inward for counting 1-5 in ASL", "type": "orientation"}
            ],
            "steps": [
                "Extend index and middle fingers.",
                "Spread them into a V.",
                "Hold ring and pinky down with thumb."
            ],
            "dont_confuse_with": "Letter V (Same handshape, but Letter V palm always faces forward; Digit 2 counting faces inward)."
        }
    },
    {
        "id": "asl_3",
        "name": "Digit 3",
        "symbol": "3",
        "type": "static",
        "category": "digits",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Thumb, index, and middle fingers extended, while ring and pinky fingers are curled into palm.",
        "hand_orientation": "Palm facing inward (or forward), thumb, index, and middle extended.",
        "movement": "None (Static hold).",
        "common_errors": "Extending index, middle, and ring fingers (which is '6' or Letter W in ASL!).",
        "tips": "Crucial ASL convention: 3 is signed with THUMB, index, and middle!",
        "visual_guide": {
            "handshape_name": "Thumb, Index, Middle Three-Finger Sign",
            "palm_facing": "Inward (counting) or forward",
            "checklist": [
                {"label": "Thumb", "detail": "Extended out alongside index", "type": "key"},
                {"label": "Index & Middle", "detail": "Extended straight up and spread", "type": "extended"},
                {"label": "Ring & Pinky", "detail": "Curled flat into the palm", "type": "curled"}
            ],
            "steps": [
                "Extend thumb, index, and middle fingers.",
                "Curl ring and pinky fingers into your palm.",
                "Hold steady with palm facing you."
            ],
            "dont_confuse_with": "Letter W / Digit 6 (In ASL, 3 uses the THUMB; index/middle/ring is 6, not 3!)."
        }
    },
    {
        "id": "asl_4",
        "name": "Digit 4",
        "symbol": "4",
        "type": "static",
        "category": "digits",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "All four fingers extended vertically and spread apart, with the thumb folded across the palm.",
        "hand_orientation": "Palm facing inward (counting) or forward, four fingers spread.",
        "movement": "None (Static hold).",
        "common_errors": "Pressing fingers together (which is Letter B).",
        "tips": "Fingers are spread apart for 4, glued together for Letter B.",
        "visual_guide": {
            "handshape_name": "Four Spread Fingers",
            "palm_facing": "Inward (counting) or forward",
            "checklist": [
                {"label": "Four Fingers", "detail": "Index, middle, ring, pinky extended and spread apart", "type": "extended"},
                {"label": "Thumb", "detail": "Folded across palm", "type": "folded"},
                {"label": "Spacing", "detail": "Clear gaps visible between all four fingers", "type": "spacing"}
            ],
            "steps": [
                "Extend all four fingers up.",
                "Spread them apart evenly.",
                "Fold your thumb across your palm."
            ],
            "dont_confuse_with": "Letter B (In Letter B, four fingers are glued tight; in 4, fingers are spread apart)."
        }
    },
    {
        "id": "asl_5",
        "name": "Digit 5",
        "symbol": "5",
        "type": "static",
        "category": "digits",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Open dominant hand fully extended with all five fingers spread apart widely. The palm faces forward toward the viewer with fingertips pointing naturally upright.",
        "hand_orientation": "Palm facing forward (or slightly inward when counting items), fingers fully extended and spread.",
        "movement": "None (Static hold).",
        "common_errors": "Tucking thumb across palm (which makes Digit 4) or pressing fingers tightly together (which makes Letter B).",
        "tips": "Spread all five fingers wide and flat. Unlike Letter B (fingers touching) or Digit 4 (thumb folded across palm), Digit 5 requires every digit including the thumb to be maximally extended and separated.",
        "visual_guide": {
            "handshape_name": "Open 5 Hand Spread",
            "palm_facing": "Inward (counting) or forward",
            "checklist": [
                {"label": "All 5", "detail": "Thumb and all four fingers extended and spread wide", "type": "extended"},
                {"label": "Spread", "detail": "Maximum natural span between all digits", "type": "spacing"},
                {"label": "Steady", "detail": "Held stationary without wiggling", "type": "orientation"}
            ],
            "steps": [
                "Open hand completely.",
                "Spread all five fingers wide.",
                "Hold upright at chest level."
            ],
            "dont_confuse_with": "Digit 4 (In 4, thumb is folded; in 5, thumb is spread wide)."
        }
    },
    {
        "id": "asl_6",
        "name": "Digit 6",
        "symbol": "6",
        "type": "static",
        "category": "digits",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Thumb touches the tip of the pinky finger, while the index, middle, and ring fingers are extended upright and spread.",
        "hand_orientation": "Palm facing forward, index, middle, and ring extended.",
        "movement": "None (Static hold).",
        "common_errors": "Touching thumb to index finger (which is '9').",
        "tips": "ASL rule for 6-9: Count up from smallest finger! 6 = thumb on pinky, 7 = thumb on ring, 8 = thumb on middle, 9 = thumb on index.",
        "visual_guide": {
            "handshape_name": "Thumb Touching Pinky (Three Up)",
            "palm_facing": "Forward toward conversational partner",
            "checklist": [
                {"label": "Contact", "detail": "Thumb pad touches pinky fingertip", "type": "key"},
                {"label": "Three Up", "detail": "Index, middle, and ring fingers standing straight up", "type": "extended"},
                {"label": "Orientation", "detail": "Palm faces forward toward partner", "type": "orientation"}
            ],
            "steps": [
                "Touch your thumb tip to your pinky fingertip.",
                "Extend index, middle, and ring fingers straight up.",
                "Face palm forward toward your partner."
            ],
            "dont_confuse_with": "Letter W / Digit 3 (Digit 6 has thumb touching pinky tip; Letter W holds pinky down with thumb crossing)."
        }
    },
    {
        "id": "asl_7",
        "name": "Digit 7",
        "symbol": "7",
        "type": "static",
        "category": "digits",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Thumb touches the tip of the ring finger, while index, middle, and pinky fingers are extended upright.",
        "hand_orientation": "Palm facing forward, index, middle, and pinky extended.",
        "movement": "None (Static hold).",
        "common_errors": "Touching middle finger (which is 8) or pinky (which is 6).",
        "tips": "Remember the 6-9 rule: Pinky=6, Ring=7, Middle=8, Index=9.",
        "visual_guide": {
            "handshape_name": "Thumb Touching Ring Finger",
            "palm_facing": "Forward toward partner",
            "checklist": [
                {"label": "Contact", "detail": "Thumb pad touches ring fingertip", "type": "key"},
                {"label": "Three Up", "detail": "Index, middle, and pinky fingers standing upright", "type": "extended"},
                {"label": "Palm", "detail": "Faces forward toward partner", "type": "orientation"}
            ],
            "steps": [
                "Touch thumb tip to your ring fingertip.",
                "Extend index, middle, and pinky fingers straight up.",
                "Hold hand steady facing forward."
            ],
            "dont_confuse_with": "Digit 8 (In 7, thumb touches ring finger; in 8, thumb touches middle finger)."
        }
    },
    {
        "id": "asl_8",
        "name": "Digit 8",
        "symbol": "8",
        "type": "static",
        "category": "digits",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Thumb touches the tip of the middle finger, while index, ring, and pinky fingers are extended upright.",
        "hand_orientation": "Palm facing forward, index, ring, and pinky extended.",
        "movement": "None (Static hold).",
        "common_errors": "Touching index finger (which is 9) or ring finger (which is 7).",
        "tips": "Middle finger connects with thumb for 8.",
        "visual_guide": {
            "handshape_name": "Thumb Touching Middle Finger",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Contact", "detail": "Thumb pad touches middle fingertip", "type": "key"},
                {"label": "Three Up", "detail": "Index, ring, and pinky fingers standing upright", "type": "extended"},
                {"label": "Palm", "detail": "Facing forward toward partner", "type": "orientation"}
            ],
            "steps": [
                "Touch thumb tip to middle fingertip.",
                "Extend index, ring, and pinky fingers straight up.",
                "Hold palm facing forward."
            ],
            "dont_confuse_with": "Digit 7 or 9 (7 is ring finger, 8 is middle finger, 9 is index finger)."
        }
    },
    {
        "id": "asl_9",
        "name": "Digit 9",
        "symbol": "9",
        "type": "static",
        "category": "digits",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Thumb touches the tip of the index finger (like Letter F), while middle, ring, and pinky fingers are extended upright and spread.",
        "hand_orientation": "Palm facing forward, 3 fingers standing up.",
        "movement": "None (Static hold).",
        "common_errors": "Touching pinky finger (which is 6).",
        "tips": "Exact same handshape as Letter F, representing digit 9 in number context.",
        "visual_guide": {
            "handshape_name": "Thumb Touching Index (Three Up)",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Contact", "detail": "Thumb tip touches index fingertip", "type": "key"},
                {"label": "Three Up", "detail": "Middle, ring, and pinky fingers standing and spread", "type": "extended"},
                {"label": "Palm", "detail": "Facing forward toward partner", "type": "orientation"}
            ],
            "steps": [
                "Touch thumb tip to index fingertip.",
                "Extend middle, ring, and pinky fingers straight up.",
                "Face palm forward toward partner."
            ],
            "dont_confuse_with": "Letter F (Identical handshape; meaning determined by numerical vs fingerspelling context)."
        }
    },

    # =========================================================================
    # 3. TENS & TWO-DIGIT NUMBERS: 10 TO 99 (10 SIGNS)
    # =========================================================================
    {
        "id": "asl_10",
        "name": "Number 10",
        "symbol": "10",
        "type": "dynamic",
        "category": "numbers_tens",
        "difficulty": "Beginner",
        "target_window_sec": 2.0,
        "description": "Make a thumbs-up 'A' fist and shake or wiggle the thumb side to side twice.",
        "hand_orientation": "Palm facing to the side, thumb upright pointing upward.",
        "movement": "Twist or wiggle the wrist side-to-side twice with thumb upright.",
        "common_errors": "Moving the whole forearm instead of a quick wrist shake.",
        "tips": "Thumbs up with a quick double shake.",
        "visual_guide": {
            "handshape_name": "Thumbs-Up Double Shake",
            "palm_facing": "Sideways / across body",
            "checklist": [
                {"label": "Handshape", "detail": "Closed fist with thumb extended straight up", "type": "key"},
                {"label": "Motion", "detail": "Wiggle/shake wrist side to side twice quickly", "type": "motion"},
                {"label": "Wrist", "detail": "Remains in place, only rotating slightly", "type": "orientation"}
            ],
            "steps": [
                "Make a thumbs-up fist (A-handshape).",
                "Wiggle thumb from side to side twice.",
                "Keep motion small and crisp."
            ],
            "dont_confuse_with": "Letter A (Letter A is stationary; Number 10 wiggles the thumb side to side)."
        }
    },
    {
        "id": "asl_11",
        "name": "Number 11",
        "symbol": "11",
        "type": "dynamic",
        "category": "numbers_tens",
        "difficulty": "Beginner",
        "target_window_sec": 2.0,
        "description": "With palm facing inward toward your body, flick your index finger upward off your thumb twice.",
        "hand_orientation": "Palm facing inward toward signer's chest.",
        "movement": "Index finger flicks upward off thumb twice.",
        "common_errors": "Facing palm outward (Numbers 11–15 traditionally face INWARD toward the signer).",
        "tips": "Flick index finger up from under the thumb twice.",
        "visual_guide": {
            "handshape_name": "Inward Index Finger Double Flick",
            "palm_facing": "Inward toward signer's chest",
            "checklist": [
                {"label": "Palm Facing", "detail": "Must face inward toward your body", "type": "orientation"},
                {"label": "Flick", "detail": "Index finger releases and flicks upward off thumb twice", "type": "motion"},
                {"label": "Other Fingers", "detail": "Middle, ring, and pinky remain curled into palm", "type": "curled"}
            ],
            "steps": [
                "Turn palm so it faces toward your chest.",
                "Tuck index finger under your thumb.",
                "Flick index finger upward off thumb twice."
            ],
            "dont_confuse_with": "Digit 1 (Digit 1 is static; Number 11 flicks the index finger upward twice with palm facing inward)."
        }
    },
    {
        "id": "asl_12",
        "name": "Number 12",
        "symbol": "12",
        "type": "dynamic",
        "category": "numbers_tens",
        "difficulty": "Beginner",
        "target_window_sec": 2.0,
        "description": "With palm facing inward toward your body, flick both index and middle fingers upward off your thumb twice together.",
        "hand_orientation": "Palm facing inward toward signer's chest.",
        "movement": "Index and middle fingers flick upward together twice off thumb.",
        "common_errors": "Flicking only index (which is 11) or facing palm outward.",
        "tips": "Two fingers flicking upward together.",
        "visual_guide": {
            "handshape_name": "Inward Two-Finger Double Flick",
            "palm_facing": "Inward toward chest",
            "checklist": [
                {"label": "Two Fingers", "detail": "Index and middle fingers flick upward together", "type": "key"},
                {"label": "Palm", "detail": "Facing inward toward body", "type": "orientation"},
                {"label": "Repetition", "detail": "Two distinct upward flicks", "type": "motion"}
            ],
            "steps": [
                "Turn palm inward toward chest.",
                "Hold index and middle fingers tucked under thumb.",
                "Flick both fingers upward together twice."
            ],
            "dont_confuse_with": "Number 11 (Number 11 flicks 1 finger; Number 12 flicks 2 fingers together)."
        }
    },
    {
        "id": "asl_15",
        "name": "Number 15",
        "symbol": "15",
        "type": "dynamic",
        "category": "numbers_tens",
        "difficulty": "Beginner",
        "target_window_sec": 2.0,
        "description": "With palm facing inward toward body and thumb out, flap four fingers downward and inward toward palm twice.",
        "hand_orientation": "Palm facing inward, four fingers upright, thumb out.",
        "movement": "Four fingers bend and wave/flap inward toward chest twice.",
        "common_errors": "Facing palm outward (15 faces inward).",
        "tips": "Four fingers wave toward you twice with thumb extended.",
        "visual_guide": {
            "handshape_name": "Inward Four-Finger Wave",
            "palm_facing": "Inward toward chest",
            "checklist": [
                {"label": "Four Fingers", "detail": "Four fingers glued and upright", "type": "extended"},
                {"label": "Thumb", "detail": "Extended out to the side", "type": "extended"},
                {"label": "Flap", "detail": "Bend fingers at knuckles inward twice toward body", "type": "motion"}
            ],
            "steps": [
                "Turn palm inward toward chest with thumb extended.",
                "Keep four fingers together.",
                "Bend four fingers at main knuckles inward twice."
            ],
            "dont_confuse_with": "Digit 5 (Digit 5 is stationary; Number 15 flaps fingers inward toward signer)."
        }
    },
    {
        "id": "asl_20",
        "name": "Number 20",
        "symbol": "20",
        "type": "dynamic",
        "category": "numbers_tens",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Form a horizontal pinch with index and thumb (G-handshape), and tap the index and thumb tips together twice like a small bird beak.",
        "hand_orientation": "Palm facing forward/inward, index and thumb pointing forward/side.",
        "movement": "Tap index and thumb tips together twice.",
        "common_errors": "Tapping all fingers (which is 0 or 'no').",
        "tips": "Like a small bird beak tapping twice.",
        "visual_guide": {
            "handshape_name": "G-Handshape Beak Tap",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Index & Thumb", "detail": "Form a small beak, other fingers curled", "type": "key"},
                {"label": "Motion", "detail": "Tap index and thumb tips together twice", "type": "motion"},
                {"label": "Orientation", "detail": "Pointing forward toward partner", "type": "orientation"}
            ],
            "steps": [
                "Extend index finger and thumb like a horizontal pinch.",
                "Curl middle, ring, and pinky into palm.",
                "Tap index fingertip to thumb tip twice."
            ],
            "dont_confuse_with": "Letter G (Letter G is static; Number 20 taps index and thumb tips together twice)."
        }
    },
    {
        "id": "asl_25",
        "name": "Number 25",
        "symbol": "25",
        "type": "dynamic",
        "category": "numbers_tens",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Hold up a 5-handshape (open palm forward) and wiggle or bend the middle finger downward twice.",
        "hand_orientation": "Palm facing forward, all fingers spread.",
        "movement": "Middle finger bends downward and wiggles twice.",
        "common_errors": "Wiggling all fingers instead of only the middle finger.",
        "tips": "Open 5 hand with middle finger wiggling down twice.",
        "visual_guide": {
            "handshape_name": "5-Hand Middle Finger Wiggle",
            "palm_facing": "Forward toward partner",
            "checklist": [
                {"label": "Open 5", "detail": "All fingers and thumb spread apart", "type": "extended"},
                {"label": "Middle Finger", "detail": "Bends downward at the knuckle twice", "type": "motion"},
                {"label": "Other Digits", "detail": "Remain spread and steady", "type": "key"}
            ],
            "steps": [
                "Hold up an open 5 hand with palm facing forward.",
                "Bend your middle finger down toward palm.",
                "Wiggle middle finger up and down twice."
            ],
            "dont_confuse_with": "Digit 5 (Digit 5 is stationary; Number 25 wiggles the middle finger downward twice)."
        }
    },
    {
        "id": "asl_30",
        "name": "Number 30",
        "symbol": "30",
        "type": "dynamic",
        "category": "numbers_tens",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Sign digit 3 (thumb, index, middle), then slide or transition smoothly into digit 0 (closed O).",
        "hand_orientation": "Palm facing forward, 3 transitions to 0.",
        "movement": "Form 3, then close fingers into 0 while moving slightly outward to the right.",
        "common_errors": "Signing 3 with index/middle/ring (which is 6).",
        "tips": "ASL tens convention: First digit followed immediately by 0.",
        "visual_guide": {
            "handshape_name": "3 to 0 Slide Transition",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Start", "detail": "Sign ASL Digit 3 (thumb, index, middle)", "type": "key"},
                {"label": "Transition", "detail": "Close fingers smoothly into 0-handshape", "type": "motion"},
                {"label": "Slide", "detail": "Drift hand slightly to the side as you close into 0", "type": "motion"}
            ],
            "steps": [
                "Show ASL digit 3 (thumb, index, middle up).",
                "Close all fingers to touch thumb forming 0.",
                "Drift hand 1–2 inches to the right during the transition."
            ],
            "dont_confuse_with": "Number 3 (Number 30 starts with 3 and immediately closes into 0)."
        }
    },
    {
        "id": "asl_50",
        "name": "Number 50",
        "symbol": "50",
        "type": "dynamic",
        "category": "numbers_tens",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Begin by signing digit 5 (open 5 handshape held forward), then cleanly close all four fingers down to meet the thumb tip into an elongated '0' handshape while drifting the hand 2–3 inches rightward.",
        "hand_orientation": "Palm facing forward, fluid transition from open 5 into closed 0.",
        "movement": "Open 5 closes into 0-handshape while drifting slightly right.",
        "common_errors": "Dropping the hand between numbers or pausing instead of executing a continuous, fluid 5-to-0 motion.",
        "tips": "Form an open 5 handshape and cleanly close all fingers into an elongated 0 while drifting your hand slightly to the right to mark the tens-to-units transition.",
        "visual_guide": {
            "handshape_name": "5 to 0 Transition",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Start", "detail": "Open 5 hand with fingers spread", "type": "extended"},
                {"label": "Close", "detail": "Close fingers to thumb forming 0", "type": "motion"},
                {"label": "Flow", "detail": "Continuous single gesture", "type": "key"}
            ],
            "steps": [
                "Show open digit 5.",
                "Close fingers to thumb pad to form 0.",
                "Drift hand slightly outward to the right."
            ],
            "dont_confuse_with": "Digit 5 (50 shows 5 and then immediately closes to 0)."
        }
    },
    {
        "id": "asl_99",
        "name": "Number 99",
        "symbol": "99",
        "type": "dynamic",
        "category": "numbers_tens",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Sign digit 9, then bounce or drift the hand slightly to the right and sign digit 9 again (double-digit bounce convention).",
        "hand_orientation": "Palm facing forward, 9-handshape.",
        "movement": "Sign 9, bounce slightly outward to the right, sign 9 again.",
        "common_errors": "Signing in one static place without the distinct double bounce.",
        "tips": "All double digits (22, 33, 44... 99) bounce slightly outward to the side.",
        "visual_guide": {
            "handshape_name": "Double 9 Outward Bounce",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Handshape", "detail": "Digit 9 (thumb touching index tip)", "type": "key"},
                {"label": "Bounce", "detail": "Quick outward bounce to dominant side", "type": "motion"},
                {"label": "Convention", "detail": "Standard ASL double-number pattern", "type": "orientation"}
            ],
            "steps": [
                "Sign digit 9 (thumb touching index tip).",
                "Bounce hand 2 inches to the right.",
                "Sign digit 9 again in the second position."
            ],
            "dont_confuse_with": "Digit 9 (9 is static; 99 bounces distinctly to the side)."
        }
    },
    {
        "id": "asl_numbers_10_99",
        "name": "10-99 Number Rules",
        "symbol": "10-99",
        "type": "dynamic",
        "category": "numbers_tens",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Core ASL linguistic rules for two-digit numbers: 11-15 (inward flick), 16-19 (outward twist), 20-29 (L-handshape base), 30-90 (multiples of 10), and rocking numbers (67-69 vs 76-96).",
        "hand_orientation": "Varies by sub-group: 11-15 palm in; 16-19 twist out; 20-29 L-base forward.",
        "movement": "Demonstration of rocking numbers and combined place value signing.",
        "common_errors": "Treating all two-digit numbers as static independent digits without ASL compound rules.",
        "tips": "Rocking numbers rock toward the lower number (e.g. 67 rocks outward from 6 to 7).",
        "visual_guide": {
            "handshape_name": "Two-Digit ASL Compound System",
            "palm_facing": "Varies by rule group",
            "checklist": [
                {"label": "11–15 Rule", "detail": "Palm facing inward toward signer with upward finger flick", "type": "key"},
                {"label": "16–19 Rule", "detail": "Twist wrist outward from 10 or base digit", "type": "motion"},
                {"label": "20–29 Rule", "detail": "Use L-handshape base followed by secondary digit", "type": "key"},
                {"label": "Double Digits", "detail": "Double numbers (22, 33, 44... 99) bounce outward to the side", "type": "motion"}
            ],
            "steps": [
                "Identify the tens group (teens, twenties, or multiples).",
                "Apply the palm orientation rule (inward for 11-15, forward for 20+).",
                "Perform the connecting motion (flick, twist, or slide)."
            ],
            "dont_confuse_with": "Single digits—two-digit numbers follow specific morphological movement patterns."
        }
    },

    # =========================================================================
    # 4. HUNDREDS: 100 TO 999 (9 SIGNS)
    # =========================================================================
    {
        "id": "asl_100",
        "name": "Number 100",
        "symbol": "100",
        "type": "dynamic",
        "category": "numbers_hundreds",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Sign digit 1, then pull back into a 'C' handshape (representing the Roman numeral C for 100).",
        "hand_orientation": "Palm facing forward, pulls back into a 'C'.",
        "movement": "Sign 1, then pull hand backward toward body while forming 'C'.",
        "common_errors": "Signing 1-0-0 as three separate digits (in ASL, 100 is signed 1 + C).",
        "tips": "1 followed by C represents One Hundred.",
        "visual_guide": {
            "handshape_name": "1 into 'C' Hundred Pullback",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Start", "detail": "Sign digit 1 clearly", "type": "extended"},
                {"label": "Pullback", "detail": "Retract hand 2–3 inches toward shoulder", "type": "motion"},
                {"label": "'C' Shape", "detail": "Form 'C' handshape representing 'hundred'", "type": "key"}
            ],
            "steps": [
                "Sign digit 1 with index finger upright.",
                "Pull hand backward 2-3 inches toward your shoulder.",
                "Curve fingers into a 'C' shape to complete '100'."
            ],
            "dont_confuse_with": "Letter C (100 starts with 1 before forming C)."
        }
    },
    {
        "id": "asl_101",
        "name": "Number 101",
        "symbol": "101",
        "type": "dynamic",
        "category": "numbers_hundreds",
        "difficulty": "Intermediate",
        "target_window_sec": 2.5,
        "description": "Sign 1-C (100), followed by 0 and 1, or sequentially signing 1-0-1 with internal zero clearly articulated.",
        "hand_orientation": "Palm facing forward throughout the sequence.",
        "movement": "Sign 1-C, then form 0, then form 1 drifting slightly right.",
        "common_errors": "Omitting the zero in the middle (making 11 instead of 101).",
        "tips": "Always clearly show the internal zero place value.",
        "visual_guide": {
            "handshape_name": "Hundred with Internal Zero (1-0-1)",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "First Digit", "detail": "Sign 1 (or 1-C)", "type": "extended"},
                {"label": "Internal Zero", "detail": "Form clear 0-handshape in the tens place", "type": "key"},
                {"label": "Final Digit", "detail": "Sign 1 in the units place", "type": "extended"}
            ],
            "steps": [
                "Sign 1-C (or 1).",
                "Form clear 0-handshape in the middle tens column.",
                "Finish by signing digit 1."
            ],
            "dont_confuse_with": "11 (101 contains a distinct 0 in the tens position)."
        }
    },
    {
        "id": "asl_125",
        "name": "Number 125",
        "symbol": "125",
        "type": "dynamic",
        "category": "numbers_hundreds",
        "difficulty": "Intermediate",
        "target_window_sec": 2.5,
        "description": "Sign 1-C (100), followed immediately by 25 (open 5 with middle finger wiggling down).",
        "hand_orientation": "Palm facing forward.",
        "movement": "Sign 1-C, then transition directly into the sign for 25.",
        "common_errors": "Signing three separate isolated digits (1-2-5) instead of compound 1-C + 25.",
        "tips": "Combine 1-C with the sign for 25.",
        "visual_guide": {
            "handshape_name": "1-C followed by 25 Wiggle",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "100", "detail": "Sign 1 into C for one hundred", "type": "key"},
                {"label": "25", "detail": "Sign 25 with middle finger wiggle", "type": "motion"},
                {"label": "Connection", "detail": "Smooth fluid transition between hundred and tens", "type": "orientation"}
            ],
            "steps": [
                "Sign 1 into C (100).",
                "Transition hand into 25 (middle finger wiggling down).",
                "Complete the compound smoothly."
            ],
            "dont_confuse_with": "Individual fingerspelling 1-2-5—fluent ASL signs 100 then 25."
        }
    },
    {
        "id": "asl_200",
        "name": "Number 200",
        "symbol": "200",
        "type": "dynamic",
        "category": "numbers_hundreds",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Sign digit 2 (V-shape), then pull back into a 'C' handshape.",
        "hand_orientation": "Palm facing forward, 2 pulls back into C.",
        "movement": "Sign 2, then pull hand backward toward shoulder while forming 'C'.",
        "common_errors": "Signing 2-0-0 as isolated digits.",
        "tips": "2 followed by C pullback equals Two Hundred.",
        "visual_guide": {
            "handshape_name": "2 into 'C' Hundred Pullback",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Start", "detail": "Sign digit 2 (index and middle up)", "type": "extended"},
                {"label": "Pullback", "detail": "Retract hand 2–3 inches toward body", "type": "motion"},
                {"label": "'C' Shape", "detail": "Form 'C' handshape for hundred", "type": "key"}
            ],
            "steps": [
                "Sign digit 2 with palm forward.",
                "Pull hand backward 2-3 inches.",
                "Curve fingers into 'C' handshape."
            ],
            "dont_confuse_with": "Number 100 (100 starts with 1; 200 starts with 2)."
        }
    },
    {
        "id": "asl_250",
        "name": "Number 250",
        "symbol": "250",
        "type": "dynamic",
        "category": "numbers_hundreds",
        "difficulty": "Intermediate",
        "target_window_sec": 2.5,
        "description": "Sign the compound numeral for 250: first sign 2 into the 'C' pullback morpheme for 200, then smoothly transition into 50 (5 handshape closing down into 0).",
        "hand_orientation": "Palm facing forward throughout the compound.",
        "movement": "Sign 2-C, then transition into 50.",
        "common_errors": "Dropping the hand between 200 and 50 or signing digits independently without the morphological 'C' pullback.",
        "tips": "Begin by signing 2 into the 'C' pullback for 200, then smoothly transition into 50 (5 closing into 0). Keep the sequence fluid within your central signing space.",
        "visual_guide": {
            "handshape_name": "2-C followed by 50 Transition",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "2-C", "detail": "Sign 2 into C for two hundred", "type": "key"},
                {"label": "50", "detail": "Sign 5 transitioning to 0", "type": "motion"},
                {"label": "Rhythm", "detail": "Crisp two-part compound", "type": "orientation"}
            ],
            "steps": [
                "Sign 2 into C (200).",
                "Sign 5 transitioning into 0 (50).",
                "Keep hands at steady chest height."
            ],
            "dont_confuse_with": "205 (In 250, tens is 5; in 205, tens is 0 and units is 5)."
        }
    },
    {
        "id": "asl_350",
        "name": "Number 350",
        "symbol": "350",
        "type": "dynamic",
        "category": "numbers_hundreds",
        "difficulty": "Intermediate",
        "target_window_sec": 2.5,
        "description": "Sign 3-C (300 with thumb/index/middle), followed by 50 (5 into 0).",
        "hand_orientation": "Palm facing forward.",
        "movement": "Sign 3-C, then transition into 50.",
        "common_errors": "Signing 3 with index/middle/ring.",
        "tips": "Remember ASL 3 uses thumb, index, and middle.",
        "visual_guide": {
            "handshape_name": "3-C followed by 50",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "3-C", "detail": "Sign ASL 3 (thumb/index/middle) into C", "type": "key"},
                {"label": "50", "detail": "Sign 5 transitioning into 0", "type": "motion"}
            ],
            "steps": [
                "Sign ASL 3 into C.",
                "Follow immediately with 50 (5 into 0).",
                "Hold position steady."
            ],
            "dont_confuse_with": "305 (350 has 5 in the tens column)."
        }
    },
    {
        "id": "asl_500",
        "name": "Number 500",
        "symbol": "500",
        "type": "dynamic",
        "category": "numbers_hundreds",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Sign digit 5 (open 5 hand), then pull back into a 'C' handshape.",
        "hand_orientation": "Palm facing forward, 5 pulls back into C.",
        "movement": "Open 5 hand pulls backward toward shoulder into 'C'.",
        "common_errors": "Signing 5-0-0 as isolated digits.",
        "tips": "5 followed by C pullback equals Five Hundred.",
        "visual_guide": {
            "handshape_name": "5 into 'C' Hundred Pullback",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Start", "detail": "Open 5 hand with fingers spread", "type": "extended"},
                {"label": "Pullback", "detail": "Retract hand 2–3 inches toward body", "type": "motion"},
                {"label": "'C' Shape", "detail": "Form 'C' handshape representing hundred", "type": "key"}
            ],
            "steps": [
                "Show open digit 5 with palm forward.",
                "Pull hand backward 2-3 inches toward shoulder.",
                "Curve fingers into a 'C' shape."
            ],
            "dont_confuse_with": "Number 50 (50 closes into 0; 500 pulls back into C)."
        }
    },
    {
        "id": "asl_999",
        "name": "Number 999",
        "symbol": "999",
        "type": "dynamic",
        "category": "numbers_hundreds",
        "difficulty": "Advanced",
        "target_window_sec": 2.5,
        "description": "Sign 9-C (900), followed by 99 (double 9 with outward bounce).",
        "hand_orientation": "Palm facing forward.",
        "movement": "Sign 9 into C (900), then bounce 9 twice for 99.",
        "common_errors": "Signing three static 9s without the hundred pullback and double-digit bounce.",
        "tips": "Combines 9-C (hundreds) with 99 (double digit bounce).",
        "visual_guide": {
            "handshape_name": "9-C followed by 99 Double Bounce",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "9-C", "detail": "Sign 9 into C for nine hundred", "type": "key"},
                {"label": "99", "detail": "Sign 9 with outward bounce for 99", "type": "motion"}
            ],
            "steps": [
                "Sign digit 9 into C for 900.",
                "Bounce hand to the side with digit 9 twice for 99.",
                "Maintain clear separation between hundred and tens."
            ],
            "dont_confuse_with": "99 (999 includes the 9-C hundred prefix)."
        }
    },
    {
        "id": "asl_hundreds_rules",
        "name": "Hundreds Linguistic Rules",
        "symbol": "100-999",
        "type": "dynamic",
        "category": "numbers_hundreds",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Core ASL linguistic structure for numbers 100-999: Number of hundreds followed by 'C' pullback, then appending two-digit remainder (e.g. 1-C + 25 = 125, 2-C + 05 = 205).",
        "hand_orientation": "Palm forward with pullback motion.",
        "movement": "Base number (1-9) + C pullback + remainder.",
        "common_errors": "Treating hundreds as English words rather than the iconic ASL 'C' morpheme.",
        "tips": "The 'C' morpheme stems from Roman numeral C = 100.",
        "visual_guide": {
            "handshape_name": "ASL Hundred Morpheme System",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Hundred Morpheme", "detail": "'C' pullback represents hundred", "type": "key"},
                {"label": "Prefix", "detail": "Digit 1–9 indicates quantity of hundreds", "type": "extended"},
                {"label": "Remainder", "detail": "Tens and units appended following standard rules", "type": "motion"}
            ],
            "steps": [
                "Sign quantity of hundreds (1 through 9).",
                "Pull back into 'C' handshape.",
                "Sign the tens/units remainder."
            ],
            "dont_confuse_with": "Fingerspelling individual digits—ASL hundred is a morphological compound."
        }
    },

    # =========================================================================
    # 5. THOUSANDS & LARGER NUMBERS: 1,000+ (8 SIGNS)
    # =========================================================================
    {
        "id": "asl_1000",
        "name": "Number 1,000",
        "symbol": "1,000",
        "type": "dynamic",
        "category": "numbers_thousands",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Sign digit 1, then tap the fingertips of a bent hand into the open flat palm of your non-dominant hand (representing the comma / 1,000).",
        "hand_orientation": "Non-dominant palm facing up; dominant bent hand taps into base palm.",
        "movement": "Sign 1, then tap fingertips of bent hand into base palm once.",
        "common_errors": "Signing three zeros (1-0-0-0). In ASL, thousand is signed by tapping into the base palm.",
        "tips": "The tap into the palm represents the comma in numbers (1,000).",
        "visual_guide": {
            "handshape_name": "1 followed by Palm Tap (Thousand)",
            "palm_facing": "Base hand palm up; dominant hand taps downward",
            "checklist": [
                {"label": "Digit 1", "detail": "Show digit 1 first", "type": "extended"},
                {"label": "Base Hand", "detail": "Non-dominant hand flat, palm facing up", "type": "key"},
                {"label": "Palm Tap", "detail": "Dominant bent hand taps fingertips into center of base palm", "type": "motion"}
            ],
            "steps": [
                "Show digit 1 with dominant hand.",
                "Present non-dominant hand flat with palm up.",
                "Tap dominant bent fingertips into the base palm once."
            ],
            "dont_confuse_with": "Million (Thousand taps ONCE; Million taps TWICE)."
        }
    },
    {
        "id": "asl_1500",
        "name": "Number 1,500",
        "symbol": "1,500",
        "type": "dynamic",
        "category": "numbers_thousands",
        "difficulty": "Intermediate",
        "target_window_sec": 2.5,
        "description": "Sign 1,500 using the standard ASL compound: sign 1 and tap your bent dominant fingertips into the flat open palm of your non-dominant hand for 1,000, then immediately produce 5 into 'C' for 500.",
        "hand_orientation": "Palm forward into base palm tap, then 5-C pullback.",
        "movement": "Sign 1, tap base palm, then sign 5 into C.",
        "common_errors": "Omitting the thousand morpheme tap or signing individual digits 1-5-0-0 without ASL structural morphemes.",
        "tips": "Sign 1 followed by a single tap into your non-dominant flat palm for 1,000, then immediately produce 5 into 'C' for 500 without dropping your hands.",
        "visual_guide": {
            "handshape_name": "1,000 + 500 Compound",
            "palm_facing": "Palm tap then forward",
            "checklist": [
                {"label": "Thousand", "detail": "Sign 1 with palm tap for 1,000", "type": "motion"},
                {"label": "Five Hundred", "detail": "Sign 5 into C for 500", "type": "key"}
            ],
            "steps": [
                "Sign 1 and tap base palm for 1,000.",
                "Show digit 5 and pull back into C for 500.",
                "Complete in continuous sequence."
            ],
            "dont_confuse_with": "1,050 (1,500 has 500; 1,050 has 50)."
        }
    },
    {
        "id": "asl_2000",
        "name": "Number 2,000",
        "symbol": "2,000",
        "type": "dynamic",
        "category": "numbers_thousands",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Sign digit 2, then tap the fingertips of the bent hand into the flat open palm of the non-dominant hand.",
        "hand_orientation": "Base palm facing up; dominant hand taps downward.",
        "movement": "Sign 2, then tap fingertips into base palm once.",
        "common_errors": "Tapping twice (which indicates millions).",
        "tips": "Single tap on base palm = Thousand.",
        "visual_guide": {
            "handshape_name": "2 followed by Palm Tap",
            "palm_facing": "Base palm up, dominant hand taps down",
            "checklist": [
                {"label": "Digit 2", "detail": "Sign digit 2 clearly", "type": "extended"},
                {"label": "Single Tap", "detail": "Tap once onto non-dominant flat palm", "type": "motion"}
            ],
            "steps": [
                "Sign digit 2 with dominant hand.",
                "Present flat base palm facing up.",
                "Tap dominant fingertips into base palm once."
            ],
            "dont_confuse_with": "2,000,000 (2,000 taps once; 2 Million taps twice with an M motion)."
        }
    },
    {
        "id": "asl_10000",
        "name": "Number 10,000",
        "symbol": "10,000",
        "type": "dynamic",
        "category": "numbers_thousands",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Sign 10 (thumbs-up wiggle), then tap fingertips into the open flat palm of the non-dominant hand for 'thousand'.",
        "hand_orientation": "Sign 10 sideways, then tap into base palm.",
        "movement": "Wiggle 10, then tap into base palm once.",
        "common_errors": "Signing five separate digits (1-0-0-0-0).",
        "tips": "10 + Thousand palm tap = Ten Thousand.",
        "visual_guide": {
            "handshape_name": "10 followed by Thousand Palm Tap",
            "palm_facing": "10 sideways, then downward tap",
            "checklist": [
                {"label": "10", "detail": "Sign number 10 with thumb wiggle", "type": "key"},
                {"label": "Thousand", "detail": "Single tap into base palm", "type": "motion"}
            ],
            "steps": [
                "Sign number 10 with thumb wiggle.",
                "Tap dominant hand into base palm once for thousand.",
                "Keep base palm steady."
            ],
            "dont_confuse_with": "1,000 (10,000 starts with 10; 1,000 starts with 1)."
        }
    },
    {
        "id": "asl_25000",
        "name": "Number 25,000",
        "symbol": "25,000",
        "type": "dynamic",
        "category": "numbers_thousands",
        "difficulty": "Intermediate",
        "target_window_sec": 2.5,
        "description": "Sign 25,000: first articulate the number 25 (open 5-handshape with the middle finger dipped and wiggling down twice), then immediately tap your bent fingers into the open flat palm of your non-dominant hand once to indicate the thousand morpheme.",
        "hand_orientation": "25 forward, then downward tap into flat non-dominant base palm.",
        "movement": "Sign 25, then tap into base palm.",
        "common_errors": "Signing 2-5-0-0-0 as isolated numbers without the grammatical thousand palm tap.",
        "tips": "Execute the sign for 25 (open 5 with middle finger dipped twice), followed directly by tapping bent fingers into your base palm to articulate the thousand place.",
        "visual_guide": {
            "handshape_name": "25 followed by Thousand Tap",
            "palm_facing": "Forward then downward tap",
            "checklist": [
                {"label": "25", "detail": "Sign 25 with middle finger wiggle", "type": "key"},
                {"label": "Thousand", "detail": "Tap into base palm once", "type": "motion"}
            ],
            "steps": [
                "Sign 25 with middle finger wiggle.",
                "Tap dominant hand into flat base palm once.",
                "Maintain smooth pace."
            ],
            "dont_confuse_with": "250 (250 is 2-C + 50; 25,000 is 25 + thousand tap)."
        }
    },
    {
        "id": "asl_100000",
        "name": "Number 100,000",
        "symbol": "100,000",
        "type": "dynamic",
        "category": "numbers_thousands",
        "difficulty": "Advanced",
        "target_window_sec": 2.5,
        "description": "Sign 1-C (100), then tap fingertips into the open flat palm of the non-dominant hand for 'thousand'.",
        "hand_orientation": "1-C pullback, then downward tap into base palm.",
        "movement": "Sign 1-C, then tap into base palm once.",
        "common_errors": "Omitting either the C-hundred or the palm-tap thousand.",
        "tips": "One Hundred + Thousand tap = One Hundred Thousand.",
        "visual_guide": {
            "handshape_name": "1-C followed by Thousand Palm Tap",
            "palm_facing": "Forward then downward tap",
            "checklist": [
                {"label": "100", "detail": "Sign 1 into C for one hundred", "type": "key"},
                {"label": "Thousand", "detail": "Single tap into flat base palm", "type": "motion"}
            ],
            "steps": [
                "Sign 1 into C (100).",
                "Tap dominant fingertips into flat base palm.",
                "Complete cleanly."
            ],
            "dont_confuse_with": "1,000,000 (100,000 is 1-C + thousand; 1 Million has double tap / M motion)."
        }
    },
    {
        "id": "asl_250000",
        "name": "Number 250,000",
        "symbol": "250,000",
        "type": "dynamic",
        "category": "numbers_thousands",
        "difficulty": "Advanced",
        "target_window_sec": 2.5,
        "description": "Sign 250,000: produce 250 (2 into C followed by 5 into 0), then cleanly tap your fingertips into your open non-dominant flat palm once. The palm tap acts as the linguistic comma separator representing thousands.",
        "hand_orientation": "2-C-50 forward, then downward tap into flat base palm.",
        "movement": "Sign 250, then tap into base palm once.",
        "common_errors": "Signing 2-5-0-0-0-0 as isolated characters instead of the compact 250 + thousand compound.",
        "tips": "Sign 250 (2-C followed by 50), then cleanly tap your fingertips into your base palm once. The palm tap acts as the comma separator for thousands.",
        "visual_guide": {
            "handshape_name": "250 followed by Thousand Tap",
            "palm_facing": "Forward then downward tap",
            "checklist": [
                {"label": "250", "detail": "Sign 2-C + 50", "type": "key"},
                {"label": "Thousand", "detail": "Single tap into flat base palm", "type": "motion"}
            ],
            "steps": [
                "Sign 2 into C followed by 50.",
                "Tap dominant hand into base palm once for thousand.",
                "Keep hands at chest level."
            ],
            "dont_confuse_with": "25,000 (25,000 is 25 + thousand; 250,000 is 250 + thousand)."
        }
    },
    {
        "id": "asl_1000000",
        "name": "Number 1,000,000",
        "symbol": "1,000,000",
        "type": "dynamic",
        "category": "numbers_thousands",
        "difficulty": "Advanced",
        "target_window_sec": 2.5,
        "description": "Sign digit 1, then tap fingertips of the bent hand twice onto the open flat palm of the non-dominant hand while forming an 'M' handshape (Million).",
        "hand_orientation": "Base palm facing up; dominant hand taps twice with M motion.",
        "movement": "Sign 1, then double tap onto base palm (representing Million).",
        "common_errors": "Single tap (which means 1,000 instead of 1,000,000).",
        "tips": "Double tap on base palm represents Million (2 commas = 2 taps).",
        "visual_guide": {
            "handshape_name": "1 followed by Double Palm Tap (Million)",
            "palm_facing": "Base palm up, dominant hand taps twice",
            "checklist": [
                {"label": "Digit 1", "detail": "Show digit 1 first", "type": "extended"},
                {"label": "Double Tap", "detail": "Tap twice onto non-dominant base palm", "type": "motion"},
                {"label": "Morpheme", "detail": "Represents 1,000,000 (2 commas = 2 taps)", "type": "key"}
            ],
            "steps": [
                "Show digit 1 with dominant hand.",
                "Present flat base palm facing up.",
                "Tap dominant hand twice onto base palm (tap-tap)."
            ],
            "dont_confuse_with": "1,000 (1,000 taps ONCE; 1,000,000 taps TWICE)."
        }
    },

    # =========================================================================
    # 6. DECIMAL PLACE VALUES & NUMBER STRUCTURE (5 SIGNS)
    # =========================================================================
    {
        "id": "asl_place_units",
        "name": "Place Value: Units",
        "symbol": "ONES",
        "type": "static",
        "category": "place_values",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Understanding decimal Units (Ones place). Represents single quantities 0 through 9 in the rightmost column (e.g., in 47, the 7 represents 7 units).",
        "hand_orientation": "Palm facing forward, signing single unit digits.",
        "movement": "None (Static hold).",
        "common_errors": "Confusing the position of units with tens.",
        "tips": "Units column values range from 0 to 9.",
        "visual_guide": {
            "handshape_name": "Units (Ones) Column Representation",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Position", "detail": "Rightmost column in decimal notation", "type": "key"},
                {"label": "Value", "detail": "Single integer 0 through 9", "type": "extended"},
                {"label": "Example", "detail": "In 47, 7 = 7 ones (units)", "type": "orientation"}
            ],
            "steps": [
                "Identify rightmost column of the number.",
                "Sign the unit digit (0–9).",
                "Understand it represents single items."
            ],
            "dont_confuse_with": "Tens column (Tens is the second column from the right)."
        }
    },
    {
        "id": "asl_place_tens",
        "name": "Place Value: Tens",
        "symbol": "TENS",
        "type": "dynamic",
        "category": "place_values",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Understanding the Tens place in ASL decimal structure. In decimal notation, the second column from the right represents multiples of ten (e.g., in 47, 4 tens [40] + 7 units [7]). In ASL space, tens are signed slightly to the non-dominant side and units to the dominant side.",
        "hand_orientation": "Palm facing forward, transitioning from left (tens) to right (units).",
        "movement": "Sign tens value, then drift slightly right to sign units value.",
        "common_errors": "Treating 47 as unrelated digits without spatial shift instead of 4 tens and 7 units.",
        "tips": "Deconstruct two-digit numbers into place columns: sign the tens value slightly to your non-dominant side, then drift 2-3 inches to the right to articulate the units value.",
        "visual_guide": {
            "handshape_name": "Tens Column Decomposition (40 + 7)",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Place Value", "detail": "Second column from right represents multiples of 10", "type": "key"},
                {"label": "Decomposition", "detail": "47 = 4 tens (40) + 7 units (7)", "type": "motion"},
                {"label": "Sign Space", "detail": "Tens signed slightly left, units signed slightly right", "type": "orientation"}
            ],
            "steps": [
                "Sign the tens digit (4 tens = 40).",
                "Move hand slightly to the right.",
                "Sign the units digit (7 units = 7)."
            ],
            "dont_confuse_with": "Hundreds (Hundreds occupies the third column from the right)."
        }
    },
    {
        "id": "asl_place_hundreds",
        "name": "Place Value: Hundreds",
        "symbol": "100s",
        "type": "dynamic",
        "category": "place_values",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Understanding Hundreds place. In decimal notation, the third column represents groups of 100 (e.g., 352 = 3 hundreds [300] + 5 tens [50] + 2 units [2]).",
        "hand_orientation": "Palm forward with C pullback for hundreds, then tens and units.",
        "movement": "Sign hundreds with C pullback, then 50, then 2.",
        "common_errors": "Forgetting that each place value represents ten times the column to its right.",
        "tips": "352 = 3 hundreds + 5 tens + 2 units.",
        "visual_guide": {
            "handshape_name": "Hundreds Column Decomposition (300 + 50 + 2)",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Hundreds", "detail": "Third column represents 100s (signed with C pullback)", "type": "key"},
                {"label": "Tens", "detail": "Second column represents 10s", "type": "motion"},
                {"label": "Units", "detail": "First column represents 1s", "type": "extended"}
            ],
            "steps": [
                "Sign 3 hundreds (3 into C pullback).",
                "Sign 5 tens (50).",
                "Sign 2 units (2)."
            ],
            "dont_confuse_with": "Thousands (Thousands occupies the fourth column)."
        }
    },
    {
        "id": "asl_place_thousands",
        "name": "Place Value: Thousands",
        "symbol": "1,000s",
        "type": "dynamic",
        "category": "place_values",
        "difficulty": "Advanced",
        "target_window_sec": 2.5,
        "description": "Understanding Thousands place. In decimal notation, the fourth column represents groups of 1,000 (e.g., 4,206 = 4 thousands + 2 hundreds + 0 tens + 6 units).",
        "hand_orientation": "Dominant hand taps base palm for thousand, then signs remaining places.",
        "movement": "Sign 4 + palm tap, then 2-C, then 0-6.",
        "common_errors": "Omitting the zero tens in 4,206.",
        "tips": "4,206 = 4 thousands + 2 hundreds + 0 tens + 6 units.",
        "visual_guide": {
            "handshape_name": "Thousands Decomposition (4,000 + 200 + 0 + 6)",
            "palm_facing": "Base palm up, dominant hand taps down",
            "checklist": [
                {"label": "Thousands", "detail": "Fourth column represents 1,000s (palm tap)", "type": "key"},
                {"label": "Internal Zero", "detail": "Must clearly account for 0 tens in the tens place", "type": "orientation"},
                {"label": "Units", "detail": "6 units in the final position", "type": "extended"}
            ],
            "steps": [
                "Sign 4 thousands (4 + base palm tap).",
                "Sign 2 hundreds (2 into C).",
                "Clearly express 0 in tens and 6 in units."
            ],
            "dont_confuse_with": "Ten-thousands (Ten-thousands represents groups of 10,000)."
        }
    },
    {
        "id": "asl_place_large",
        "name": "Place Value: Large Numbers",
        "symbol": "10k-1M",
        "type": "dynamic",
        "category": "place_values",
        "difficulty": "Advanced",
        "target_window_sec": 2.5,
        "description": "Understanding Ten-Thousands, Hundred-Thousands, and Millions (e.g., 25,130 = 2 ten-thousands [20,000] + 5 thousands [5,000] + 1 hundred [100] + 3 tens [30] + 0 units).",
        "hand_orientation": "Multi-stage compound with base palm taps.",
        "movement": "Sign 25 + thousand tap, then 1-C, then 30.",
        "common_errors": "Losing track of place values when multiple zeros are present.",
        "tips": "25,130 = 25 thousands + 1 hundred + 30.",
        "visual_guide": {
            "handshape_name": "Multi-Digit Place Value Decomposition",
            "palm_facing": "Forward and palm taps",
            "checklist": [
                {"label": "25k Period", "detail": "Thousands period: 25 thousands (25 + palm tap)", "type": "key"},
                {"label": "Hundreds", "detail": "Units period: 1 hundred (1 into C)", "type": "motion"},
                {"label": "Tens & Units", "detail": "3 tens + 0 units (30)", "type": "extended"}
            ],
            "steps": [
                "Sign 25 followed by thousand palm tap.",
                "Sign 1 into C (one hundred).",
                "Sign 30 (3 into 0)."
            ],
            "dont_confuse_with": "250,000 (250,000 is 250 thousands; 25,130 is 25 thousands + 130)."
        }
    },

    # =========================================================================
    # 7. ADDITIONAL NUMBER CONCEPTS (2 SIGNS)
    # =========================================================================
    {
        "id": "asl_zero_concept",
        "name": "Zero: Internal & Trailing",
        "symbol": "ZERO",
        "type": "static",
        "category": "advanced_numbers",
        "difficulty": "Beginner",
        "target_hold_sec": 1.0,
        "description": "Rules for signing Zero in multi-digit numbers: Internal zeros must be explicitly articulated (e.g. 101, 205), whereas trailing zeros in hundreds and thousands use the C and palm-tap morphemes.",
        "hand_orientation": "Palm facing forward, oval 0 handshape.",
        "movement": "None (Static hold).",
        "common_errors": "Skipping internal zeros when signing numbers like 101 or 504.",
        "tips": "Never skip internal zeros—they preserve decimal place values.",
        "visual_guide": {
            "handshape_name": "Zero Place Value Anchor",
            "palm_facing": "Forward",
            "checklist": [
                {"label": "Internal Zero", "detail": "Must sign explicit 0 in numbers like 101 or 205", "type": "key"},
                {"label": "Trailing Zero", "detail": "Absorbed into C (hundred) or palm-tap (thousand)", "type": "orientation"}
            ],
            "steps": [
                "Identify if the zero is internal (between digits) or trailing.",
                "For internal zeros (e.g. 101), sign explicit 0.",
                "For trailing zeros (e.g. 100), use the morphological C pullback."
            ],
            "dont_confuse_with": "Letter O (Zero represents numerical place value absence)."
        }
    },
    {
        "id": "asl_ordinals",
        "name": "Ordinal Numbers: 1st-9th",
        "symbol": "1st-9th",
        "type": "dynamic",
        "category": "advanced_numbers",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Ordinal numbers (1st, 2nd, 3rd, 4th, 5th, 6th, 7th, 8th, 9th) in ASL are produced by forming the base digit with palm facing forward, then twisting the wrist inward toward the signer.",
        "hand_orientation": "Starts palm forward, twists inward toward signer.",
        "movement": "Form base digit (1–9) and twist wrist sharply inward toward chest.",
        "common_errors": "Signing ordinals statically without the inward wrist twist.",
        "tips": "A quick inward twist turns any cardinal digit (1-9) into an ordinal (1st-9th).",
        "visual_guide": {
            "handshape_name": "Inward Wrist Twist Ordinal Rule",
            "palm_facing": "Starts forward, twists sharply inward",
            "checklist": [
                {"label": "Base Digit", "detail": "Form standard digit 1 through 9", "type": "key"},
                {"label": "Twist", "detail": "Rotate wrist inward toward signer's body", "type": "motion"},
                {"label": "Meaning", "detail": "Changes cardinal (one) to ordinal (first)", "type": "orientation"}
            ],
            "steps": [
                "Form the base digit (e.g. 1 for first, 2 for second).",
                "Hold with palm facing forward.",
                "Twist your wrist sharply inward toward your chest."
            ],
            "dont_confuse_with": "Cardinal numbers—cardinal numbers do not have the inward ordinal twist."
        }
    },

    # =========================================================================
    # 8. CONVERSATIONAL WORDS & PHRASES (8 SIGNS)
    # =========================================================================
    {
        "id": "asl_hello",
        "name": "Hello",
        "symbol": "HELLO",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Beginner",
        "target_window_sec": 2.0,
        "description": "Bring an open flat hand to your temple (fingers glued, thumb tucked), then move it forward and outward in a friendly salute gesture.",
        "hand_orientation": "Palm facing outward/forward, starting near the eyebrow/temple.",
        "movement": "Move the hand forward and outward about 6-8 inches in a confident salute arc.",
        "common_errors": "Starting too far from the head or waving fingers.",
        "tips": "Think of a relaxed, polite military salute extending outward.",
        "visual_guide": {
            "handshape_name": "Open Flat Hand (Salute)",
            "palm_facing": "Outward and slightly forward",
            "checklist": [
                {"label": "Start Position", "detail": "Fingertips touch or hover near temple/eyebrow", "type": "anchor"},
                {"label": "Fingers", "detail": "All four fingers straight and pressed together", "type": "extended"},
                {"label": "Movement", "detail": "Arc smoothly forward and outward about 6-8 inches", "type": "motion"}
            ],
            "steps": [
                "Place fingertips of your flat dominant hand near your temple.",
                "Press fingers firmly together with palm facing outward.",
                "Extend your hand smoothly forward and away from your forehead."
            ],
            "dont_confuse_with": "Goodbye (Goodbye waves open and closed; Hello moves outward in a salute arc)."
        }
    },
    {
        "id": "asl_goodbye",
        "name": "Goodbye",
        "symbol": "BYE",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Beginner",
        "target_window_sec": 2.0,
        "description": "Hold an open flat hand at shoulder height facing forward, and repeatedly fold all four fingers down toward the palm and open them back up.",
        "hand_orientation": "Palm facing forward toward conversational partner at chest/shoulder level.",
        "movement": "Hinged waving motion: open flat hand &rarr; fingers fold down &rarr; open again.",
        "common_errors": "Waving the wrist side to side (which can mean 'no' or casual greeting).",
        "tips": "Wave by bending all four fingers down to the palm twice.",
        "visual_guide": {
            "handshape_name": "Open-to-Folded Wave Hand",
            "palm_facing": "Forward toward conversational partner",
            "checklist": [
                {"label": "Position", "detail": "Hand raised at shoulder level facing forward", "type": "anchor"},
                {"label": "Hinge Motion", "detail": "Fold fingers at base knuckles downward and open back up twice", "type": "motion"},
                {"label": "Thumb", "detail": "Extended out to side naturally", "type": "extended"}
            ],
            "steps": [
                "Raise your flat dominant hand to shoulder height, palm forward.",
                "Bend all four fingers down toward your palm.",
                "Open fingers back up straight; repeat the flapping wave twice."
            ],
            "dont_confuse_with": "Hello (Hello starts at temple; Goodbye waves in open space at shoulder height)."
        }
    },
    {
        "id": "asl_thank_you",
        "name": "Thank You",
        "symbol": "THANKS",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Beginner",
        "target_window_sec": 2.0,
        "description": "Touch the fingertips of your flat open dominant hand to your chin or lips, then move the hand downward and outward toward the person you are thanking.",
        "hand_orientation": "Starts with fingertips on chin/lips, palm facing inward; finishes with palm facing upward/forward.",
        "movement": "Move outward and slightly downward from chin toward conversational partner.",
        "common_errors": "Starting from forehead (which means 'Good') instead of the chin.",
        "tips": "Always start directly on the chin/lips and extend forward warmly.",
        "visual_guide": {
            "handshape_name": "Flat Hand from Chin Outward",
            "palm_facing": "Inward on chin, finishing palm up/forward",
            "checklist": [
                {"label": "Start Anchor", "detail": "Fingertips touch center of chin or lower lip", "type": "anchor"},
                {"label": "Forward Arc", "detail": "Extend hand outward and slightly down toward partner", "type": "motion"},
                {"label": "Expression", "detail": "Slight polite head nod and friendly eye contact", "type": "facial"}
            ],
            "steps": [
                "Place fingertips of flat dominant hand lightly on your chin.",
                "Keep fingers together and straight.",
                "Move hand smoothly forward and outward toward the other person."
            ],
            "dont_confuse_with": "Good / Well (Good uses base hand support; Thank You extends freely toward the partner)."
        }
    },
    {
        "id": "asl_please",
        "name": "Please",
        "symbol": "PLEASE",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Beginner",
        "target_window_sec": 2.5,
        "description": "Place the palm of your flat dominant hand on the center of your chest and rub in a gentle clockwise circular motion.",
        "hand_orientation": "Palm pressed flat against the chest, fingers together pointing diagonally up.",
        "movement": "Rub in a 4–5 inch clockwise circle across the chest twice.",
        "common_errors": "Making a fist instead of a flat open hand (fist on chest means 'Sorry').",
        "tips": "Flat palm on chest is 'Please'; closed fist on chest is 'Sorry'.",
        "visual_guide": {
            "handshape_name": "Flat Hand Chest Rub (Clockwise)",
            "palm_facing": "Pressed flat against center of sternum/chest",
            "checklist": [
                {"label": "Flat Hand", "detail": "Palm flat against chest, fingers glued together", "type": "extended"},
                {"label": "Circular Motion", "detail": "Rub clockwise 2–3 times in a smooth circle", "type": "motion"},
                {"label": "Contact", "detail": "Maintain gentle contact with chest throughout circle", "type": "key"}
            ],
            "steps": [
                "Place your open flat dominant hand on your chest.",
                "Keep your fingers pressed together.",
                "Rub your hand in a gentle circular clockwise motion twice."
            ],
            "dont_confuse_with": "Sorry (In 'Please', the hand is FLAT; in 'Sorry', the hand is a CLOSED FIST)."
        }
    },
    {
        "id": "asl_sorry",
        "name": "Sorry",
        "symbol": "SORRY",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Beginner",
        "target_window_sec": 2.5,
        "description": "Make an 'A' fist with your dominant hand, place the knuckles/palm side against the center of your chest, and rub in a circular motion.",
        "hand_orientation": "Fist pressed against the chest, thumb resting alongside index.",
        "movement": "Rub in a circular clockwise motion across the chest twice.",
        "common_errors": "Opening the hand flat (flat hand means 'Please', closed fist means 'Sorry').",
        "tips": "Closed fist on chest expresses remorse and apology.",
        "visual_guide": {
            "handshape_name": "Closed Fist Chest Rub",
            "palm_facing": "Fist knuckles pressed lightly to chest",
            "checklist": [
                {"label": "Fist Handshape", "detail": "Closed 'A' fist with thumb upright alongside", "type": "curled"},
                {"label": "Chest Contact", "detail": "Center of chest over heart", "type": "anchor"},
                {"label": "Circular Motion", "detail": "Rub clockwise twice in a circle", "type": "motion"}
            ],
            "steps": [
                "Form an 'A' fist with your dominant hand.",
                "Place the palm side of the fist against your chest.",
                "Rub in a small circular motion twice."
            ],
            "dont_confuse_with": "Please (Please is signed with a FLAT open palm; Sorry is signed with a FIST)."
        }
    },
    {
        "id": "asl_yes",
        "name": "Yes",
        "symbol": "YES",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Beginner",
        "target_window_sec": 2.0,
        "description": "Make an 'S' fist and bob/nod the wrist up and down twice, mimicking a nodding head.",
        "hand_orientation": "Knuckles facing forward at chest height, thumb over fingers.",
        "movement": "Bend wrist downward and upward twice like a head nodding.",
        "common_errors": "Moving the whole arm instead of hinging at the wrist.",
        "tips": "The fist represents a head nodding in agreement.",
        "visual_guide": {
            "handshape_name": "Fist Nodding (S-Handshape)",
            "palm_facing": "Knuckles forward toward conversational partner",
            "checklist": [
                {"label": "Fist", "detail": "'S' fist with thumb folded across front of fingers", "type": "curled"},
                {"label": "Hinge Nod", "detail": "Flex wrist downward and back up twice like nodding", "type": "motion"},
                {"label": "Head Concordance", "detail": "Accompany with a natural affirmative head nod", "type": "facial"}
            ],
            "steps": [
                "Make an 'S' fist at shoulder/chest height.",
                "Face knuckles forward.",
                "Nod the fist up and down twice from the wrist."
            ],
            "dont_confuse_with": "Knocking (Keep motion smooth from the wrist, not pounding a door)."
        }
    },
    {
        "id": "asl_no",
        "name": "No",
        "symbol": "NO",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Beginner",
        "target_window_sec": 2.0,
        "description": "Extend index and middle fingers together with thumb extended, then quickly snap them shut together twice onto the thumb pad.",
        "hand_orientation": "Palm facing forward, fingers snapping shut against thumb.",
        "movement": "Index and middle fingers snap down onto thumb twice crisply.",
        "common_errors": "Using only the index finger, or snapping too slowly.",
        "tips": "Snapping closed twice represents a firm, clear 'No'.",
        "visual_guide": {
            "handshape_name": "Two-Finger Snap onto Thumb",
            "palm_facing": "Forward toward partner",
            "checklist": [
                {"label": "Two Fingers", "detail": "Index and middle fingers extended together", "type": "extended"},
                {"label": "Snap Contact", "detail": "Snap fingertips firmly onto thumb pad twice", "type": "motion"},
                {"label": "Head Concordance", "detail": "Accompany with a subtle head shake", "type": "facial"}
            ],
            "steps": [
                "Hold index and middle fingers together with thumb open.",
                "Snap index and middle fingers down onto thumb pad.",
                "Open slightly and snap down a second time."
            ],
            "dont_confuse_with": "Number 20 (20 taps index and thumb; 'No' snaps BOTH index and middle onto thumb)."
        }
    },
    {
        "id": "asl_help",
        "name": "Help",
        "symbol": "HELP",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Intermediate",
        "target_window_sec": 2.0,
        "description": "Place a thumbs-up 'A' fist of your dominant hand onto the flat open palm of your non-dominant hand, then lift both together.",
        "hand_orientation": "Base hand flat palm-up; dominant hand 'thumbs up' resting on the palm.",
        "movement": "Lift both hands upward about 4-6 inches together.",
        "common_errors": "Lifting only the fist without supporting it on the base palm.",
        "tips": "The flat palm is literally 'lifting' and helping the fist up.",
        "visual_guide": {
            "handshape_name": "Two-Handed Palm Lift with Fist",
            "palm_facing": "Non-dominant palm up; dominant fist thumbs-up",
            "checklist": [
                {"label": "Base Hand", "detail": "Non-dominant hand flat, palm facing up", "type": "extended"},
                {"label": "Top Hand", "detail": "Dominant hand forms a thumbs-up 'A' fist on base palm", "type": "curled"},
                {"label": "Motion", "detail": "Lift both hands together upward 4–6 inches", "type": "motion"}
            ],
            "steps": [
                "Place non-dominant hand flat with palm facing upward.",
                "Rest dominant hand in a thumbs-up fist on top of the flat palm.",
                "Lift both hands upward together 4–6 inches."
            ],
            "dont_confuse_with": "Lifting only one hand—'Help' is an iconic two-handed lifting gesture."
        }
    },
    {
        "id": "asl_phrase_thank_you_very_much",
        "name": "Thank You Very Much",
        "symbol": "MANY THANKS",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Intermediate",
        "target_window_sec": 2.5,
        "description": "Touch fingertips of dominant flat hand to chin/lower lip with a polite head nod, then sweep outward emphatically toward your partner in a generous two-stage arc.",
        "hand_orientation": "Fingertips begin lightly touching chin, palm facing inward; sweeps forward and outward with palm facing upward.",
        "movement": "Emphatic two-stage forward and downward arc from chin toward conversational partner.",
        "common_errors": "Starting too low on chest or neglecting the polite forward nod.",
        "tips": "An emphatic, heartfelt extension of the standard 'Thank You' sign.",
        "sequence_steps": ["asl_thank_you", "asl_thank_you"],
        "visual_guide": {
            "handshape_name": "Emphatic Flat Hand Chin Sweep",
            "palm_facing": "Starts inward on chin, finishes palm up/forward",
            "checklist": [
                {"label": "Start Anchor", "detail": "Fingertips on chin or lower lip", "type": "anchor"},
                {"label": "Emphatic Sweep", "detail": "Arc smoothly forward and outward toward partner", "type": "motion"},
                {"label": "Expression", "detail": "Warm eye contact and polite head nod", "type": "facial"}
            ],
            "steps": [
                "Touch the fingertips of your dominant flat hand to your chin.",
                "Sweep your hand outward and forward toward the other person.",
                "Extend the motion with an affirmative, gracious nod."
            ],
            "dont_confuse_with": "Standard Thank You (Many Thanks has a deeper, more emphatic forward sweep)."
        }
    },
    {
        "id": "asl_phrase_nice_to_meet_you",
        "name": "Nice to Meet You",
        "symbol": "NICE MEET",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Intermediate",
        "target_window_sec": 3.0,
        "description": "Compound sign: Slide dominant flat hand forward across non-dominant palm ('NICE'), then point both index fingers upright and bring them together in center space ('MEET').",
        "hand_orientation": "Dominant flat hand on base palm, transitioning to two upright index fingers meeting.",
        "movement": "Horizontal forward slide across the base palm followed by central index finger convergence.",
        "common_errors": "Skipping the slide of 'Nice' or curling the index fingers for 'Meet'.",
        "tips": "First slide the palm cleanly for 'Nice', then bring the two index fingers together for 'Meet'.",
        "sequence_steps": ["asl_b", "asl_1"],
        "visual_guide": {
            "handshape_name": "Compound: Flat Palm Slide to Index Meet",
            "palm_facing": "Dominant palm down on base palm; index fingers face each other",
            "checklist": [
                {"label": "Nice Phase", "detail": "Dominant flat hand slides forward across base palm", "type": "motion"},
                {"label": "Meet Phase", "detail": "Both index fingers extend upright and converge together", "type": "anchor"},
                {"label": "Expression", "detail": "Friendly smile and greeting demeanor", "type": "facial"}
            ],
            "steps": [
                "Slide your flat dominant hand smoothly across your flat non-dominant palm.",
                "Extend both index fingers straight up like two people standing.",
                "Bring the two index fingers together in front of your chest until they touch."
            ],
            "dont_confuse_with": "Clean (Clean repeats the slide twice; Nice performs a single smooth forward slide)."
        }
    },
    {
        "id": "asl_phrase_see_you_later",
        "name": "See You Later",
        "symbol": "SEE LATER",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Intermediate",
        "target_window_sec": 2.8,
        "description": "Form a 'V' handshape pointing from beneath dominant eye forward toward partner ('SEE'), then transition into an 'L' handshape and flick forward from the wrist ('LATER').",
        "hand_orientation": "V-hand starts at cheek/eye level pointing forward; L-hand flicks forward from wrist.",
        "movement": "Forward arc from eye level transitioning into a crisp forward wrist hinge.",
        "common_errors": "Starting too far from the eye or neglecting the 'L' handshape flick.",
        "tips": "Eye gaze follows the V fingers toward your partner before the L flick.",
        "sequence_steps": ["asl_v", "asl_l"],
        "visual_guide": {
            "handshape_name": "Compound: V-Eye Point to L-Wrist Flick",
            "palm_facing": "V-palm faces inward near eye; L-palm faces forward",
            "checklist": [
                {"label": "See Phase", "detail": "V-handshape extends from under eye toward partner", "type": "anchor"},
                {"label": "Later Phase", "detail": "Transition to L-handshape and flick forward from wrist", "type": "motion"},
                {"label": "Pacing", "detail": "Fluid, continuous motion connecting the two signs", "type": "key"}
            ],
            "steps": [
                "Place fingertips of your 'V' hand near your dominant eye.",
                "Point the 'V' hand forward toward the other person ('See').",
                "Transition hand into an 'L' shape and flick forward at the wrist ('Later')."
            ],
            "dont_confuse_with": "Look (Look holds steady; See You Later transitions fluidly into the Later flick)."
        }
    },
    {
        "id": "asl_phrase_please_help_me",
        "name": "Please Help Me",
        "symbol": "PLEASE HELP ME",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Intermediate",
        "target_window_sec": 3.0,
        "description": "Place flat open palm on chest and rub in a clockwise circle ('PLEASE'), then rest a thumbs-up fist on flat base palm and lift both upward and inward toward yourself ('HELP ME').",
        "hand_orientation": "Flat palm on chest, transitioning to two-handed thumbs-up lift inward.",
        "movement": "Chest circle rub followed by upward lifting motion toward the signer.",
        "common_errors": "Lifting outward instead of inward toward yourself for 'Help Me'.",
        "tips": "Directional sign: Lifting toward your chest means 'help me'.",
        "sequence_steps": ["asl_please", "asl_help"],
        "visual_guide": {
            "handshape_name": "Compound: Chest Circle Rub to Inward Lift",
            "palm_facing": "Dominant palm on chest; base hand palm-up with fist atop",
            "checklist": [
                {"label": "Please Phase", "detail": "Flat palm rubs clockwise on chest", "type": "motion"},
                {"label": "Help Phase", "detail": "Dominant thumbs-up fist rests on base palm", "type": "anchor"},
                {"label": "Direction", "detail": "Lift both hands upward and inward toward yourself", "type": "motion"}
            ],
            "steps": [
                "Place your open dominant palm flat against your chest and rub in a circle.",
                "Place your non-dominant hand flat, palm facing upward.",
                "Rest your dominant thumbs-up fist on the palm and lift upward toward your chest."
            ],
            "dont_confuse_with": "Help You (Help You moves outward toward partner; Help Me lifts inward toward signer)."
        }
    },
    {
        "id": "asl_phrase_how_are_you",
        "name": "How Are You",
        "symbol": "HOW ARE YOU",
        "type": "dynamic",
        "category": "conversational",
        "difficulty": "Intermediate",
        "target_window_sec": 2.8,
        "description": "Hold curved hands in front of chest with back of knuckles touching, roll hands outward so palms face upward ('HOW'), then extend dominant index finger outward pointing directly to partner ('YOU').",
        "hand_orientation": "Curved knuckles touching rotating to open palms up, then index pointing forward.",
        "movement": "Outward rolling rotation followed by direct forward index point.",
        "common_errors": "Omitting the outward roll of 'How' or pointing with multiple fingers.",
        "tips": "Accompany with a curious, friendly facial expression with slightly tilted head.",
        "sequence_steps": ["asl_c", "asl_1"],
        "visual_guide": {
            "handshape_name": "Compound: Knuckle Roll to Index Point",
            "palm_facing": "Knuckles face each other rotating palms up, then index points forward",
            "checklist": [
                {"label": "How Phase", "detail": "Curved hands touch at knuckles and roll outward to palms up", "type": "motion"},
                {"label": "You Phase", "detail": "Dominant index finger points directly forward to partner", "type": "anchor"},
                {"label": "Expression", "detail": "Raised eyebrows and inquiring head tilt", "type": "facial"}
            ],
            "steps": [
                "Hold both hands curved in front of your chest with back of knuckles touching.",
                "Roll both hands forward and outward until palms are facing upward.",
                "Point your dominant index finger directly forward toward your partner."
            ],
            "dont_confuse_with": "What (What shakes open palms; How rolls curved hands outward from knuckles)."
        }
    }
]

def get_all_signs() -> List[Dict[str, Any]]:
    return ASL_SIGNS

def get_sign_by_id(sign_id: str) -> Optional[Dict[str, Any]]:
    for s in ASL_SIGNS:
        if s["id"] == sign_id:
            return s
    return None

def get_signs_by_category(category: str) -> List[Dict[str, Any]]:
    return [s for s in ASL_SIGNS if s["category"] == category]

def get_signs_by_type(sign_type: str) -> List[Dict[str, Any]]:
    return [s for s in ASL_SIGNS if s["type"] == sign_type]
