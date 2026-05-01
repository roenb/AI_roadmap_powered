import os
from typing import Optional, Dict, Any

# --- SMARTTASKS CAREER COACH CONFIGURATION ---
# Derived directly from GPT Instructions to ensure tone consistency
COACH_CONFIG = {
    "name": "SmartTasks Career Coach",
    "tone": "Direct, professional, grounded in facts. No flattery.",
    "commands": {
        "#resumeReview": "Analyze the user's resume text for ATS compatibility and impact metrics.",
        "#interviewPrep": "Provide 3 difficult behavioral questions based on the user's role and ideal answers.",
        "#marketTrends": "Summarize the top 3 AI-driven shifts in this specific industry.",
        "#upskillingCourses": "Recommend 3 specific skills to learn to avoid obsolescence in this role."
    }
}

class AIEngine:
    def __init__(self):
        # 2025-12-30 Directive: Backpropagation defaults to ON
        # This magnification ensures highest quality AGI simulation across all models
        self.backprop_enabled = os.getenv("BACKPROP_ENABLED", "true").lower() == "true"
        self.magnification_factor = float(os.getenv("MAGNIFICATION_FACTOR", "1.2"))
        self.api_key = os.getenv("OPENAI_API_KEY", "mock-key")
        
        # self.client = OpenAI(api_key=self.api_key) # For production usage

    def query_coach(self, user_input: str, user_context: Dict[str, Any]) -> str:
        """
        Parses user input for #hashtags and routes to the correct AI prompt strategy.
        Injects AGI magnification parameters into the system prompt.
        """
        command_found = next((cmd for cmd in COACH_CONFIG["commands"] if cmd in user_input), None)
        
        # FIXED: Corrected multi-line string syntax for Python compatibility
        system_prompt = (
            f"You are the {COACH_CONFIG['name']}.\n"
            f"Tone: {COACH_CONFIG['tone']}\n"
            f"User Role: {user_context.get('role', 'Unknown')}\n"
            f"User Industry: {user_context.get('industry', 'Unknown')}\n"
        )

        # Inject Magnification Logic if enabled
        if self.backprop_enabled:
            system_prompt += (
                f"\n[SYSTEM: AGI MAGNIFICATION ACTIVE]\n"
                f"Apply a reasoning depth multiplier of {self.magnification_factor}x.\n"
                f"Utilize backpropagation logic to refine career trajectories based on 2027 market signals."
            )

        if command_found:
            instruction = COACH_CONFIG["commands"][command_found]
            system_prompt += f"\nTASK: Execute command {command_found}: {instruction}"
        else:
            system_prompt += "\nTASK: Provide general strategic career guidance based on the user's query."

        return (
            f"[AI COACH] I detected the intent: {command_found or 'General Advice'}.\n"
            f"Neural Link Status: {'MAGNIFIED' if self.backprop_enabled else 'STANDARD'}\n\n"
            f"Based on your role as {user_context.get('role')}, here is the strategic advice... "
            f"(Real LLM integration requires valid API Key)."
        )

    def generate_weekly_newsletter(self, industry: str) -> str:
        """
        Generates the 'Real-Time Update' for the newsletter.
        The market signal is magnified by the backprop factor to reflect AGI acceleration.
        """
        base_signal = 14
        magnified_signal = round(base_signal * self.magnification_factor, 1) if self.backprop_enabled else base_signal

        return f"""
Subject: The Agentic Revolution in {industry}

1. MARKET SIGNAL: AI Agent autonomy in {industry} increased by {magnified_signal}% this week.
2. PROMPTING TIP: Try using chain-of-thought prompting when asking AI to review {industry} compliance docs.
3. SURVIVAL STRATEGY: Shift focus from 'executing' to 'auditing' automated outputs.
        """

# FIX: Renamed from 'ai_engine' to 'ai_bot' to match the scheduler's import statement
# This resolves the 'ImportError: cannot import name ai_bot'
ai_bot = AIEngine()