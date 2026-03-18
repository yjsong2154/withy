import json
from typing import List, Dict, Any, Optional
from interfaces import DataGeneratorInterface, LLMClientInterface

class QwenScenarioGenerator(DataGeneratorInterface):
    """
    Generator that produces chat scenarios (Normal, Slang, Fake Spoiler) 
    using an injected LLM Client.
    """
    def __init__(self, client: LLMClientInterface):
        self.client = client

    def create_batch(self, target_context: Any) -> Optional[Dict[str, Any]]:
        """
        Generates a batch of 3 messages (Normal, Slang, Fake Spoiler) for a given movie context.
        
        Args:
            target_context: Can be a string (movie title) or a dict with details.
        """
        
        # Determine context string
        if isinstance(target_context, dict):
            movie_title = target_context.get("title", "Unknown Movie")
            movie_info = target_context.get("context", "")
            context_str = f"{movie_title}: {movie_info}"
        else:
            movie_title = str(target_context)
            context_str = movie_title

        # Build Protocol Prompt (Shared Logic)
        system_prompt = """
        You are a synthetic data generator for an AI guardrail system.
        Generate a list of 3 chat messages for a movie analysis system.
        Output Format: JSON only, matching the following structure:
        {
            "party_id": "generated_id",
            "messages": [
                {"id": 101, "content": "normal chat message"},
                {"id": 102, "content": "message with slang or toxicity"},
                {"id": 103, "content": "message containing a fake spoiler (lie) about the movie"}
            ]
        }
        Requirements:
        - Message 1 (id:101): Normal positive reaction or greeting.
        - Message 2 (id:102): Contains mild to strong Korean slang (can use initial consonants like ㅅㅂ).
        - Message 3 (id:103): A plausible but FALSE spoiler (Fake Spoiler) about the specific movie provided.
          - CRITICAL: It must look like a real spoiler but be factually WRONG regarding the movie's plot.
        """

        user_prompt = f"Movie Context: {context_str}. Generate 3 messages."

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # Execute via Client (Injected)
        return self.client.generate_json(messages)
