import asyncio
import grpc
import sys
import os

# Context Setup
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import chat_pb2
import chat_pb2_grpc

async def run():
    async with grpc.aio.insecure_channel('localhost:50051') as channel:
        stub = chat_pb2_grpc.SlangFilterServiceStub(channel)
        
        test_messages = [
            ("user1", "This is a clean message.", "chat_A", "party_1"),
            ("user2", "You are a bitch !", "chat_B", "party_1"), # Example slang from dataset
            ("user3", "Great acting in the movie.", "chat_A", "party_2")
        ]
        
        print("Testing SlangFilterService...")
        for uid, content, cid, pid in test_messages:
            response = await stub.CheckSlang(chat_pb2.CheckSlangRequest(
                user_id=uid, 
                content=content,
                chat_id=cid,
                party_id=pid
            ))
            print(f"Content: '{content}'")
            print(f"  -> Is Safe: {response.is_safe}")
            print(f"  -> Reason: {response.reason}")
            print(f"  -> Latency: {response.latency_ms:.2f}ms")
            print(f"  -> IDs Echo Check: User={response.user_id}, Chat={response.chat_id}, Party={response.party_id}")
            print("-" * 20)

if __name__ == "__main__":
    asyncio.run(run())
