"""
Agent service — orchestrates the LangGraph planner execution.
"""

from __future__ import annotations

import logging
from typing import Any, Dict

from app.agents.planner_agent import build_agent_graph
from app.agents.state import AgentState

logger = logging.getLogger(__name__)


async def process_request(
    user_id: str,
    user_input: str,
) -> Dict[str, Any]:
    """
    Run the user's request through the LangGraph planner agent.

    Returns a dict with final_response, plan, and agent_results.
    """
    # Build initial state
    initial_state: AgentState = {
        "user_input": user_input,
        "user_id": user_id,
        "has_documents": False,
        "plan": [],
        "results": {},
        "final_response": "",
        "error": None,
    }

    # Build and execute the graph
    try:
        graph = build_agent_graph()
        final_state = await graph.ainvoke(initial_state)
    except Exception as exc:
        logger.error("Agent pipeline failed: %s", exc)
        return {
            "final_response": "I'm sorry, I encountered an error processing your request. Please try again.",
            "plan": [],
            "agent_results": {"error": str(exc)},
        }

    logger.info(
        "Agent pipeline completed. Plan: %s",
        final_state.get("plan", []),
    )

    return {
        "final_response": final_state.get("final_response", ""),
        "plan": final_state.get("plan", []),
        "agent_results": final_state.get("results", {}),
    }
