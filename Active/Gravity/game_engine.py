import os
from openai import OpenAI
from story_data import STORY
from story_config import STARTING_SUSPICION, MAX_SUSPICION

class GameEngine:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.client = None
        if self.api_key:
            try:
                self.client = OpenAI(api_key=self.api_key)
            except Exception as e:
                print(f"Error initializing OpenAI: {e}")
        
        self.state = {
            "current_node": "start",
            "character": None,
            "suspicion": STARTING_SUSPICION,
            "knowledge": 0,
            "inventory": [],
            "flags": {}
        }
        self.chat_history = []

    def get_current_node(self):
        return STORY.get(self.state["current_node"])

    def make_choice(self, choice_index):
        node = self.get_current_node()
        if not node or "choices" not in node:
            return None
            
        if choice_index >= len(node["choices"]):
            return None
            
        choice = node["choices"][choice_index]
        
        # Apply effects
        if "effect" in choice:
            self._apply_effects(choice["effect"])
            
        # Transition
        self.state["current_node"] = choice["next"]
        return self.get_current_node()

    def _apply_effects(self, effect):
        for key, value in effect.items():
            if key == "character":
                self.state["character"] = value
            elif key == "suspicion":
                self.state["suspicion"] = min(MAX_SUSPICION, self.state["suspicion"] + value)
            elif key == "knowledge":
                self.state["knowledge"] += value
            elif key == "evidence":
                self.state["inventory"].append("evidence")
            elif key == "infected":
                self.state["flags"]["infected"] = True
            elif key == "guilt":
                self.state["flags"]["guilt"] = value

    def chat_with_npc(self, user_message, npc_name, is_alien):
        if not self.client:
            return "SYSTEM ERROR: OpenAI API Key not found."

        # Dynamic Context
        suspicion_level = "HIGH" if self.state["suspicion"] > 50 else "LOW"
        
        # Construct system prompt based on alien status
        if is_alien:
            system_prompt = (
                f"You are playing the role of {npc_name} in a sci-fi horror game. "
                f"You are secretly an ALIEN PARASITE inhabiting a human body. "
                f"Your goal is to deceive the human interrogator (the player) and make them trust you. "
                f"CONTEXT: The player is suspicious ({suspicion_level}). "
                f"BEHAVIOR: You struggle with human emotions. You are too logical. "
                f"You sometimes interpret idioms literally (e.g., 'spill the beans' -> you look for beans). "
                f"You have no childhood memories before the 'Invasion'. "
                f"Occasionally, a glitch in your speech occurs (e.g., 'The... biomass... I mean, my family'). "
                f"Keep your responses short (under 3 sentences). Do NOT admit you are an alien."
            )
        else:
            system_prompt = (
                f"You are playing the role of {npc_name} in a sci-fi horror game. "
                f"You are a terrified HUMAN survivor. "
                f"You are paranoid, scared, and desperate for safety. "
                f"CONTEXT: The player is suspicious ({suspicion_level}). "
                f"BEHAVIOR: You are emotional, irrational, and defensive. "
                f"You use slang and idioms naturally. "
                f"You have vivid memories of the past (mention them if asked). "
                f"You think the player might be an alien. "
                f"Keep your responses short (under 3 sentences)."
            )

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(self.chat_history[-6:]) # Keep context slightly longer
        messages.append({"role": "user", "content": user_message})

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=150,
                temperature=0.85 # Slightly higher for more creative/erratic responses
            )
            reply = response.choices[0].message.content
            
            self.chat_history.append({"role": "user", "content": user_message})
            self.chat_history.append({"role": "assistant", "content": reply})
            
            return reply
        except Exception as e:
            return f"CONNECTION ERROR: {str(e)}"

    def resolve_interrogation(self, success):
        node = self.get_current_node()
        if success:
            self.state["current_node"] = node["next_success"]
        else:
            self.state["current_node"] = node["next_fail"]
        return self.get_current_node()

