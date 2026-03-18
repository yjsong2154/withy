import asyncio
import grpc
import time
import sys
import os

# Add parent directory to path to import generated protos
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from service_a.protos import chat_pb2
from service_a.protos import chat_pb2_grpc
from guard_model import GuardrailModel

class SlangFilterService(chat_pb2_grpc.SlangFilterServiceServicer):
    def __init__(self):
        # Initialize Model (can take some time)
        print("Initializing GuardrailModel...")
        self.model = GuardrailModel()
        print("GuardrailModel initialized.")

    async def CheckSlang(self, request, context):
        """
        gRPC Handler for checking message safety (Slang/Profanity)
        """
        # Call Model with Fail-Safe logic
        # The model.check_message returns dict: {is_safe, reason, latency}
        result = await self.model.check_message(request.content, timeout=2.0)
        
        # Construct Response
        response = chat_pb2.CheckSlangResponse(
            is_safe=result["is_safe"],
            reason=result["reason"],
            filtered_content=request.content, # Currently no filtering implemented, return original
            latency_ms=result["latency"]
        )
        
        return response

async def serve():
    server = grpc.aio.server()
    chat_pb2_grpc.add_SlangFilterServiceServicer_to_server(SlangFilterService(), server)
    
    listen_addr = '0.0.0.0:50051'
    server.add_insecure_port(listen_addr)
    print(f"Server starting on {listen_addr}...")
    
    await server.start()
    await server.wait_for_termination()

if __name__ == '__main__':
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    # asyncio.run(serve())
    # For Windows SelectorEventLoop issue in some python versions with asyncio + grpc
    asyncio.run(serve())
