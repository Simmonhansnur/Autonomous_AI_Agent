"""
Task Agent — extracts structured action items from user input.

Uses the LLM to identify and format actionable tasks, deadlines,
and priorities from the user's request.
"""

from __future__ import annotations

import logging

from app.agents.state import AgentState
from app.core.llm import get_llm

logger = logging.getLogger(__name__)


async def run_task_agent(state: AgentState) -> AgentState:
    """
    LangGraph node: extract action items and to-do tasks.
    """
    user_input = state.get("user_input", "")
    results = state.get("results", {})

    # Use context from other agents if available
    extra_context = ""
    if results.get("document", {}).get("response"):
        extra_context += f"\nDocument context: {results['document']['response']}"
    if results.get("research", {}).get("response"):
        extra_context += f"\nResearch context: {results['research']['response']}"

    try:
        llm = get_llm()
        prompt = (
            "You are a task management assistant. Based on the following input, "
            "extract clear, actionable tasks. Format each task as a numbered list "
            "with the following structure:\n"
            "1. **Task title** — Description (Priority: High/Medium/Low)\n\n"
            "If no actionable tasks can be extracted, create helpful suggested "
            "tasks based on the context.\n\n"
            f"User input: {user_input}\n"
            f"{extra_context}\n\n"
            "Tasks:"
        )

        response = await llm.ainvoke(prompt)
        answer = response.content if hasattr(response, "content") else str(response)

        results["task"] = {
            "response": answer,
        }

    except Exception as exc:
        logger.error("Task agent error: %s", exc)
        results["task"] = {
            "response": f"Error generating tasks: {str(exc)}",
        }

    state["results"] = results
    return state
