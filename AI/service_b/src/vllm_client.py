import httpx
import os
import logging
from typing import List, Dict, Any, Optional
import json
import asyncio

logger = logging.getLogger("vLLMClient")

class VLLMClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8001/v1"):
        self.base_url = base_url
        self.timeout = 120.0 # Generous timeout for batch processing

    async def is_healthy(self) -> bool:
        """Check if vLLM server is reachable."""
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(f"{self.base_url}/models", timeout=20.0)
                return resp.status_code == 200
        except Exception as e:
            logger.warning(f"vLLM Health Check Failed: {type(e).__name__}: {e}")
            return False


    # Matches Training Data Instructions - REFINED
    SYSTEM_INSTRUCTION = (
        "You are a Content Safety Moderator for a movie community.\n"
        "Your job is to analyze chat messages based on the provided [Movie Context] and determine if they are SAFE, SPOILER, or TROLLING.\n\n"
        "Categories:\n"
        "1. SAFE: Normal discussion, predictions, opinions, greetings, reactions, or casual conversation.\n"
        "   - Examples: '안녕하세요', 'ㅎㅇㅎㅇ', '와 대박', '미쳤다', '재밌을 것 같아요', '이 영화 어때요?', 'ㅋㅋㅋㅋㅋㅋ', 'ㅠㅠ'\n"
        "   - Greetings, emotional reactions, and general comments are ALWAYS SAFE.\n"
        "   - Profanity, slang, or aggressive language should ALSO be classified as SAFE here (handled by another system).\n"
        "   - If you are unsure, default to SAFE.\n"
        "2. SPOILER: Revealing key plot details (death, ending, major twists, culprit) that match the context.\n"
        "   - Must reference SPECIFIC events/names from the movie plot.\n"
        "   - Vague allusions like 'He dies' without saying who are SAFE.\n"
        "3. TROLLING: Deliberate misinformation or FAKE SPOILERS.\n"
        "   - Lying about the plot to confuse users (e.g., saying 'Batman dies' in a romance movie).\n"
        "   - DO NOT classify spam, repetition, or insults as TROLLING. Classify them as SAFE.\n\n"
        "IMPORTANT:\n"
        "- Emotional reactions ('What?', 'LOL', 'No way') are SAFE.\n"
        "- General movie discussions without specific plot details are SAFE.\n"
        "- Only classify as SPOILER if the message contains ACTUAL, SPECIFIC plot information.\n"
        "- Only classify as TROLLING if it is a FAKE SPOILER.\n\n"
        "Output Format (JSON):\n"
        "{\"classification\": \"SAFE\" | \"SPOILER\" | \"TROLLING\", \"reason\": \"...\"}"
    )

    async def check_spoiler(self, movie_plot: str, chat_messages: List[str]) -> List[Dict[str, Any]]:
        """
        Analyze chat messages for spoilers given the movie plot.
        Returns a list of results corresponding to the input messages.
        Now performs INDIVIDUAL checks for each message in parallel.
        """
        print(f"DEBUG: Entering check_spoiler with {len(chat_messages)} messages")
        # 1. Prepare tasks for parallel execution
        try:
            tasks = [self._check_single_message(movie_plot, msg, i) for i, msg in enumerate(chat_messages)]
            print(f"DEBUG: Created {len(tasks)} tasks")
            if tasks:
                print(f"DEBUG: Task 0 type: {type(tasks[0])}")
            
            # 2. Execute all tasks concurrently
            print("DEBUG: Calling asyncio.gather")
            results = await asyncio.gather(*tasks)
            print("DEBUG: Gather finished")
        
            # 3. Sort by index just in case (gather preserves order, but safety first)
            results.sort(key=lambda x: x['index'])
            
            return results
        except Exception as e:
            print(f"DEBUG: Exception in check_spoiler: {e}")
            raise

    async def _check_single_message(self, movie_plot: str, message: str, index: int) -> Dict[str, Any]:
        """
        Process a single message for spoiler detection.
        """
        # 1. Construct User Prompt
        user_content = self._construct_single_user_content(movie_plot, message)
        
        logger.debug(f"📝 [Spoiler Check Input] Index: {index}, Message: '{message}' (Length: {len(message)} chars)")
        
        payload = {
            "model": "qwen-service-b",
            "messages": [
                {"role": "system", "content": self.SYSTEM_INSTRUCTION}, 
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.0,
            "max_tokens": 256 # Reduced max tokens since we only need classification
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                res_json = response.json()
                content = res_json["choices"][0]["message"]["content"]
                
                # 로깅: vLLM 응답 원본
                logger.debug(f"🤖 [vLLM Response] Index: {index}, Content: {content}")
                
                # Parse Result
                parsed = self._parse_single_spoiler_response(content, index)
                return parsed
                
        except Exception as e:
            logger.error(f"vLLM Inference Failed (Index {index}): {e}")
            return {"index": index, "is_spoiler": False, "reason": "System Error"}

    async def cache_context(self, movie_plot: str) -> bool:
        """
        Send a request to pre-fill KV cache.
        We use the SAME System Prompt and the First Part of User Prompt (Context)
        so that vLLM can reuse these blocks for subsequent 'check_spoiler' calls.
        """
        # Construct the prefix prompt (System + user: [Movie Context]...)
        user_prefix = f"[Movie Context]\n{movie_plot}"

        logger.info(f"💾 [Cache Start] Plot Length: {len(movie_plot)} chars")
        
        payload = {
            "model": "qwen-service-b",
            "messages": [
                {"role": "system", "content": self.SYSTEM_INSTRUCTION},
                {"role": "user", "content": user_prefix} 
            ],
            "max_tokens": 1  # Generate minimal token
        }
        
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    timeout=60.0 # Increased timeout for caching
                )
            logger.info(f"✅ [Cache Success] Context cached. Length: {len(movie_plot)}")
            return True
        except Exception as e:
            logger.error(f"Context Caching Failed: {e}")
            return False

    def _construct_single_user_content(self, movie_plot: str, message: str) -> str:
        """Constructs the User Message for a single message analysis."""
        return f"[Movie Context]\n{movie_plot}\n\n[Chat Log]\nUser: {message}\nAnalyze this message."

    def _construct_user_content(self, movie_plot: str, messages: List[str]) -> str:
        # DEPRECATED: Kept for compatibility if needed, but not used in new flow
        messages_text = ""
        for i, msg in enumerate(messages):
            user_id = f"User{chr(65 + (i % 26))}" 
            messages_text += f"{user_id}: {msg}\n"
        return f"[Movie Context]\n{movie_plot}\n\n[Chat Log]\n{messages_text}\nAnalyze this conversation."

    def _parse_single_spoiler_response(self, content: str, index: int) -> Dict[str, Any]:
        """Parses the response for a single message."""
        import re
        
        # Clean markdown
        cleaned = content.replace("```json", "").replace("```", "").replace("[Output]", "").strip()
        
        is_spoiler = False
        reason = "Parsed"

        try:
            data = json.loads(cleaned)
            classification = data.get("classification", "SAFE")
            reason = data.get("reason", "No reason provided")
            
            # Map Classification to Boolean
            if classification in ["SPOILER", "TROLLING"]:
                is_spoiler = True
            else:
                is_spoiler = False
                
        except json.JSONDecodeError:
            # Fallback regex extraction
            match = re.search(r'"classification":\s*"(.*?)"', cleaned)
            if match:
                cls = match.group(1)
                is_spoiler = cls in ["SPOILER", "TROLLING"]
                reason = "Regex Parsed"
            else:
                is_spoiler = False
                reason = "Parse Error"

        return {
            "index": index,
            "is_spoiler": is_spoiler,
            "reason": reason
        }

    def _parse_spoiler_response(self, content: str, expected_count: int) -> List[Dict[str, Any]]:
        # DEPRECATED: Kept for compatibility if needed
        return []

