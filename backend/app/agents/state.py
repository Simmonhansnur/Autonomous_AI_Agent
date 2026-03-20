"""
Shared agent state definition for LangGraph.

All agents read from and write to this typed dictionary as they
execute within the LangGraph StateGraph.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class AgentState(TypedDict, total=False):
    """
    State shared across all agents in a single LangGraph execution.

    Fields
    ------
    user_input : str
        The original user request.
    user_id : str
        Authenticated user's MongoDB ObjectId (string).
    plan : list[str]
        List of agent names the planner decided to invoke
        (e.g. ["document", "task"]).
    results : dict
        Accumulated outputs keyed by agent name.
    final_response : str
        The aggregated answer returned to the user.
    error : str | None
        Error message if something went wrong.
    """

    user_input: str
    user_id: str
    has_documents: bool
    action_context: Dict[str, Any]
    plan: List[str]
    results: Dict[str, Any]
    final_response: str
    error: Optional[str]
