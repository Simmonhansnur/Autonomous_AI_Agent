"""
Notion Tools
Real implementation using the official Notion API via httpx.
"""
import httpx
import logging
from typing import Dict, Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)

def get_notion_headers(api_key: str) -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Notion-Version": "2022-06-28"
    }

async def find_parent_page(api_key: str) -> str:
    """Search the workspace for an accessible page to use as the root parent."""
    url = "https://api.notion.com/v1/search"
    payload = {
        "query": "",
        "filter": {"value": "page", "property": "object"},
        "sort": {"direction": "descending", "timestamp": "last_edited_time"}
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, headers=get_notion_headers(api_key), json=payload)
        response.raise_for_status()
        
        results = response.json().get("results", [])
        if not results:
            raise ValueError("No accessible pages found in Notion workspace. Ensure your integration is shared with at least one page.")
            
        # Return the most recently edited page ID
        return results[0]["id"]

async def create_notion_page(title: str, content: str) -> Dict[str, Any]:
    """
    Create a new page in Notion containing the meeting notes.
    """
    settings = get_settings()
    api_key = settings.NOTION_API_KEY
    parent_id = settings.NOTION_PARENT_ID
    
    logger.info("📝 Prepping REAL Notion Page Creation: '%s'", title)

    if not api_key:
        return {
            "success": False,
            "error": "NOTION_API_KEY is missing from environment."
        }

    try:
        # If no parent_id is specified in .env, dynamically search for one
        if not parent_id:
            logger.info("🔍 No NOTION_PARENT_ID defined. Searching for an accessible root page...")
            parent_id = await find_parent_page(api_key)
            logger.info(f"✅ Found root page: {parent_id}")

        # Chunk content into paragraph blocks (Notion limits text content to 2000 chars per block)
        # We split by double newline to preserve paragraphs
        paragraphs = content.split('\n\n')
        children_blocks = []
        for p in paragraphs:
            if not p.strip():
                continue
            
            # If a single paragraph is still > 2000 chars, truncate it for the block
            safe_text = p[:2000]
            
            children_blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": safe_text}}]
                }
            })

        payload = {
            "parent": {"type": "page_id", "page_id": parent_id},
            "properties": {
                "title": [
                    {
                        "text": {"content": title}
                    }
                ]
            },
            "children": children_blocks
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.notion.com/v1/pages",
                headers=get_notion_headers(api_key),
                json=payload
            )
            
            # Capture detailed Notion validation errors if any
            if response.status_code != 200:
                logger.error(f"❌ Notion API Error ({response.status_code}): {response.text}")
                response.raise_for_status()
                
            data = response.json()
            page_url = data.get("url", f"https://notion.so/{data.get('id', '').replace('-', '')}")
            
            logger.info("✅ 📝 Notion Page Created successfully! URL: %s", page_url)
            
            return {
                "success": True,
                "page_id": data.get("id"),
                "url": page_url,
                "title": title
            }

    except httpx.HTTPStatusError as e:
        error_msg = f"HTTP Error {e.response.status_code}: {e.response.text}"
        logger.error(f"❌ {error_msg}")
        return {"success": False, "error": error_msg}
    except Exception as exc:
        error_msg = f"Unexpected Error: {str(exc)}"
        logger.error(f"❌ {error_msg}")
        return {"success": False, "error": error_msg}
