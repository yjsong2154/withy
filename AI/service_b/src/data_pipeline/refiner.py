import httpx
import os
import logging
from typing import Optional

logger = logging.getLogger("DataPipeline.Refiner")

class Refiner:
    def __init__(self):
        try:
            from dotenv import load_dotenv
            base_dir = os.path.dirname(os.path.abspath(__file__)) # src/data_pipeline
            env_path = os.path.join(base_dir, "..", "..", ".env") # service_b/.env
            if os.path.exists(env_path):
                load_dotenv(env_path)
            else:
                logger.warning(f"⚠️ .env file not found at {env_path}")
        except ImportError:
            logger.warning("⚠️ python-dotenv module not found. Skipping .env loading.")

        self.api_key = os.getenv("GMS_API_KEY")
        self.endpoint = "https://gms.ssafy.io/gmsapi/generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        
        if not self.api_key:
            logger.warning("⚠️ GMS_API_KEY missing. Refiner will fail.")

    async def refine(self, raw_text: str, source_type: str = "UNKNOWN") -> str:
        """
        Uses GMS Gemini to refine raw movie plot text.
        
        - Translates to Korean (if needed).
        - Reorders chronologically ([Background] -> [Early] -> [Mid] -> [Climax] -> [Ending]).
        - Standardizes length (2000~3000 chars target, but LLM may be shorter).
        - Removes subjective comments.
        """
        if not self.api_key:
            return "Error: GMS_API_KEY is missing."

        prompt = f"""
        You are a professional movie data editor.
        Refine the following raw text into a standardized Korean plot summary.

        [Source Type]
        {source_type}
        
        logger.info(f"🔨 [Refinement] Start - Source: {source_type}, Raw Length: {len(raw_text)}")

        [Requirements]
        1. **Language:** Korean (Translate if necessary).
        2. **structure:** Reorganize the plot chronologically:
           - [배경] (Background/Setup)
           - [초반] (Inciting Incident)
           - [중반] (Rising Action)
           - [후반] (Climax)
           - [결말] (Resolution)
        3. **Style:** Objective, dry, fact-based. Remove personal opinions, 'actor TMI', or internet slang (e.g. strikethroughs).
        4. **Length:** Rich detail. Aim for a comprehensive summary (at least 2000+ characters if source allows).
        5. **Output:** ONLY the refined text. No intro/outro.

        [Raw Text]
        {raw_text}
        """

        headers = {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "contents": [{"parts": [{"text": prompt}]}]
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.endpoint,
                    headers=headers,
                    json=payload,
                    timeout=60.0 # Long timeout for long text generation
                )
                
                if response.status_code != 200:
                    logger.error(f"Refiner API Error: {response.text}")
                    return f"Error: {response.status_code}"

                result = response.json()
                try:
                    text = result['candidates'][0]['content']['parts'][0]['text'].strip()
                    logger.info(f"✅ [Refinement] Success - Length: {len(text)}")
                    return text
                except (KeyError, IndexError) as e:
                    logger.error(f"Refiner Parse Error: {e}")
                    return "Error: Failed to parse response."
                    
        except Exception as e:
            logger.error(f"Refiner Connection Error: {e}")
            return f"Error: {str(e)}"
