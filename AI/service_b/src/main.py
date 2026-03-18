from fastapi import FastAPI, HTTPException, Body, BackgroundTasks, Request, Header
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
import asyncio

from vllm_client import VLLMClient

# Setup Logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("ServiceB")

description = """
## 🚀 Service B: Analyzer API

**영화 추천, 스포일러 탐지, 실시간 번역**을 담당하는 마이크로서비스입니다.
각 API는 상세한 입력 예시와 설명을 포함하고 있습니다.

### ✨ 주요 기능
1. **영화 추천 (Recommendation)**: SASRec 모델 기반의 개인화 추천 & Context-Aware Scoring
2. **스포일러 방지 (Spoiler Guard)**: 영화 줄거리 기반 LLM(vLLM) 판독
3. **실시간 번역 (Translation)**: Google Gemini 기반 다국어 채팅 번역
4. **데이터 파이프라인**: 크롤링 및 데이터 정제 자동화
"""

tags_metadata = [
    {"name": "Recommendation", "description": "SASRec 모델 기반 영화 추천 API"},
    {"name": "Spoiler", "description": "vLLM 기반 스포일러 탐지 API"},
    {"name": "Translation", "description": "실시간 채팅 번역 API"},
    {"name": "Context", "description": "LLM Context Caching 관리"},
    {"name": "Pipeline", "description": "데이터 크롤링 및 정제 파이프라인"},
    {"name": "Health", "description": "서비스 상태 확인"},
]

app = FastAPI(
    title="Service B: Analyzer", 
    version="1.0.0",
    description=description,
    openapi_tags=tags_metadata,
    contact={
        "name": "Backend Team",
        "url": "http://localhost:9900/docs",
    }
)

# ---------------------------------------------------------
# 🛠️ [Debugging] Log 422 Errors with Body
# ---------------------------------------------------------
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    try:
        body = await request.json()
        logger.error(f"❌ 422 Validation Error: {exc}")
        logger.error(f"📥 Received Body: {body}")
    except Exception:
        logger.error("❌ 422 Validation Error (Body could not be parsed)")
    
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "body": body},
    )
# ---------------------------------------------------------

vllm = VLLMClient()

# --- DTOs ---
# --- DTOs ---
# --- DTOs ---
class ChatMessage(BaseModel):
    id: str = Field(..., description="메시지 ID", example="msg_12345")
    user_id: str = Field(..., description="유저 ID", example="user_001")
    content: str = Field(..., description="메시지 내용", example="이 영화 결말에 주인공 죽는거 실화냐?")

class SpoilerCheckRequest(BaseModel):
    movie_plot: str = Field(..., description="영화 전체 줄거리 (스포일러 판단 기준)", example="이 영화는 주인공이 사실 유령이라는 반전을 가지고 있다...")
    party_id: Optional[str] = Field(None, description="파티 ID (로깅용)", example="party_room_1")
    messages: List[ChatMessage] = Field(..., description="검사할 메시지 목록")

class SpoilerResultItem(BaseModel):
    id: str = Field(..., description="메시지 ID")
    user_id: str = Field(..., description="유저 ID")
    is_spoiler: bool = Field(..., description="스포일러 여부")
    reason: str = Field(..., description="판단 사유")

class SpoilerCheckResponse(BaseModel):
    party_id: str = Field(..., description="파티 ID")
    results: List[SpoilerResultItem] = Field(..., description="검사 결과 목록")

class ContextCacheRequest(BaseModel):
    movie_plot: str = Field(..., description="캐싱할 영화 줄거리", example="아주 긴 텍스트...")
    party_id: Optional[str] = Field(None, description="파티 ID", example="party_room_1")

# --- Helper ---
def sanitize_reason(text: str) -> str:
    """
    Remove newlines and special characters that might break JSON parsing or logging.
    Limit length to 200 characters.
    """
    if not text:
        return "No reason provided"
    
    # Replace newlines with space
    safe_text = text.replace("\n", " ").replace("\r", " ").replace("\"", "'")
    
    # Truncate
    if len(safe_text) > 200:
        safe_text = safe_text[:197] + "..."
        
    return safe_text.strip()

# --- Endpoints ---

# --- SASRec Imports ---
from sasrec_service import SASRecService
# --- Translation Service Import ---
from translation_service import TranslationService
from spring_client import SpringClient

# --- Services ---
sasrec_service = SASRecService()
translation_service = TranslationService()
spring_client = SpringClient()

from pydantic import BaseModel, Field

# --- SASRec DTOs ---
class RecommendationRequest(BaseModel):
    user_id: int = Field(..., alias="userId", description="유저 ID", example=123)
    onboarding_genres: List[str] = Field(..., alias="onboardingGenres", description="유저 선호 장르", example=["Action", "Sci-Fi"])
    active_party_movies: List[int] = Field(..., alias="activePartyMovies", description="현재 활성화된 파티의 영화 ID (가산점 부여)", example=[550])
    top_k: int = Field(10, alias="topK", ge=1, le=50, description="추천 받을 영화 개수 (최대 50)", example=10)

    class Config:
        populate_by_name = True

class TranslateRequest(BaseModel):
    chat_id: str = Field(..., description="채팅 메시지 고유 식별자 (UUID)", example="chat_uuid_1")
    party_id: str = Field(..., description="파티(그룹) ID", example="party_room_1")
    user_id: str = Field(..., description="발신자 ID", example="user_001")
    content: str = Field(..., description="번역할 원본 메시지", example="Hello, nice to meet you!")
    target_lang: str = Field("ko", description="목표 언어 코드 (기본값: 'ko')", example="ko")

# --- Startup Event ---
@app.on_event("startup")
async def startup_check():
    # 1. vLLM Check
    logger.info("Connecting to vLLM Engine...")
    is_healthy = await vllm.is_healthy()
    if is_healthy:
        logger.info("✅ vLLM Engine is Ready.")
    else:
        logger.warning("⚠️ vLLM Engine is NOT responding. Ensure it is running on Port 8001.")
        
    # 2. SASRec Load
    sasrec_service.load_resources()

# --- Existing Endpoints (Spoiler/Context) ---
@app.post("/api/v1/spoiler/check", tags=["Spoiler"], summary="스포일러 검사", response_model=SpoilerCheckResponse)
async def check_spoiler_batch(req: SpoilerCheckRequest):
    """
    **다중 메시지 스포일러 검사**
    
    주어진 `movie_plot`(줄거리)을 기준으로 `messages` 목록을 분석하여 스포일러 여부를 판별합니다.
    """
    logger.info(f"🛡️ [Spoiler Check] Request - Party: {req.party_id}, Messages: {len(req.messages)}")
    
    if not req.messages:
        logger.warning(f"[Spoiler Check] Empty message list for Party: {req.party_id}")
        return SpoilerCheckResponse(party_id=req.party_id or "unknown", results=[])

    try:
        # Extract text list
        texts = [msg.content for msg in req.messages]
        logger.info(f"[Spoiler Check] Calling vLLM for {len(texts)} messages")
        
        # Call vLLM
        results = await vllm.check_spoiler(req.movie_plot, texts)
        
        # Map back to original IDs
        final_response_items = []
        spoiler_count = 0
        for i, res in enumerate(results):
            original_msg = req.messages[i]
            is_spoiler = res.get("is_spoiler", False)
            raw_reason = res.get("reason", "Unknown")
            
            if is_spoiler:
                spoiler_count += 1
                
            final_response_items.append(SpoilerResultItem(
                id=str(original_msg.id),
                user_id=original_msg.user_id,
                is_spoiler=is_spoiler,
                reason=sanitize_reason(raw_reason)
            ))
        
        logger.info(f"✅ [Spoiler Check] Complete - Party: {req.party_id}, Spoilers: {spoiler_count}/{len(texts)}")
        return SpoilerCheckResponse(
            party_id=req.party_id or "unknown",
            results=final_response_items
        )
        
    except Exception as e:
        logger.error(f"❌ [Spoiler Check] Error - Party: {req.party_id}, Error: {str(e)}", exc_info=True)
        # Even in error, try to return a valid response if possible, or 500
        # For now, 500 is safer to alert the system
        raise HTTPException(status_code=500, detail=f"Spoiler check failed: {str(e)}")

@app.post("/api/v1/context/cache", tags=["Context"], summary="컨텍스트 캐싱 (Prefix Caching)")
async def cache_context(req: ContextCacheRequest):
    """
    **영화 줄거리 캐싱**
    
    vLLM의 KV Cache에 영화 줄거리를 미리 적재하여 추론 속도를 높입니다.
    """
    logger.info(f"📦 [Context Cache] Request - Party: {req.party_id}, Plot length: {len(req.movie_plot)} chars")
    
    try:
        success = await vllm.cache_context(req.movie_plot)
        if success:
            logger.info(f"✅ [Context Cache] Success - Party: {req.party_id}")
            return {"status": "success", "message": "Context cached."}
        else:
            logger.error(f"❌ [Context Cache] Failed - Party: {req.party_id}")
            raise HTTPException(status_code=500, detail="Failed to cache context")
    except Exception as e:
        logger.error(f"❌ [Context Cache] Error - Party: {req.party_id}, Error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Cache failed: {str(e)}")

@app.get("/health", tags=["Health"], summary="서비스 헬스 체크")
async def health():
    """
    **서비스 상태 확인**
    
    - `vllm_connected`: vLLM 엔진 연결 여부
    - `sasrec_loaded`: 추천 모델 로드 여부
    """
    vllm_status = await vllm.is_healthy()
    sasrec_status = sasrec_service.is_loaded()
    return {"status": "ok", "vllm_connected": vllm_status, "sasrec_loaded": sasrec_status}

# --- SASRec Endpoints ---
# --- SASRec Endpoints ---
@app.post("/api/v1/recommend", tags=["Recommendation"], summary="영화 추천 (SASRec)")
async def recommend(req: RecommendationRequest):
    """
    **하이브리드 영화 추천**
    
    1. **SASRec**: Spring 서버에서 조회한 유저 시청 기록(`req.user_id`) 기반 시퀀스 추천
    2. **Onboarding**: 유저 선호 장르(`onboarding_genres`) 기반 가중치
    3. **Party**: 현재 활성 파티(`active_party_movies`) 관련 영화 가산점
    """
    logger.info(f"🎬 [Recommendation] Request - User: {req.user_id}, TopK: {req.top_k}, Genres: {req.onboarding_genres}")
    
    if not sasrec_service.is_loaded():
        logger.error(f"[Recommendation] Model not loaded - User: {req.user_id}")
        raise HTTPException(status_code=503, detail="Model outdated or not loaded")

    # 1. Fetch User History from Spring Server
    # Use API Key auth (handled inside SpringClient)
    try:
        logger.info(f"[Recommendation] Fetching watch history for User {req.user_id}")
        user_history = await spring_client.get_watch_history(user_id=req.user_id)
        logger.info(f"[Recommendation] Fetched {len(user_history)} items from history")
    except Exception as e:
        logger.error(f"❌ [Recommendation] Failed to fetch history for User {req.user_id}: {e}", exc_info=True)
        user_history = []  # Fallback to Cold Start
        logger.warning(f"[Recommendation] Using Cold Start for User {req.user_id}")

    try:
        logger.info(f"[Recommendation] Running SASRec inference - User: {req.user_id}")
        recommendations = sasrec_service.recommend(
            user_history=user_history,
            onboarding_genres=req.onboarding_genres,
            active_party_movies=req.active_party_movies,
            top_k=req.top_k
        )
        logger.info(f"✅ [Recommendation] Success - User: {req.user_id}, Returned {len(recommendations)} items")
        return {"recommendations": recommendations}
    except Exception as e:
        logger.error(f"❌ [Recommendation] Inference Error - User: {req.user_id}, Error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/recommend/test", tags=["Recommendation"], summary="추천 시스템 테스트 (Browser)")
async def test_recommend():
    """
    **브라우저 테스트용 추천 엔드포인트**
    
    임의의 테스트 데이터(가상 히스토리)를 사용하여 추천 결과를 즉시 확인합니다.
    입력된 컨텍스트와 추천 결과를 함께 반환합니다.
    """
    if not sasrec_service.is_loaded():
        return {"status": "error", "message": "Model not loaded"}
        
    # 1. Prepare Test Data
    test_history = [1, 2, 3] # Default
    ids = list(sasrec_service.movie_metadata.keys())
    if len(ids) >= 3:
        test_history = ids[:3]
    
    onboarding_genres = ["Action"]
    
    # 2. Get Titles for better readability
    history_titles = []
    for mid in test_history:
        info = sasrec_service.movie_metadata.get(mid, {})
        title = info.get('title', f"Movie {mid}")
        genres = info.get('genres', [])
        history_titles.append(f"{title} ({', '.join(genres)})")

    # 3. Get Recommendations
    recommendations = sasrec_service.recommend(
        user_history=test_history,
        onboarding_genres=onboarding_genres,
        active_party_movies=[],
        top_k=5
    )
    
    # 4. Return Full Context
    return {
        "status": "success",
        "input_context": {
            "description": "🧪 테스트용 가상 유저 데이터입니다.",
            "user_history_ids": test_history,
            "user_history_titles": history_titles,
            "onboarding_genres": onboarding_genres,
        },
        "recommendations": recommendations
    }

# --- Translation Endpoints ---
# --- Translation Endpoints ---
@app.post("/api/v1/chats/translate", tags=["Translation"], summary="채팅 실시간 번역")
async def translate_chat(req: TranslateRequest):
    """
    **Gemini 기반 실시간 채팅 번역**
    
    입력된 채팅 메시지(`content`)를 지정된 언어(`target_lang`)로 번역합니다.
    """
    logger.info(f"🌐 [Translation] Request - Party: {req.party_id}, User: {req.user_id}, Target: {req.target_lang}, Content: {req.content}")
    
    try:
        translated_text = await translation_service.translate(req.content, req.target_lang)
        
        if translated_text.startswith("Error:"):
            logger.error(f"❌ [Translation] Gemini Error - {translated_text}")
            status_code = 500
            if "401" in translated_text or "403" in translated_text:
                status_code = 401
            elif "missing" in translated_text:
                status_code = 400
                
            raise HTTPException(status_code=status_code, detail=translated_text)
        
        logger.info(f"✅ [Translation] Success - Chat: {req.chat_id}, Result: {translated_text}")
        return {
            "chat_id": req.chat_id,
            "party_id": req.party_id,
            "user_id": req.user_id,
            "translated_content": translated_text
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ [Translation] Unexpected Error - Chat: {req.chat_id}, Error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Translation failed: {str(e)}")

# --- Data Pipeline Imports ---
from data_pipeline.crawler import ContentDispatcher
from data_pipeline.refiner import Refiner
from data_pipeline.db_loader import DBLoader

dispatcher = ContentDispatcher()
refiner = Refiner()
db_loader = DBLoader()

class RefineRequest(BaseModel):
    content_id: int = Field(..., description="DB Content ID (PK)", example=123)
    tmdb_id: int = Field(..., description="TMDB 영화/TV ID", example=550)
    title: str = Field(..., description="콘텐츠 제목", example="Inception")
    eng_title: str = Field(None, description="영어 제목 (위키 검색용)", example="Inception")
    media_type: str = Field("MOVIE", description="미디어 타입 (MOVIE / TV)", example="MOVIE")

async def run_refine_pipeline(req: RefineRequest):
    """
    Background Task: Crawler -> Refiner -> DB Loader
    """
    try:
        logger.info(f"🚀 [Pipeline Start] Processing: {req.title} (Content ID: {req.content_id}, TMDB ID: {req.tmdb_id})")
        
        # 1. Crawl
        logger.info(f"[Step 1/3] 크롤링 시작 - Title: {req.title}, Media Type: {req.media_type}")
        raw_text, source = await dispatcher.get_raw_text(req.title, req.eng_title, req.media_type)
        
        if not raw_text:
            logger.error(f"❌ [Pipeline Fail] No data found for: {req.title}")
            return

        logger.info(f"✅ [Crawler] Found data from {source} (Length: {len(raw_text)} chars)")

        # 2. Refine (GMS)
        logger.info(f"[Step 2/3] Gemini 정제 시작 - Source: {source}")
        refined_text = await refiner.refine(raw_text, source_type=source)
        
        if refined_text.startswith("Error"):
             logger.error(f"❌ [Refiner Fail] {refined_text}")
             return

        logger.info(f"✅ [Refiner] Refined text (Length: {len(refined_text)} chars)")

        # 3. Save to DB
        logger.info(f"[Step 3/3] DB 저장 시작 - Content ID: {req.content_id}")
        db_loader.save_context(req.content_id, refined_text, source)
        logger.info(f"💾 [DB Loader] Saved context for Content ID {req.content_id}")
        logger.info(f"✨ [Pipeline Complete] Successfully processed: {req.title}")

    except Exception as e:
        logger.error(f"⚠️ [Pipeline Error] {req.title} - {str(e)}", exc_info=True)

@app.post("/api/v1/contents/refine", tags=["Pipeline"], summary="콘텐츠 정제 파이프라인 트리거", status_code=202)
async def refine_content(req: RefineRequest, background_tasks: BackgroundTasks):
    """
    **데이터 파이프라인 시작 (비동기)**

    1. TMDB ID/Title 기반 웹 크롤링
    2. GMS(Gemini)를 통한 데이터 정제 & 요약
    3. Vector DB 저장
    
    이 작업은 `BackgroundTasks`로 백그라운드에서 실행됩니다.
    """
    background_tasks.add_task(run_refine_pipeline, req)
    return {"status": "Accepted", "message": f"Refinement started for {req.title}"}

if __name__ == "__main__":
    import uvicorn
    # Service B runs on Port 9900
    uvicorn.run(app, host="0.0.0.0", port=9900)
