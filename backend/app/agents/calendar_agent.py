"""
Calendar Agent — identifies upcoming meetings and decides on actions.

This agent connects to the Google Calendar tool and asks the LLM to format the brief.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone

from app.agents.state import AgentState
from app.core.llm import get_llm
from app.tools.calendar_tools import get_calendar_events

logger = logging.getLogger(__name__)

async def run_calendar_agent(state: AgentState) -> AgentState:
    """
    Check calendar for upcoming meetings and format action items.
    """
    results = state.get("results", {})
    
    try:
        # Check next 30 minutes for events
        now = datetime.now(timezone.utc)
        events = get_calendar_events(now, now + timedelta(minutes=30))
        
        if not events:
            results["calendar"] = {
                "response": "No upcoming meetings detected in the next 30 minutes.",
                "events_detected": []
            }
            state["results"] = results
            return state

        # If events found, ask LLM to generate a meeting brief and structure the output
        events_str = json.dumps(events, indent=2)
        llm = get_llm()
        
        prompt = (
            "You are a Calendar Agent for an autonomous system. "
            "The following upcoming meetings have been detected on the user's calendar:\n"
            f"{events_str}\n\n"
            "Generate a structured meeting brief for the user. "
            "Output the response in the following strict JSON format:\n"
            "{\n"
            '  "event": "<Event Title>",\n'
            '  "actions_performed": ["Generated meeting brief"],\n'
            '  "summary": "<A short brief about the meeting and participants>",\n'
            '  "next_actions": ["Prepare notes document", "Draft email to participants"]\n'
            "}\n"
            "Respond ONLY with valid JSON."
        )
        
        response = await llm.ainvoke(prompt)
        content = response.content.strip() if hasattr(response, "content") else str(response)

        # Handle LLM markdown wrapper
        if content.startswith("```json"):
            content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        elif content.startswith("```"):
            content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            
        parsed_response = json.loads(content)
        
        results["calendar"] = {
            "response": json.dumps(parsed_response, indent=2),
            "events_detected": events
        }
        
    except Exception as exc:
        logger.error("Calendar agent error: %s", exc)
        results["calendar"] = {
            "response": f"Error interacting with calendar: {str(exc)}",
            "events_detected": []
        }

    state["results"] = results
    return state
