import httpx
import os
import logging
import json
import asyncio
from typing import Optional

# 로깅 설정
logger = logging.getLogger("TranslationService")

class TranslationService:
    def __init__(self):
        # .env 파일 로드 (src 상위 디렉토리인 service_b에 위치)
        try:
            from dotenv import load_dotenv
            base_dir = os.path.dirname(os.path.abspath(__file__)) # src
            env_path = os.path.join(base_dir, "..", ".env")
            if os.path.exists(env_path):
                load_dotenv(env_path)
            else:
                logger.warning(f"⚠️ .env file not found at {env_path}")
        except ImportError:
            logger.warning("⚠️ python-dotenv module not found. Skipping .env loading.")
            
        # GMS API 설정
        self.api_key = os.getenv("GMS_API_KEY")
        # GMS 제공 Gemini 2.5 Flash 엔드포인트
        self.endpoint = "https://gms.ssafy.io/gmsapi/generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        
        if not self.api_key:
            logger.warning("⚠️ GMS_API_KEY가 환경 변수에 설정되지 않았습니다. 번역 기능이 작동하지 않을 수 있습니다.")

    async def translate(self, text: str, target_lang: str) -> str:
        """
        GMS Gemini API를 사용하여 텍스트를 대상 언어로 번역합니다.
        
        Args:
            text (str): 번역할 원본 텍스트
            target_lang (str): 대상 언어 코드 (예: 'ko', 'en', 'ja')
            
        Returns:
            str: 번역된 텍스트
        """
        if not self.api_key:
            return "Error: GMS_API_KEY is missing."
        
        logger.info(f"📝 [Translation Service] Translating to '{target_lang}': {text}")

        # 프롬프트 구성
        prompt = f"""
        Translate the following chat message into {target_lang}.
        
        [Context]
        - Users are chatting casually while watching a movie/drama on an OTT platform.
        - Ensure the tone is conversational, friendly, and natural for an internet chat.
        - Slang or casual expressions are acceptable if they fit the context.
        
        [Requirement]
        - Output ONLY the translated text. Do not add explanations, quotes, or markdown.
        
        [Text]
        {text}
        """

        headers = {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }]
        }

        # Retry Configuration
        max_retries = 3
        timeout_seconds = 30.0
        retry_delay = 1.0

        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        self.endpoint,
                        headers=headers,
                        json=payload,
                        timeout=timeout_seconds
                    )
                    
                    if response.status_code != 200:
                        error_msg = f"Translation API Error (Attempt {attempt+1}/{max_retries}): {response.text}"
                        logger.warning(error_msg)
                        
                        # 5xx 에러나 429(Too Many Requests)일 경우 재시도
                        if response.status_code >= 500 or response.status_code == 429:
                            if attempt < max_retries - 1:
                                await asyncio.sleep(retry_delay)
                                continue
                            else:
                                return f"Error: {response.status_code} after {max_retries} attempts"
                        else:
                            # 4xx 에러 등은 즉시 실패 처리
                            return f"Error: {response.status_code}"

                    result = response.json()
                    
                    # Gemini 응답 파싱
                    try:
                        translated_text = result['candidates'][0]['content']['parts'][0]['text']
                        logger.info(f"✅ [Translation Service] Result: {translated_text.strip()}")
                        return translated_text.strip()
                    except (KeyError, IndexError) as e:
                        logger.error(f"Translation Response Parse Error: {e}, Response: {result}")
                        return "Error: Failed to parse translation response."
            
            except httpx.TimeoutException:
                logger.warning(f"⚠️ Translation Timeout (Attempt {attempt+1}/{max_retries})")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                else:
                    return f"Error: Request timed out after {max_retries} attempts"
                    
            except Exception as e:
                logger.error(f"Translation Connection Error (Attempt {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                else:
                    return f"Error: Connection failed - {str(e)}"
        
        return "Error: Unknown failure"
