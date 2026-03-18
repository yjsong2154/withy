
import httpx
import os
import logging
from typing import List, Dict, Any

# Setup Logging
logger = logging.getLogger("SpringClient")

class SpringClient:
    def __init__(self):
        self.base_url = os.getenv("SPRING_API_URL", "http://localhost:8080")
        
    async def get_watch_history(self, user_id: int, size: int = 50) -> List[int]:
        """
        Fetch user watch history from Spring Server via System-to-System API.
        
        Args:
            user_id (int): The ID of the user to fetch history for.
            size (int): Number of history items to fetch (default: 50).
            
        Returns:
            List[int]: A list of content IDs viewed by the user.
        """
        api_key = os.getenv("SPRING_API_KEY")
        if not api_key:
             logger.warning("⚠️ SPRING_API_KEY not set in .env")
        
        url = f"{self.base_url}/api/v1/ai/users/{user_id}/histories"
        headers = {
            "Content-Type": "application/json",
            "X-API-KEY": api_key if api_key else ""
        }
        params = {"size": size}

        async with httpx.AsyncClient() as client:
            try:
                logger.info(f"📡 Requesting History for User {user_id} from: {url}")
                response = await client.get(url, headers=headers, params=params, timeout=5.0)
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"DEBUG: Full Response Data: {data}")
                    # Expected format: {"status": 200, "message": "...", "data": [{"contentId": 55, ...}, ...]}
                    history_list = data.get("data", [])
                    
                    # Extract contentId
                    content_ids = []
                    for item in history_list:
                        if isinstance(item, dict) and "contentId" in item:
                            content_ids.append(item["contentId"])
                    
                    logger.info(f"✅ Received {len(content_ids)} history items for User {user_id}.")
                    return content_ids
                else:
                    print(f"DEBUG: Status Code: {response.status_code}")
                    if response.status_code == 401:
                         print("DEBUG: Auth Failed (401)")
                    elif response.status_code == 403:
                         print("DEBUG: Forbidden (403)")
                    else:
                         print("DEBUG: Other Error")
                    
                    logger.error(f"❌ Failed to fetch history. Status: {response.status_code}")
                    return []
                    
            except httpx.RequestError as e:
                logger.error(f"⚠️ Connection Error to Spring Server: {e}")
                return []
            except Exception as e:
                logger.error(f"⚠️ Unexpected Error in SpringClient: {e}")
                return []
