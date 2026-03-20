"""
Calendar tools — interacts with the REAL Google Calendar API.
"""
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']

def parse_event_time(dt_str: str) -> datetime:
    """Parse Google Calendar datetime strings into UTC timezone-aware datetimes."""
    if not dt_str:
        return datetime.min.replace(tzinfo=timezone.utc)
        
    if len(dt_str) == 10:  # Format: YYYY-MM-DD
        dt = datetime.strptime(dt_str, "%Y-%m-%d")
        return dt.replace(tzinfo=timezone.utc)
    
    # ISO 8601 format: 2026-03-20T21:43:19+05:30 or ending in Z
    if dt_str.endswith('Z'):
        dt_str = dt_str[:-1] + '+00:00'
        
    dt = datetime.fromisoformat(dt_str)
    return dt.astimezone(timezone.utc)

def get_calendar_events(time_min: datetime, time_max: datetime) -> List[Dict[str, Any]]:
    """
    Fetch REAL events from Google Calendar and explicitly filter them
    to ensure the EVENT START TIME is between time_min and time_max.
    """
    token_path = Path(__file__).resolve().parent.parent.parent / "token.json"
    
    if not token_path.exists():
        logger.warning("⚠️ Google Calendar Token not found. Please run `python scripts/auth_google.py`.")
        return []

    # Ensure our boundary times are UTC-aware
    if time_min.tzinfo is None:
        time_min = time_min.replace(tzinfo=timezone.utc)
    else:
        time_min = time_min.astimezone(timezone.utc)
        
    if time_max.tzinfo is None:
        time_max = time_max.replace(tzinfo=timezone.utc)
    else:
        time_max = time_max.astimezone(timezone.utc)

    try:
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        service = build('calendar', 'v3', credentials=creds)

        logger.info(f"📅 Fetching REAL calendar events from {time_min.isoformat()} to {time_max.isoformat()}")

        # We fetch a slightly wider window (past to future) from the API 
        # because the API filters by *overlap*, but we want to filter strictly by *start_time*.
        events_result = service.events().list(
            calendarId='primary', 
            timeMin=time_min.isoformat(),
            maxResults=50, 
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        events = events_result.get('items', [])
        logger.info(f"Debug: API returned {len(events)} total upcoming events filtering by overlap.")
        
        parsed_events = []
        seen_ids = set()
        now = time_min
        end_window = time_max
        
        for event in events:
            event_id = event['id']
            if event_id in seen_ids:
                continue
                
            start_str = event['start'].get('dateTime', event['start'].get('date'))
            end_str = event['end'].get('dateTime', event['end'].get('date'))
            title = event.get('summary', 'Untitled Event')
            
            logger.info(f"Debug: Checking event '{title}' with start time '{start_str}'")
            
            try:
                start_dt = parse_event_time(start_str)
                end_dt = parse_event_time(end_str)
            except Exception as e:
                logger.error(f"❌ Failed to parse time for '{title}': {e}")
                continue
            
            # 1. Include future events within the window: start_time >= now AND start_time <= end_window
            is_future_in_window = (start_dt >= now and start_dt <= end_window)
            
            # 2. Include ongoing events: start_time <= now AND end_time >= now
            is_ongoing = (start_dt <= now and end_dt >= now)
            
            if is_future_in_window or is_ongoing:
                status_label = "ONGOING" if is_ongoing else "FUTURE"
                logger.info(f"Debug: ✨ INCLUDED '{title}' [{status_label} | Start: {start_dt}]")
                
                attendees = [a.get('email') for a in event.get('attendees', []) if a.get('email')]
                
                parsed_events.append({
                    "title": title,
                    "time": f"{start_str} to {end_str}",
                    "attendees": attendees,
                    "description": event.get('description', '')
                })
                seen_ids.add(event_id)
                
                if len(parsed_events) >= 10:
                    break
            else:
                logger.info(f"Debug: ⏭️ SKIPPED '{title}' [OUTSIDE WINDOW | Start: {start_dt}]")
            
        logger.info("✅ Found %d events matching the filter criteria.", len(parsed_events))
        return parsed_events

    except HttpError as error:
        logger.error(f"❌ An error occurred calling Google Calendar API: {error}")
        return []
    except Exception as exc:
        logger.error(f"❌ Unexpected error in calendar tool: {exc}")
        return []
