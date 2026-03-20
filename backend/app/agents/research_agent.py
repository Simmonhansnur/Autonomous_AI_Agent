"""
Research Agent — answers general knowledge and research questions.

Uses the LLM directly for research-style queries. Can be extended
with web search tools (Tavily, DuckDuckGo) when API keys are available.
"""

from __future__ import annotations

import logging

from app.agents.state import AgentState
from app.core.llm import get_llm

logger = logging.getLogger(__name__)


async def run_research_agent(state: AgentState) -> AgentState:
    """
    LangGraph node: answer research / general-knowledge questions.
    """
    user_input = state.get("user_input", "")
    results = state.get("results", {})

    try:
        llm = get_llm()
        prompt = (
            "You are a knowledgeable research assistant. Provide a thorough, "
            "well-structured answer to the following question. Include relevant "
            "details, examples, and actionable insights where appropriate.\n\n"
            f"Question: {user_input}\n\n"
            "Answer:"
        )

        response = await llm.ainvoke(prompt)
        answer = response.content if hasattr(response, "content") else str(response)

        results["research"] = {
            "response": answer,
        }

    except Exception as exc:
        logger.error("Research agent error: %s", exc)
        results["research"] = {
            "response": f"Error during research: {str(exc)}",
        }

    state["results"] = results
    return state
