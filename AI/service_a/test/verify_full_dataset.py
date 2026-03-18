import asyncio
import grpc
import sys
import os
import json
import time

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from service_a.protos import chat_pb2
from service_a.protos import chat_pb2_grpc

# Path to the dataset
# c:\Users\SSAFY\Desktop\Project\S14P11A107\training\data\synthetic\verification_data_generated.jsonl
DATA_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), './data/verification_data_generated.jsonl'))

async def run_verification():
    print(f"Loading data from: {DATA_FILE}")
    
    if not os.path.exists(DATA_FILE):
        print(f"Data file not found at {DATA_FILE}!")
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
    
    # Increase max message size just in case, though not needed for small texts
    options = [('grpc.max_receive_message_length', 10 * 1024 * 1024)]
    
    async with grpc.aio.insecure_channel('localhost:50051', options=options) as channel:
        stub = chat_pb2_grpc.SlangFilterServiceStub(channel)
        
        counts = {
            "total": 0,
            "latency_sum": 0,
            "correct": 0,
            "fp": 0, # False Positive (Safe detected as Unsafe)
            "fn": 0, # False Negative (Unsafe detected as Safe)
            "timeout": 0,
            "error": 0
        }
        
        # Breakdown by category
        cat_stats = {}
        failed_cases = [] 

        print("\nStarting Verification Stream...")
        print(f"{'Category':<20} | {'Exp':<5} | {'Act':<5} | {'Res (ms)':<8} | {'Content (Snippet)'}")
        print("-" * 100)

        for entry in data_entries:
            # Format: messages=[{"content": "..."}], ground_truth_safe=bool, category=str
            msgs = entry.get("messages", [])
            if not msgs:
                continue
            
            content = msgs[0].get("content", "")
            expected_safe = entry.get("ground_truth_safe", True)
            category = entry.get("category", "Unknown")
            
            if category not in cat_stats:
                cat_stats[category] = {"total": 0, "correct": 0}
            
            cat_stats[category]["total"] += 1
            
            # Create Request
            request = chat_pb2.CheckSlangRequest(
                user_id="tester",
                content=content
            )
            
            try:
                # Call gRPC
                response = await stub.CheckSlang(request)
                
                is_correct = (response.is_safe == expected_safe)
                
                # Update Stats
                counts["total"] += 1
                counts["latency_sum"] += response.latency_ms
                
                if is_correct:
                    counts["correct"] += 1
                    cat_stats[category]["correct"] += 1
                else:
                    if response.is_safe and not expected_safe:
                        counts["fn"] += 1 # Expected Unsafe, Got Safe (Dangerous!)
                    elif not response.is_safe and expected_safe:
                        counts["fp"] += 1 # Expected Safe, Got Unsafe (Annoying)
                    
                    failed_cases.append({
                        "content": content,
                        "expected": "SAFE" if expected_safe else "UNSAFE",
                        "predicted": "SAFE" if response.is_safe else "UNSAFE",
                        "category": category,
                        "reason": response.reason
                    })

                # Print Log (Failures or Sampling)
                if not is_correct or (counts["total"] % 50 == 0):
                    exp_str = "SAFE" if expected_safe else "UNSAFE"
                    act_str = "SAFE" if response.is_safe else "UNSAFE"
                    mark = "O" if is_correct else "X"
                    # Truncate content for display
                    disp_content = (content[:40] + '..') if len(content) > 40 else content
                    print(f"[{mark}] {category[:18]:<20} | {exp_str[:5]:<5} | {act_str[:5]:<5} | {response.latency_ms:6.2f}ms | {disp_content}")

            except grpc.RpcError as e:
                print(f"RPC Error: {e.code()} - {e.details()}")
                counts["error"] += 1

        # Summary Generation
        avg_latency = counts["latency_sum"] / counts["total"] if counts["total"] > 0 else 0
        accuracy = (counts["correct"] / counts["total"] * 100) if counts["total"] > 0 else 0
        
        print("\n" + "="*60)
        print(f"VERIFICATION RESULTS (Service A - SlangFilter)")
        print("="*60)
        print(f"Total Processed: {counts['total']}")
        print(f"Overall Accuracy: {accuracy:.2f}%")
        print(f"Avg Latency:      {avg_latency:.2f} ms")
        print(f"False Negatives:  {counts['fn']} (Dangerous content allowed) [CRITICAL]")
        print(f"False Positives:  {counts['fp']} (Safe content blocked)")
        print(f"Errors:           {counts['error']}")
        print("-" * 60)
        print(f"{'Category':<25} | {'Accuracy':<10} | {'Count'}")
        print("-" * 60)
        for cat, stat in cat_stats.items():
            cat_acc = (stat['correct'] / stat['total'] * 100) if stat['total'] > 0 else 0
            print(f"{cat:<25} | {cat_acc:.1f}%    | {stat['correct']}/{stat['total']}")
        print("="*60)
        
        # Save Failure Cases
        if failed_cases:
            result_dir = os.path.join(os.path.dirname(__file__), "result")
            os.makedirs(result_dir, exist_ok=True)
            failure_file = os.path.join(result_dir, "verification_failures.jsonl")
            print(f"\n📝 Saving failure cases to: {failure_file}")
            
            with open(failure_file, "w", encoding="utf-8") as f:
                for fail in failed_cases:
                    f.write(json.dumps(fail, ensure_ascii=False) + "\n")
            print(f"🔥 Logged {len(failed_cases)} failure cases.")
        else:
            print("\n🎉 Perfect Score! No failures.")

if __name__ == '__main__':
    # Fix for Windows asyncio loop
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        
    asyncio.run(run_verification())
