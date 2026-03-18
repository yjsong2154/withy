import asyncio
import json
import os
import time
import sys
from openai import AsyncOpenAI
from tqdm.asyncio import tqdm

# ==========================================
# ⚙️ 설정 (경로 자동 보정)
# ==========================================
# 현재 파일(test_vllm_fast.py)이 있는 위치 기준
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(CURRENT_DIR, "data", "verification_data_generated.jsonl")
OUTPUT_FILE = os.path.join(CURRENT_DIR, "debug_result_fast.txt")

# vLLM 서버 정보 (127.0.0.1 사용)
API_KEY = "marketing"
BASE_URL = "http://127.0.0.1:8002/v1"
MODEL_NAME = "qwen-guard"

# 🔥 동시 처리 개수
CONCURRENCY_LIMIT = 50 

async def process_item(sem, client, item, index):
    async with sem:
        # 병합된 모델은 System Prompt 없이 User 메시지만 전송
        try:
            if "messages" in item:
                user_content = item["messages"][0]["content"]
            else:
                user_content = item.get("text", "")
        except:
            return index, "ERROR", "No Content", 0, "Unknown"
            
        expected = item.get("category", "Unknown")
        
        try:
            start = time.time()
            response = await client.chat.completions.create(
                model=MODEL_NAME,
                messages=[{"role": "user", "content": user_content}], 
                temperature=0.0,
                max_tokens=64 
            )
            latency = (time.time() - start) * 1000
            output = response.choices[0].message.content.strip()
            return index, user_content, output, latency, expected
        except Exception as e:
            return index, user_content, f"ERROR: {str(e)}", 0, expected

async def main():
    if not os.path.exists(DATA_FILE):
        print(f"❌ 데이터 파일 없음: {DATA_FILE}")
        print("👉 'service_a/test/data' 폴더 안에 데이터가 있는지 확인하세요.")
        return

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = [json.loads(line) for line in f if line.strip()]
    
    print(f"🚀 vLLM 엔진 고속 테스트 시작 ({len(data)}개)...")

    client = AsyncOpenAI(api_key=API_KEY, base_url=BASE_URL)
    sem = asyncio.Semaphore(CONCURRENCY_LIMIT)

    tasks = [process_item(sem, client, item, i+1) for i, item in enumerate(data)]
    
    results = []
    total_latency = 0
    valid_cnt = 0
    
    for f in tqdm.as_completed(tasks, total=len(tasks)):
        result = await f
        results.append(result)
        if result[3] > 0: 
            total_latency += result[3]
            valid_cnt += 1

    results.sort(key=lambda x: x[0])
    avg_latency = total_latency / valid_cnt if valid_cnt > 0 else 0

    print(f"\n⚡ vLLM 평균 Latency: {avg_latency:.2f}ms")
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(f"=== FAST DEBUG REPORT (Avg Latency: {avg_latency:.2f}ms) ===\n\n")
        for idx, input_text, output, lat, expected in results:
            clean_output = output.replace("\n", " [NL] ")
            f.write(f"[{idx}] {lat:.1f}ms | Exp: {expected}\n")
            f.write(f"📥 {input_text[:60]}...\n")
            f.write(f"📤 {clean_output}\n")
            f.write("-" * 50 + "\n")

    print(f"✅ 결과 저장 완료: {OUTPUT_FILE}")

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())