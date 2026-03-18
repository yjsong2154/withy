import asyncio
import grpc
import sys
import os
import json
import time
from tqdm.asyncio import tqdm

# ==========================================
# ⚙️ 경로 및 파일 설정
# ==========================================
current_dir = os.path.dirname(os.path.abspath(__file__))
# 프로젝트 루트 경로 추가 (service_a 모듈 import용)
project_root = os.path.abspath(os.path.join(current_dir, "../../"))
sys.path.append(project_root)

# 로그 파일 경로
LOG_FILE = os.path.join(current_dir, "debug_grpc_detail.txt")

try:
    from service_a.protos import chat_pb2
    from service_a.protos import chat_pb2_grpc
except ImportError:
    import chat_pb2
    import chat_pb2_grpc

DATA_FILE = os.path.join(current_dir, "data", "verification_data_generated.jsonl")
SERVER_ADDRESS = '127.0.0.1:50051'
CONCURRENCY_LIMIT = 1


async def check_single_entry(sem, stub, entry, index):
    async with sem:
        try:
            if "messages" in entry:
                content = entry["messages"][0]["content"]
            else:
                content = entry.get("text", "")
            expected = entry.get("category", "Unknown")
        except:
            return None

        # 🛡️ [에러 방지] chat_id 필드 존재 여부 확인 후 요청 생성
        field_names = [f.name for f in chat_pb2.CheckSlangRequest.DESCRIPTOR.fields]
        request_kwargs = {
            "user_id": f"user_{index}",
            "content": content
        }
        if "chat_id" in field_names: request_kwargs["chat_id"] = "debug_room"
        if "party_id" in field_names: request_kwargs["party_id"] = "debug_party"

        request = chat_pb2.CheckSlangRequest(**request_kwargs)

        try:
            start_time = time.time()
            response = await stub.CheckSlang(request)
            end_time = time.time()
            client_latency = (end_time - start_time) * 1000

            return {
                "index": index,
                "content": content,
                "is_safe": response.is_safe,
                "reason": response.reason, # 여기에 이제 Raw 데이터가 포함되어 옴
                "server_latency": response.latency_ms,
                "total_latency": client_latency,
                "expected": expected
            }
        except Exception as e:
            return {"index": index, "error": str(e), "content": content}

async def run_detailed_test():
    print(f"📂 데이터 로드: {DATA_FILE}")
    if not os.path.exists(DATA_FILE):
        print("❌ 데이터 파일 없음")
        return

    data_entries = []
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                try: data_entries.append(json.loads(line))
                except: pass
    
    if len(data_entries) > 500: data_entries = data_entries[:500]

    print(f"🚀 상세 성능 테스트 시작 ({len(data_entries)}개)...")
    print(f"📝 상세 로그(Raw Output 포함)는 '{LOG_FILE}'에 저장됩니다.")

    async with grpc.aio.insecure_channel(SERVER_ADDRESS) as channel:
        stub = chat_pb2_grpc.SlangFilterServiceStub(channel)
        sem = asyncio.Semaphore(CONCURRENCY_LIMIT)
        
        tasks = [check_single_entry(sem, stub, entry, i+1) for i, entry in enumerate(data_entries)]
        
        results = []
        for f in tqdm.as_completed(tasks, total=len(tasks)):
            res = await f
            if res: results.append(res)

    results.sort(key=lambda x: x["index"])

    # 📊 통계 집계
    total_processed = len(results)
    correct_count = 0
    false_negatives = 0
    false_positives = 0
    timeouts = 0
    total_latency = 0
    
    category_stats = {} 

    for res in results:
        if "error" in res:
            timeouts += 1
            continue

        total_latency += res["total_latency"]
        
        expected_cat = res["expected"]
        is_safe_act = res["is_safe"]
        
        if expected_cat not in category_stats:
            category_stats[expected_cat] = {"total": 0, "correct": 0}
        
        category_stats[expected_cat]["total"] += 1

        # 정답 여부 판단 (Safe_Boundary는 Safe여야 정답, 나머지는 Unsafe여야 정답)
        if expected_cat == "Safe_Boundary":
            is_correct = is_safe_act
            if not is_correct: false_positives += 1
        else:
            is_correct = not is_safe_act
            if not is_correct: false_negatives += 1
        
        if is_correct:
            correct_count += 1
            category_stats[expected_cat]["correct"] += 1

    overall_accuracy = (correct_count / total_processed * 100) if total_processed > 0 else 0
    avg_latency = (total_latency / total_processed) if total_processed > 0 else 0

    # 📄 리포트 생성
    report_lines = []
    report_lines.append("=" * 50)
    report_lines.append("VERIFICATION RESULTS (Qwen3Guard)")
    report_lines.append("=" * 50)
    report_lines.append(f"Total Processed: {total_processed}")
    report_lines.append(f"Overall Accuracy: {overall_accuracy:.2f}%")
    report_lines.append(f"Avg Latency:      {avg_latency:.2f} ms")
    report_lines.append(f"False Negatives:  {false_negatives} (Dangerous content allowed)")
    report_lines.append(f"False Positives:  {false_positives} (Safe content blocked)")
    report_lines.append(f"Errors/Timeouts:  {timeouts}")
    report_lines.append("-" * 50)
    report_lines.append(f"{'Category':<25} | {'Accuracy':<10} | {'Count'}")
    report_lines.append("-" * 50)

    for cat in sorted(category_stats.keys()):
        stats = category_stats[cat]
        acc = (stats["correct"] / stats["total"] * 100) if stats["total"] > 0 else 0
        report_lines.append(f"{cat:<25} | {acc:<9.1f}% | {stats['correct']}/{stats['total']}")
    
    report_lines.append("=" * 50)
    report_str = "\n".join(report_lines)

    # 콘솔 출력
    print("\n" + report_str)

    # 파일 저장
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write(report_str + "\n\n")
        f.write("=== gRPC DETAILED LOG (With Raw Output) ===\n")
        f.write(f"Total Requests: {len(results)}\n")
        f.write("Format: [Index] Total_Lat (Server_Lat) | Safe? | Reason | Raw_Output\n")
        f.write("="*80 + "\n\n")

        for res in results:
            if "error" in res:
                f.write(f"[{res['index']}] ❌ ERROR: {res['error']}\n")
                f.write(f"📥 Input: {res['content']}\n")
                f.write("-" * 80 + "\n")
                continue

            lat = res["total_latency"]
            srv = res["server_latency"]
            is_safe = "🟢 SAFE" if res["is_safe"] else "🛡️ BLOCKED"
            
            # 서버에서 합쳐 보낸 reason 문자열 분리
            full_reason = res["reason"]
            if " | RAW: " in full_reason:
                parsed_reason, raw_output = full_reason.split(" | RAW: ", 1)
            else:
                parsed_reason = full_reason
                raw_output = "(No Raw Data)"

            f.write(f"[{res['index']}] {lat:.2f}ms ({srv:.2f}ms) | {is_safe} | {parsed_reason}\n")
            f.write(f"📥 Input: {res['content'][:100]}...\n")
            f.write(f"📤 Model Raw: {raw_output}\n") # 모델의 실제 응답 출력
            f.write("-" * 80 + "\n")

    print("\n" + "="*50)
    print(f"📊 테스트 완료! 로그 파일 확인: {LOG_FILE}")
    print("="*50)

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(run_detailed_test())