import asyncio
from typing import Dict, List


class AgentController:
    MAX_HISTORY = 40

    def __init__(self, agents, loop):
        """
        agents = {
            "sonnet": _agent_sonnet,
            "haiku": _agent_haiku,
            "gemini": _run_gemini,
            "groq": _run_groq
        }
        """
        self.agents = agents
        self.loop = loop

        self.history: Dict[str, List] = {
            "sonnet": [],
            "haiku": [],
            "gemini": [],
            "groq": [],
        }

    def _trim(self, key: str):
        hist = self.history[key]
        if len(hist) > self.MAX_HISTORY:
            self.history[key] = hist[-(self.MAX_HISTORY // 2):]

    def run(self, model_key: str, prompt: str, images=None):
        coro = self._dispatch(model_key, prompt, images or [])
        return asyncio.run_coroutine_threadsafe(coro, self.loop)

    async def _dispatch(self, model_key: str, prompt: str, images: List[str]):
        if model_key == "gemini":
            return await self._run_gemini(prompt, images)
        elif model_key == "groq":
            return await self._run_groq(prompt)
        elif model_key == "sonnet":
            return await self._run_claude(prompt, "sonnet")
        else:
            return await self._run_claude(prompt, "haiku")

    async def _run_claude(self, prompt: str, variant: str):
        agent = self.agents[variant]

        result = await agent.run(
            prompt,
            deps=None,
            message_history=self.history[variant]
        )

        calls = []
        for msg in result.new_messages():
            if hasattr(msg, "parts"):
                for part in msg.parts:
                    if hasattr(part, "tool_name"):
                        calls.append(f"🔧 {part.tool_name}")

        self.history[variant] = list(result.all_messages())
        self._trim(variant)

        return {
            "reply": result.output,
            "calls": calls,
            "model": variant
        }

    async def _run_gemini(self, prompt: str, images: List[str]):
        runner = self.agents["gemini"]

        reply, new_hist, calls = await runner(
            prompt,
            self.history["gemini"],
            images,
            None
        )

        self.history["gemini"] = new_hist
        self._trim("gemini")

        return {
            "reply": reply,
            "calls": calls,
            "model": "gemini"
        }

    async def _run_groq(self, prompt: str):
        runner = self.agents["groq"]

        reply, new_hist, calls = await runner(
            prompt,
            self.history["groq"],
            None
        )

        self.history["groq"] = new_hist
        self._trim("groq")

        return {
            "reply": reply,
            "calls": calls,
            "model": "groq"
        }