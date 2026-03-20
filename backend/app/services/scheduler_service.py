"""
Scheduler Service — Background job manager using APScheduler.

Runs tasks on an interval, like checking the calendar for upcoming meetings.
"""
import logging
from datetime import datetime, timedelta, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.agents.planner_agent import build_agent_graph
from app.agents.state import AgentState
from app.core.database import get_database

logger = logging.getLogger(__name__)

# Basic memory cache to prevent duplicate processing of the same event
processed_events = set()
scheduler = AsyncIOScheduler()

async def log_event(event_type: str, agent: str, details: str, status: str = "success"):
    """Helper to write autonomous system logs to MongoDB for the dashboard."""
    try:
        db = get_database()
        await db["system_logs"].insert_one({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "agent": agent,
            "details": details,
            "status": status
        })
    except Exception as exc:
        logger.error("Failed to write system log to DB: %s", exc)

async def check_calendar_job():
    """
    Background job to check the calendar.
    Runs every 5 minutes.
    """
    logger.info("Running background job: check_calendar_job")
    try:
        # In a real system, we'd query all active users. 
        # For this prototype, we'll run the agent with a generic system context.
        initial_state: AgentState = {
            "user_input": "SYSTEM_TRIGGER: Check calendar for upcoming meetings.",
            "user_id": "system",
            "has_documents": False,
            "action_context": {},
            "plan": [],
            "results": {},
            "final_response": "",
            "error": None,
        }
        
        graph = build_agent_graph()
        final_state = await graph.ainvoke(initial_state)
        
        # Check if events were found
        results = final_state.get("results", {})
        calendar_result = results.get("calendar", {})
        events = calendar_result.get("events_detected", [])
        
        if events:
            for event in events:
                event_id = event["title"]  # Use title as unique identifier since id is removed
                if event_id not in processed_events:
                    processed_events.add(event_id)
                    logger.info("🔔 [AUTONOMOUS ACTION] New event processed: %s", event["title"])
                    await log_event("meeting_detected", "calendar", f"Detected upcoming meeting: {event['title']}")
                    
                    # Log Notion and Email agent outputs
                    notion_result = results.get("notion", {})
                    if notion_result:
                        response_msg = notion_result.get("response", "")
                        logger.info("📝 %s", response_msg)
                        await log_event("notes_created", "notion", response_msg)
                        
                    email_result = results.get("email", {})
                    if email_result:
                        response_msg = email_result.get("response", "")
                        logger.info("📧 %s", response_msg)
                        await log_event("email_sent", "email", response_msg)
                else:
                    logger.debug("Event %s already processed.", event_id)
        else:
            logger.info("No new events to process.")
            
    except Exception as exc:
        logger.error("Error running calendar job: %s", exc)

def start_scheduler():
    """Start the APScheduler background jobs."""
    if not scheduler.running:
        scheduler.add_job(
            check_calendar_job,
            IntervalTrigger(minutes=5),
            id="calendar_check_job",
            replace_existing=True,
            # For testing, we start it almost immediately (10 secs)
            next_run_time=datetime.now(timezone.utc) + timedelta(seconds=10)
        )
        scheduler.start()
        logger.info("✅ APScheduler started: background jobs active.")

def stop_scheduler():
    """Stop the scheduler."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("👋 APScheduler shut down.")
