"""
Notion Agent — responsible for saving structured data and summaries to Notion.
"""
from __future__ import annotations

import json
import logging
from app.agents.state import AgentState
from app.tools.notion_tools import create_notion_page

logger = logging.getLogger(__name__)

async def run_notion_agent(state: AgentState) -> AgentState:
    """
    Extract meeting summary from the calendar results and save it to Notion.
    """
    results = state.get("results", {})
    action_context = state.get("action_context", {})
    
    try:
        # Check if there is calendar output to process
        calendar_result = results.get("calendar", {})
        if not calendar_result.get("response"):
            results["notion"] = {"response": "No meeting data provided to save."}
            state["results"] = results
            return state
            
        # Parse the structured JSON output from calendar_agent
        try:
            meeting_data = json.loads(calendar_result["response"])
        except ValueError:
            meeting_data = {"event": "Unknown Event", "summary": calendar_result["response"]}

        title = f"Meeting Notes: {meeting_data.get('event', 'General Sync')}"
        content = meeting_data.get('summary', 'No summary generated.')
        
        # Execute the required action via Notion API
        response = await create_notion_page(title=title, content=content)
        
        if response.get("success"):
            results["notion"] = {
                "response": f"Successfully backed up meeting notes to Notion ({response.get('url')}).",
                "notion_url": response.get("url")
            }
        else:
            results["notion"] = {
                "response": f"Failed to save to Notion: {response.get('error')}",
                "notion_url": None
            }
        
    except Exception as exc:
        logger.error("Notion agent error: %s", exc)
        results["notion"] = {"response": f"Failed to save to Notion: {str(exc)}"}

    state["results"] = results
    return state
