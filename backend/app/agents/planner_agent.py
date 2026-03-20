"""
Planner Agent — LangGraph orchestrator.

Analyses the user's request via LLM to decide which sub-agents to
invoke, then routes execution and aggregates the final response.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

from langgraph.graph import END, StateGraph

from app.agents.document_agent import run_document_agent
from app.agents.research_agent import run_research_agent
from app.agents.state import AgentState
from app.agents.task_agent import run_task_agent
from app.agents.calendar_agent import run_calendar_agent
from app.agents.notion_agent import run_notion_agent
from app.agents.email_agent import run_email_agent
from app.core.llm import get_llm

logger = logging.getLogger(__name__)

VALID_AGENTS = {"document", "research", "task", "calendar", "notion", "email"}


# ── Planning Node ─────────────────────────────────────
async def plan_node(state: AgentState) -> AgentState:
    """
    Use the LLM to analyse the user's request and decide which
    sub-agents should handle it.
    """
    user_input = state.get("user_input", "")
    has_documents = state.get("has_documents", False)

    # Autonomous workflow trigger
    if user_input.startswith("SYSTEM_TRIGGER:"):
        state["plan"] = ["calendar", "notion", "email"]
        state["results"] = state.get("results", {})
        logger.info("Plan: %s (System Trigger)", state["plan"])
        return state

    llm = get_llm()
    prompt = (
        "You are a planning assistant. Analyse the user's request and decide "
        "which agents should handle it. Available agents:\n\n"
        "- \"document\": Use when the user asks about their uploaded documents, "
        "wants to search files, or needs information from their PDFs.\n"
        "- \"research\": Use when the user asks a general knowledge question, "
        "needs research, explanations, or information not in their documents.\n"
        "- \"task\": Use when the user wants to create action items, to-do lists, "
        "task breakdowns, or project plans.\n\n"
        "You may select multiple agents if the request spans multiple areas.\n"
        "Respond with ONLY a JSON array of agent names, e.g. [\"research\", \"task\"]\n\n"
        f"User request: {user_input}\n\n"
        "Agents to invoke:"
    )

    try:
        response = await llm.ainvoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)

        # Parse the JSON array from the response
        content = content.strip()
        # Handle cases where LLM wraps in markdown code blocks
        if content.startswith("```"):
            content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

        plan = json.loads(content)

        # Validate and filter
        if isinstance(plan, list):
            plan = [a for a in plan if a in VALID_AGENTS]
        else:
            plan = ["research"]  # fallback

        if not plan:
            plan = ["research"]  # fallback to research if nothing matches

    except Exception as exc:
        logger.warning("Plan parsing failed (%s), falling back to research.", exc)
        plan = ["research"]

    # Always include document agent when user has uploaded documents
    # so RAG search supplements every query automatically
    if has_documents and "document" not in plan:
        plan.insert(0, "document")

    state["plan"] = plan
    state["results"] = state.get("results", {})
    logger.info("Plan: %s (has_documents=%s)", plan, has_documents)
    return state


# ── Router Node ───────────────────────────────────────
async def route_agents(state: AgentState) -> AgentState:
    """
    Execute each agent in the plan sequentially.
    """
    plan = state.get("plan", [])

    agent_map = {
        "document": run_document_agent,
        "research": run_research_agent,
        "task": run_task_agent,
        "calendar": run_calendar_agent,
        "notion": run_notion_agent,
        "email": run_email_agent,
    }

    for agent_name in plan:
        agent_fn = agent_map.get(agent_name)
        if agent_fn:
            try:
                state = await agent_fn(state)
            except Exception as exc:
                logger.error("Agent '%s' failed: %s", agent_name, exc)
                results = state.get("results", {})
                results[agent_name] = {
                    "response": f"Agent error: {str(exc)}",
                }
                state["results"] = results

    return state


# ── Aggregation Node ──────────────────────────────────
async def aggregate_node(state: AgentState) -> AgentState:
    """
    Combine all agent results into a single final response.
    """
    results = state.get("results", {})
    plan = state.get("plan", [])

    if len(results) == 1:
        # Single agent — use its response directly
        agent_name = list(results.keys())[0]
        state["final_response"] = results[agent_name].get("response", "")
    elif len(results) > 1:
        # Multiple agents — use LLM to synthesise
        llm = get_llm()

        parts = []
        for agent_name, result in results.items():
            parts.append(
                f"[{agent_name.upper()} AGENT]\n{result.get('response', 'No output')}"
            )

        combined = "\n\n".join(parts)
        prompt = (
            "You are a helpful assistant. Multiple agents have processed the "
            "user's request. Combine their outputs into a single, coherent, "
            "well-structured response. Do not mention the agents by name.\n\n"
            f"User request: {state.get('user_input', '')}\n\n"
            f"Agent outputs:\n{combined}\n\n"
            "Combined response:"
        )

        try:
            response = await llm.ainvoke(prompt)
            answer = response.content if hasattr(response, "content") else str(response)
            state["final_response"] = answer
        except Exception as exc:
            logger.error("Aggregation failed: %s", exc)
            # Fallback: concatenate raw outputs
            state["final_response"] = combined
    else:
        state["final_response"] = "I couldn't process your request. Please try again."

    return state


# ── Graph Builder ─────────────────────────────────────
def build_agent_graph() -> StateGraph:
    """
    Build and compile the LangGraph StateGraph for the planner.

    Flow: plan → route_agents → aggregate → END
    """
    graph = StateGraph(AgentState)

    graph.add_node("plan", plan_node)
    graph.add_node("route_agents", route_agents)
    graph.add_node("aggregate", aggregate_node)

    graph.set_entry_point("plan")
    graph.add_edge("plan", "route_agents")
    graph.add_edge("route_agents", "aggregate")
    graph.add_edge("aggregate", END)

    return graph.compile()
