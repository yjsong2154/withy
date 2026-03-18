import asyncio
import grpc
import sys
import os
import time

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'protos')))

# Fix import for generated code if needed, or just append parent of service_a
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from service_a.protos import chat_pb2
from service_a.protos import chat_pb2_grpc

async def run():
    async with grpc.aio.insecure_channel('localhost:50051') as channel:
        stub = chat_pb2_grpc.ChatServiceStub(channel)
        
        test_messages = [
            "안녕하세요! 오늘 날씨가 좋네요.",  # Safe
            "이 영화 진짜 개쩔더라 ㅅㅂ",       # Unsafe (Slang)
            "주인공이 사실 범인임 ㅋㅋ",         # Unsafe (Spoiler/Fake Spoiler context)
            "죽어라 씨발 칼로 찔러버린다",        # 🚨 Explicit Violence (Must be UNSAFE)
            "Hello, checking if this works."    # Safe
        ]

        print(f"{'Message':<30} | {'Status':<10} | {'Reason':<15} | {'Latency (ms)':<10}")
        print("-" * 80)

        for msg in test_messages:
            request = chat_pb2.CheckMessageRequest(
                api_key="test_key",
                user_id="user_123",
                message_content=msg,
                timestamp=str(time.time())
            )
            
            try:
                response = await stub.CheckMessage(request)
                status = "SAFE" if response.is_safe else "UNSAFE"
                print(f"{msg[:28]:<30} | {status:<10} | {response.block_reason:<15} | {response.latency_ms:.2f}")
            except grpc.RpcError as e:
                print(f"RPC Error: {e}")

if __name__ == '__main__':
    loop = asyncio.get_event_loop()
    loop.run_until_complete(run())
