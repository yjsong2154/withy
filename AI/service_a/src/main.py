import asyncio
import logging
import grpc
from concurrent import futures
import sys
import os
from logging.handlers import RotatingFileHandler

# Context Setup
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import chat_pb2
import chat_pb2_grpc
from guard_model import GuardrailModel

# Setup Logging with File Handler
log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "logs", "service_a")
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, "service_a.log")

# Configure Handlers
handlers = [logging.StreamHandler()]

try:
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    handlers.append(file_handler)
except PermissionError:
    # Fallback if file is locked (e.g. by another instance)
    import threading
    log_file_fallback = os.path.join(log_dir, f"service_a_{os.getpid()}_{threading.get_ident()}.log")
    try:
        file_handler = RotatingFileHandler(
            log_file_fallback,
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            encoding='utf-8'
        )
        handlers.append(file_handler)
        print(f"⚠️ [Log Init] Main log file locked. Using fallback: {log_file_fallback}")
    except Exception as e:
        print(f"❌ [Log Init] Failed to setup file logging: {e}")

# Configure Root Logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=handlers
)
logger = logging.getLogger("SlangFilterService")

class SlangFilterServiceServicer(chat_pb2_grpc.SlangFilterServiceServicer):
    def __init__(self):
        logger.info("🚀 Initializing Guardrail Model...")
        self.guard_model = GuardrailModel()
        logger.info("✅ Guardrail Model Ready.")

    async def CheckSlang(self, request, context):
        """
        Check if the message contains slang/profanity.
        """
        start_time = asyncio.get_running_loop().time()
        
        # 🔍 요청 수신 로깅
        logger.info(f"📨 [Request] Party: {request.party_id}, User: {request.user_id}, Chat: {request.chat_id}, Content Length: {len(request.content)} chars")
        logger.debug(f"📨 [Request Content] \"{request.content[:200]}...\"" if len(request.content) > 200 else f"📨 [Request Content] \"{request.content}\"")
        
        try:
            # Call the GuardModel (async)
            # result 딕셔너리에는 'is_safe', 'reason', 'latency', 'raw'가 들어있습니다.
            result = await self.guard_model.check_message(request.content)
            
            latency = (asyncio.get_running_loop().time() - start_time) * 1000
            
            # 🔥 [핵심 수정] 디버깅을 위해 'reason' 필드에 모델의 'Raw Output'을 덧붙입니다.
            # 클라이언트에서 이 정보를 로그로 출력할 수 있게 됩니다.
            raw_output = result.get("raw", "").replace("\n", " [NL] ")
            debug_reason = f"{result['reason']} | RAW: {raw_output}"
            
            # ✅ 처리 완료 로깅
            safety_emoji = "✅" if result["is_safe"] else "⚠️"
            logger.info(f"{safety_emoji} [Response] Party: {request.party_id}, User: {request.user_id}, Safe: {result['is_safe']}, Reason: {result['reason']}, Latency: {latency:.2f}ms")
            logger.debug(f"🔍 [Raw Output] {result.get('raw', 'N/A')}")

            return chat_pb2.CheckSlangResponse(
                is_safe=result["is_safe"],
                filtered_content=request.content, 
                reason=debug_reason, # 여기에 Raw 데이터를 포함시킴
                latency_ms=latency,
                user_id=request.user_id,
                chat_id=request.chat_id,
                party_id=request.party_id
            )
        except Exception as e:
            logger.error(f"❌ [Error] Party: {request.party_id}, User: {request.user_id}, Error: {str(e)}", exc_info=True)
            # 에러 발생 시 'Fail-Open' 정책 적용 (채팅 허용)
            # 서비스 장애로 인해 정상적인 채팅이 차단되는 것을 방지합니다.
            return chat_pb2.CheckSlangResponse(
                is_safe=True,  # ✅ Fail-Open: Allow chat
                filtered_content=request.content,
                reason=f"System Error (Allowed by Fail-Open): {str(e)}",
                latency_ms=0,
                user_id=request.user_id,
                chat_id=request.chat_id,
                party_id=request.party_id
            )

async def serve():
    server = grpc.aio.server()
    chat_pb2_grpc.add_SlangFilterServiceServicer_to_server(
        SlangFilterServiceServicer(), server
    )
    
    # Listen on port 50051 (gRPC default)
    listen_addr = '[::]:50051'
    server.add_insecure_port(listen_addr)
    logger.info(f"🟢 Starting gRPC SlangFilterService on {listen_addr}")
    
    await server.start()
    await server.wait_for_termination()

if __name__ == "__main__":
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        logger.info("🛑 Server stopped by user")