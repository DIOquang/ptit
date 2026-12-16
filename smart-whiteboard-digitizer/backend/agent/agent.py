"""
Agent Core
===========
Builds the LangChain Agent with tool calling (ReAct) architecture
and manages per-session conversation memory.

Usage:
    from agent.agent import chat_with_agent

    response = await chat_with_agent("Tìm bài về giao thoa sóng", "session-123")
"""

import logging
from typing import Dict, Optional

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import AgentExecutor, create_tool_calling_agent

from agent.config import OPENAI_API_KEY, AGENT_MODEL, MAX_HISTORY_MESSAGES
from agent.prompts import SYSTEM_PROMPT
from agent.tools import ALL_TOOLS

logger = logging.getLogger(__name__)


# ── Session Memory Manager ──────────────────────────────────────────────────


MAX_SESSIONS = 500


class SessionManager:
    """
    Manages per-session conversation history in memory.

    Each session is identified by a session_id string. History is stored
    as a list of LangChain message objects and trimmed to MAX_HISTORY_MESSAGES
    to prevent context overflow.

    Note: This is an in-memory store. History is lost on server restart.
    For production, consider using MongoDB-backed persistence.
    """

    def __init__(self):
        self._sessions: Dict[str, list] = {}

    def get_history(self, session_id: str) -> list:
        """Get chat history for a session, creating it if it doesn't exist."""
        if session_id not in self._sessions:
            self._sessions[session_id] = []
        return self._sessions[session_id]

    def add_messages(
        self, session_id: str, user_message: str, ai_response: str
    ) -> None:
        """Add a user-AI message pair to the session history."""
        history = self.get_history(session_id)
        if len(self._sessions) > MAX_SESSIONS:
            self._sessions.pop(next(iter(self._sessions)))  # bỏ phiên cũ nhất
        history.append(HumanMessage(content=user_message))
        history.append(AIMessage(content=ai_response))

        # Trim history to prevent context window overflow
        if len(history) > MAX_HISTORY_MESSAGES:
            # Keep only the last MAX_HISTORY_MESSAGES messages
            self._sessions[session_id] = history[-MAX_HISTORY_MESSAGES:]
            logger.debug(
                f"Trimmed session {session_id} history to "
                f"{MAX_HISTORY_MESSAGES} messages"
            )

    def clear_session(self, session_id: str) -> None:
        """Clear the history for a specific session."""
        if session_id in self._sessions:
            del self._sessions[session_id]
            logger.info(f"Cleared session: {session_id}")

    @property
    def active_sessions(self) -> int:
        """Return the number of active sessions."""
        return len(self._sessions)


# ── Singleton instances ─────────────────────────────────────────────────────

_session_manager = SessionManager()
_agent_executor: Optional[AgentExecutor] = None


def _create_agent() -> AgentExecutor:
    """
    Create the LangChain Agent with tool calling architecture.

    Returns:
        An AgentExecutor configured with GPT-4o, the three whiteboard tools,
        and a system prompt for the Smart Learning Assistant persona.
    """
    # Initialize the LLM
    llm = ChatOpenAI(
        model=AGENT_MODEL,
        temperature=0.3,  # Slightly creative but mostly factual
        openai_api_key=OPENAI_API_KEY,
        streaming=False,
    )

    # Create the prompt template with system message and chat history
    prompt = ChatPromptTemplate.from_messages(
        [
            SystemMessage(content=SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )

    # Create the tool-calling agent
    agent = create_tool_calling_agent(llm, ALL_TOOLS, prompt)

    # Wrap in an executor with error handling
    agent_executor = AgentExecutor(
        agent=agent,
        tools=ALL_TOOLS,
        verbose=False,
        handle_parsing_errors=True,
        max_iterations=5,  # Prevent infinite loops
        return_intermediate_steps=False,
    )

    logger.info(
        f"✅ Agent created with model={AGENT_MODEL}, "
        f"tools={[t.name for t in ALL_TOOLS]}"
    )
    return agent_executor


def get_agent() -> AgentExecutor:
    """Get or create the singleton AgentExecutor instance."""
    global _agent_executor
    if _agent_executor is None:
        _agent_executor = _create_agent()
    return _agent_executor


# ── Public API ──────────────────────────────────────────────────────────────


async def chat_with_agent(user_message: str, session_id: str) -> str:
    """
    Process a user message through the AI agent and return the response.

    This function:
    1. Retrieves or creates the session's chat history
    2. Invokes the agent with the message and history
    3. Stores the conversation turn in memory
    4. Returns the agent's text response

    Args:
        user_message: The user's input message.
        session_id: A unique identifier for the conversation session.

    Returns:
        The agent's response as a string.

    Raises:
        Exception: If the agent invocation fails.
    """
    agent = get_agent()
    history = _session_manager.get_history(session_id)

    logger.info(f"[Session: {session_id}] message received (history: {len(history)} messages)")

    try:
        # Invoke the agent with message and chat history
        result = await agent.ainvoke(
            {
                "input": user_message,
                "chat_history": history,
            }
        )

        ai_response = result.get("output", "I'm sorry, I cannot process this request at the moment.")

        # Store the conversation turn
        _session_manager.add_messages(session_id, user_message, ai_response)

        logger.info(f"[Session: {session_id}] Agent responded")

        return ai_response

    except Exception as e:
        logger.error(f"[Session: {session_id}] Agent invocation failed: {e}")
        raise


def clear_session(session_id: str) -> None:
    """Clear the conversation history for a specific session."""
    _session_manager.clear_session(session_id)


def get_active_sessions_count() -> int:
    """Return the number of active conversation sessions."""
    return _session_manager.active_sessions
