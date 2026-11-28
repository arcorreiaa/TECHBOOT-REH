from typing import Dict, List

from prompts.system_prompt import SYSTEM_PROMPT_CANONICAL


class ConversationManager:
    """System prompt fixo + sliding window no histórico."""

    def __init__(self, system_prompt: str = SYSTEM_PROMPT_CANONICAL, max_turns: int = 6):
        self.system_prompt = system_prompt
        self.max_turns = max_turns
        self.consecutive_fallbacks = 0
        self.handoff_active = False
        self.last_tma: str | None = None

    def get_pruned_messages(self, history: List[Dict[str, str]]) -> List[Dict[str, str]]:
        pruned = [{"role": "system", "content": self.system_prompt}]
        max_messages = self.max_turns * 2
        recent = history[-max_messages:] if len(history) > max_messages else history
        pruned.extend(recent)
        return pruned

    def estimate_tokens(self, messages: List[Dict[str, str]]) -> int:
        return sum(len(m.get("content", "")) for m in messages) // 4