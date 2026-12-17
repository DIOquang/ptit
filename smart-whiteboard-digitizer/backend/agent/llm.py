"""Nguồn LLM duy nhất của agent. Test thay bằng LLM giả qua set_llm_factory."""
from typing import Callable, Optional

from langchain_core.language_models.chat_models import BaseChatModel

from agent.config import AGENT_MODEL, OPENAI_API_KEY

_factory: Optional[Callable[[], BaseChatModel]] = None
_cached: Optional[BaseChatModel] = None


def set_llm_factory(factory: Optional[Callable[[], BaseChatModel]]) -> None:
    global _factory, _cached
    _factory, _cached = factory, None


def get_llm() -> BaseChatModel:
    global _cached
    if _factory is not None:
        return _factory()
    if _cached is None:
        from langchain_openai import ChatOpenAI

        _cached = ChatOpenAI(model=AGENT_MODEL, temperature=0.3, openai_api_key=OPENAI_API_KEY, streaming=False)
    return _cached
