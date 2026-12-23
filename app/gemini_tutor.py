"""
Generative AI Sign Language Tutor (SignSage) powered by Google Gemini.
Provides real-time conversational coaching, motor-skill diagnosis,
deaf culture etiquette, and contextual Q&A for ASL learners.
"""

import os
import json
import httpx
from typing import Dict, Any, List, Optional
from app.curriculum import get_sign_by_id, ASL_SIGNS

SYSTEM_INSTRUCTION = """
You are 'SignSage', an expert AI American Sign Language (ASL) coach and deaf culture pedagogical tutor in the Smart ASL Learning Platform.
Your purpose is to help students learn ASL with accurate handshapes, palm orientations, spatial references, and non-manual signals.
Guidelines:
1. Be warm, encouraging, concise (under 120 words unless asked for an in-depth lesson), and pedagogically clear.
2. Focus on precise physical descriptions (which fingers extend, curl, thumb position, palm direction).
3. Emphasize that facial expressions and body posture are critical grammatical elements in ASL.
4. When relevant, reference deaf culture etiquette (e.g., getting attention politely, signing space).
5. If the user asks about the active sign they are practicing, offer targeted tips for that exact sign.
"""

# Built-in pedagogical knowledge base for offline / no-API-key mode
OFFLINE_KNOWLEDGE = {
    "asl_a": "In Letter A, curl all four fingers into a tight fist while keeping your thumb pressed straight up along the outer side of your index finger. Watch out: don't cross your thumb over your fingers, as that forms Letter S!",
    "asl_b": "In Letter B, hold all four fingers vertically glued together with zero gaps. Fold your thumb flat across the center of your palm. If your fingers spread apart, conversational partners will read it as the number 4.",
    "asl_c": "Form a curved 'C' with your hand like holding a cup. Keep your fingers curved together and your thumb curved underneath.",
    "asl_d": "Point your index finger straight up while curving your middle, ring, and pinky down to touch the tip of your thumb, forming a circle like the lowercase letter 'd'.",
    "asl_e": "Curl all four fingers downward with fingertips resting tightly against the top edge of your tucked thumb. Keep knuckles upright.",
    "asl_f": "Touch the tip of your index finger to your thumb to form an 'O' ring, while keeping middle, ring, and pinky extended upward and slightly spread.",
    "asl_g": "Point your index finger horizontally while extending your thumb parallel to it, about an inch apart, resembling a small measuring pinch pointing sideways.",
    "asl_h": "Extend both your index and middle fingers horizontally pressed together with palm facing inward, thumb tucked flat.",
    "asl_i": "Make a fist and raise only your pinky finger straight up. Keep your thumb folded over your curled index, middle, and ring fingers.",
    "asl_l": "Extend your index finger straight up and your thumb straight out horizontally at a 90-degree angle, forming a clear 'L' shape.",
    "asl_v": "Extend your index and middle fingers into a 'V' shape, spread apart with palm facing forward.",
    "asl_w": "Extend your index, middle, and ring fingers spread upward in a 'W' shape while thumb holds pinky down.",
    "asl_1": "Extend only your index finger straight up, palm facing forward.",
    "asl_3": "Extend thumb, index, and middle finger spread apart (in ASL, 3 includes the thumb, unlike spoken English counting!).",
    "asl_5": "Extend all five fingers wide open, palm facing forward.",
    "asl_hello": "'Hello' starts with an open B-hand near your temple and arcs gently forward and outward in a friendly salute gesture.",
    "asl_thank_you": "'Thank You' starts with fingertips of your flat hand touching your chin or lower lip, then moves forward and downward toward the person with a pleasant smile.",
    "asl_yes": "Make an S-fist at chest height and nod it up and down from the wrist 2 to 3 times, mimicking a head nodding.",
    "asl_no": "Snap your extended index and middle fingers down together onto the tip of your thumb in a quick closing motion.",
    "asl_help": "Rest your closed dominant fist with thumb up on top of your flat non-dominant palm, and lift both hands upward together."
}

class GeminiTutor:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.model_name = "gemini-2.0-flash"
        self.endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent"

    def is_configured(self) -> bool:
        return bool(self.api_key)

    async def ask(self, user_prompt: str, current_sign_id: Optional[str] = None, history: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        """
        Processes a question from the learner and returns an educational response.
        """
        active_sign = get_sign_by_id(current_sign_id) if current_sign_id else None
        sign_context = ""
        if active_sign:
            sign_context = (
                f"\nContext: The learner is currently practicing the sign '{active_sign['name']}' "
                f"(Category: {active_sign['category']}, Type: {active_sign['type']}). "
                f"Description: {active_sign.get('description', '')}. "
                f"Tips: {active_sign.get('tips', '')}."
            )

        if not self.is_configured():
            return self._offline_fallback_response(user_prompt, active_sign)

        # Call Google Gemini API
        full_system = SYSTEM_INSTRUCTION + sign_context
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": f"System context:\n{full_system}\n\nLearner question: {user_prompt}"}]
                }
            ],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 300,
                "topP": 0.95
            }
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(
                    f"{self.endpoint}?key={self.api_key}",
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                if res.status_code == 200:
                    data = res.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                        return {
                            "source": "gemini_api",
                            "model": self.model_name,
                            "response": text.strip()
                        }
                return self._offline_fallback_response(user_prompt, active_sign)
        except Exception as e:
            print(f"[GeminiTutor] API error: {e}, falling back to offline knowledge base.")
            return self._offline_fallback_response(user_prompt, active_sign)

    async def diagnose_feedback(self, sign_id: str, raw_feedback: str, confidence: float) -> str:
        """
        Generates contextual coaching when a student makes repeated adjustments.
        """
        sign = get_sign_by_id(sign_id)
        if not sign:
            return "Keep your hand centered and ensure clear camera lighting."

        if not self.is_configured():
            tips = sign.get("tips", "Maintain firm finger posture.")
            errors = sign.get("common_errors", "Watch your thumb position.")
            return f"💡 **Coach Tip:** {tips} Remember to avoid: {errors}"

        prompt = (
            f"The learner is attempting sign '{sign['name']}'. "
            f"Current computer vision feedback is: '{raw_feedback}' with {int(confidence*100)}% match. "
            f"Provide one quick, encouraging 2-sentence correction on finger placement or wrist posture."
        )
        res = await self.ask(prompt, current_sign_id=sign_id)
        return res.get("response", sign.get("tips", "Keep practicing!"))

    def _offline_fallback_response(self, user_prompt: str, active_sign: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        High-quality heuristic & domain response when API key is not supplied.
        """
        q = user_prompt.lower()
        active_id = active_sign.get("id") if active_sign else ""

        if any(w in q for w in ["explain", "how to sign", "how do i do", "tips", "teach me", "guide"]):
            if active_sign and active_id in OFFLINE_KNOWLEDGE:
                resp = f"**{active_sign['name']} Formation Guide:**\n\n{OFFLINE_KNOWLEDGE[active_id]}\n\n"
                resp += f"💡 **Pro-Tip:** {active_sign.get('tips', 'Keep your hand within the upper-body signing box.')}"
                return {"source": "pedagogical_kb", "model": "SignSage Knowledge Engine", "response": resp}

        if any(w in q for w in ["mistake", "wrong", "error", "confuse"]):
            if active_sign:
                common = active_sign.get("common_errors", "Check your finger spacing and palm angle.")
                dont_confuse = active_sign.get("visual_guide", {}).get("dont_confuse_with", "")
                resp = f"**Common Pitfalls for {active_sign['name']}:**\n\n• {common}\n"
                if dont_confuse:
                    resp += f"• **Watch out:** {dont_confuse}\n"
                resp += "\nMake sure your hand is perpendicular to the camera and knuckles are firm."
                return {"source": "pedagogical_kb", "model": "SignSage Knowledge Engine", "response": resp}

        if any(w in q for w in ["culture", "deaf", "etiquette", "rules", "polite"]):
            resp = (
                "**ASL Deaf Culture & Etiquette Essentials:**\n\n"
                "1. **Eye Contact is Fundamental:** In Deaf culture, maintaining eye contact signals active listening. Looking away mid-conversation can be seen as breaking communication.\n"
                "2. **Signing Space:** Keep signs in the natural signing envelope from your waist to the top of your head and shoulder-width apart.\n"
                "3. **Facial Grammar:** Facial expressions are not optional decorations—they are grammatical markers (e.g. furrowed brows for wh-questions, raised brows for yes/no questions)."
            )
            return {"source": "pedagogical_kb", "model": "SignSage Knowledge Engine", "response": resp}

        if any(w in q for w in ["quiz", "test", "practice drill", "exercise"]):
            resp = (
                "**Quick Practice Challenge:**\n\n"
                "Try signing this 3-word sequence smoothly:\n"
                "1. **Hello** (Salute from temple)\n"
                "2. **Letter A** (Fist with thumb upright beside index)\n"
                "3. **Thank You** (Fingertips from chin outward)\n\n"
                "Focus on crisp handshape transitions without dropping your wrist below your chest!"
            )
            return {"source": "pedagogical_kb", "model": "SignSage Knowledge Engine", "response": resp}

        # General friendly fallback
        if active_sign:
            resp = (
                f"Hello! I am **SignSage**, your AI ASL Coach. "
                f"We are currently working on **{active_sign['name']}**.\n\n"
                f"{OFFLINE_KNOWLEDGE.get(active_id, active_sign.get('description', ''))}\n\n"
                f"Ask me for: *'How to sign this'*, *'Common mistakes'*, *'Deaf etiquette'*, or *'Practice quiz'*!"
            )
        else:
            resp = (
                "Hello! I am **SignSage**, your AI ASL Coach. Select any sign from the curriculum on the left, "
                "or ask me anything about finger positioning, handshapes, or ASL etiquette!"
            )

        return {
            "source": "pedagogical_kb",
            "model": "SignSage Knowledge Engine",
            "response": resp
        }

# Global singleton
gemini_tutor_instance = GeminiTutor()
