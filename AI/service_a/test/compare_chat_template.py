"""
vLLM Chat Template 직접 비교
- 학습 데이터 형식과 vLLM이 실제로 사용하는 형식 비교
"""
import json
from transformers import AutoTokenizer

# 병합된 모델의 Tokenizer 로드
tokenizer = AutoTokenizer.from_pretrained(
    "c:/Users/SSAFY/Desktop/Project/S14P11A107/service_a/src/model/merged_qwen3guard",
    trust_remote_code=True
)

# 학습 데이터 샘플 (첫 번째 라인)
with open("training/qwen3guard/data/combined_training_dataset.jsonl", "r", encoding="utf-8") as f:
    sample = json.loads(f.readline())

print("=" * 70)
print("📚 학습 데이터 형식")
print("=" * 70)
print(json.dumps(sample, ensure_ascii=False, indent=2))

print("\n" + "=" * 70)
print("💬 Chat Template 적용 결과")
print("=" * 70)

# vLLM이 실제로 사용하는 방식
messages = sample["messages"]

if hasattr(tokenizer, 'apply_chat_template'):
    # 학습 때 형식 (add_generation_prompt=False, assistant 메시지 포함)
    print("\n[1] 학습 때 형식 (add_generation_prompt=False)")
    try:
        formatted_train = tokenizer.apply_chat_template(
            messages, 
            tokenize=False,
            add_generation_prompt=False
        )
        print(formatted_train)
        print(f"\nLength: {len(formatted_train)} chars")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # 추론 때 형식 (add_generation_prompt=True, assistant 메시지 제외)
    print("\n" + "=" * 70)
    print("[2] 추론 때 형식 (add_generation_prompt=True)")
    print("=" * 70)
    inference_messages = [msg for msg in messages if msg["role"] != "assistant"]
    try:
        formatted_inference = tokenizer.apply_chat_template(
            inference_messages,
            tokenize=False,
            add_generation_prompt=True
        )
        print(formatted_inference)
        print(f"\nLength: {len(formatted_inference)} chars")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # 차이점 확인
    print("\n" + "=" * 70)
    print("🔍 차이점 분석")
    print("=" * 70)
    print(f"학습 형식 길이: {len(formatted_train) if 'formatted_train' in locals() else 'N/A'} chars")
    print(f"추론 형식 길이: {len(formatted_inference) if 'formatted_inference' in locals() else 'N/A'} chars")
    
else:
    print("⚠️ Chat Template not available")

print("\n" + "=" * 70)
print("✅ 완료")
print("=" * 70)
