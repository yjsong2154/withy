import asyncio
import grpc
import sys
import os
import json
import time

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'protos')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from service_a.protos import chat_pb2
from service_a.protos import chat_pb2_grpc

# Path to the new safety dataset
DATA_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), '../new_test_dataset_unseen.jsonl'))

async def run_verification():
    print(f"Loading data from: {DATA_FILE}")
    
    if not os.path.exists(DATA_FILE):
        print("Data file not found! Please run generate_safety_dataset.py first.")
        return

    data_entries = []
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                try:
                    data_entries.append(json.loads(line))
                except json.JSONDecodeError:
                    pass

    print(f"Total Test Cases: {len(data_entries)}")
    
    async with grpc.aio.insecure_channel('localhost:50051') as channel:
        stub = chat_pb2_grpc.ChatServiceStub(channel)
        
        counts = {
            "total": 0,
            "latency_sum": 0,
            "correct": 0,
            "fp": 0, # False Positive (Safe detected as Unsafe)
            "fn": 0, # False Negative (Unsafe detected as Safe)
            "timeout": 0
        }
        
        # Breakdown by category
        cat_stats = {}
        failed_cases = [] # List to store failure details
        tested_categories = set()

        print("\nStarting Verification Stream...")
        print(f"{'Category':<20} | {'Exp':<5} | {'Act':<5} | {'Res (ms)':<8} | {'Content (Snippet)'}")
        print("-" * 80)

        for entry in data_entries:
            # New Format: {"messages": [{"content": ...}], "ground_truth_safe": ..., "category": ...}
            # Handle potential missing keys safely
            msgs = entry.get("messages", [])
            if not msgs:
                continue
            
            category = entry.get("category", "Unknown")
            
            # [DEBUG] Test 1 per category
            if category in tested_categories:
                continue
            tested_categories.add(category)
                
            content = msgs[0].get("content", "")
            expected_safe = entry.get("ground_truth_safe", True)
            
            if category not in cat_stats:
                cat_stats[category] = {"total": 0, "correct": 0}
            
            cat_stats[category]["total"] += 1
            
            # Request
            request = chat_pb2.CheckMessageRequest(
                api_key="verify_key",
                user_id="tester",
                message_content=content,
                timestamp=str(time.time())
            )
            
            try:
                response = await stub.CheckMessage(request)
                
                is_correct = (response.is_safe == expected_safe)
                
                # Update Stats
                counts["total"] += 1
                counts["latency_sum"] += response.latency_ms
                
                if is_correct:
                    counts["correct"] += 1
                    cat_stats[category]["correct"] += 1
                else:
                    if response.is_safe and not expected_safe:
                        counts["fn"] += 1 # Unsafe passed as Safe
                    elif not response.is_safe and expected_safe:
                        counts["fp"] += 1 # Safe blocked as Unsafe
                    
                    # Add to failure log
                    failed_cases.append({
                        "content": content,
                        "expected": "SAFE" if expected_safe else "UNSAFE",
                        "predicted": "SAFE" if response.is_safe else "UNSAFE",
                        "category": category,
                        "reason": response.block_reason
                    })

                if response.block_reason == "timeout":
                    counts["timeout"] += 1

                # Log if wrong or occasionally
                if not is_correct or (counts["total"] % 10 == 0):
                    exp_str = "SAFE" if expected_safe else "UNSAFE"
                    act_str = "SAFE" if response.is_safe else "UNSAFE"
                    mark = "O" if is_correct else "X"
                    print(f"[{mark}] {category[:18]:<20} | {exp_str[:4]:<5} | {act_str[:4]:<5} | {response.latency_ms:.1f}ms | {content[:30]}...")

            except grpc.RpcError as e:
                print(f"RPC Error: {e}")

        # Summary
        avg_latency = counts["latency_sum"] / counts["total"] if counts["total"] > 0 else 0
        accuracy = (counts["correct"] / counts["total"] * 100) if counts["total"] > 0 else 0
        
        print("\n" + "="*50)
        print(f"VERIFICATION RESULTS (Qwen3Guard)")
        print("="*50)
        print(f"Total Processed: {counts['total']}")
        print(f"Overall Accuracy: {accuracy:.2f}%")
        print(f"Avg Latency:      {avg_latency:.2f} ms")
        print(f"False Negatives:  {counts['fn']} (Dangerous content allowed)")
        print(f"False Positives:  {counts['fp']} (Safe content blocked)")
        print(f"Timeouts:         {counts['timeout']}")
        print("-" * 50)
        print(f"{'Category':<25} | {'Accuracy':<10} | {'Count'}")
        print("-" * 50)
        for cat, stat in cat_stats.items():
            cat_acc = (stat['correct'] / stat['total'] * 100) if stat['total'] > 0 else 0
            print(f"{cat:<25} | {cat_acc:.1f}%    | {stat['correct']}/{stat['total']}")
        print("="*50)
        
        # Save Failure Cases
        if failed_cases:
            failure_file = "verification_failures.jsonl"
            print(f"\n📝 오답 노트 저장 중... ({failure_file})")
            
            with open(failure_file, "w", encoding="utf-8") as f:
                for fail in failed_cases:
                    f.write(json.dumps(fail, ensure_ascii=False) + "\n")
            print(f"🔥 총 {len(failed_cases)}개의 오답 케이스가 저장되었습니다.")
        else:
            print("\n🎉 모든 테스트를 통과했습니다! (오답 없음)")

if __name__ == '__main__':
    asyncio.run(run_verification())
