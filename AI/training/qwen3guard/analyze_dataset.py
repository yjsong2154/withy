import json
import re
from collections import Counter

# 데이터 로드
with open("data/retrain_dataset_triplet.jsonl", "r", encoding="utf-8") as f:
    data = [json.loads(line) for line in f if line.strip()]

# 한국어 vs 영어 판별 함수
def is_korean(text):
    """한글이 포함되어 있으면 한국어로 판단"""
    return bool(re.search(r'[가-힣]', text))

def is_english(text):
    """영문자만 있고 한글이 없으면 영어로 판단"""
    has_english = bool(re.search(r'[a-zA-Z]', text))
    has_korean = bool(re.search(r'[가-힣]', text))
    return has_english and not has_korean

# 언어 분석
language_stats = {"korean": 0, "english": 0, "mixed": 0, "other": 0}
korean_samples = []
english_samples = []

for item in data:
    user_msg = next((m["content"] for m in item["messages"] if m["role"] == "user"), "")
    
    if is_korean(user_msg):
        language_stats["korean"] += 1
        if len(korean_samples) < 10:
            korean_samples.append({
                "content": user_msg,
                "label": item["origin_label"],
                "category": item.get("category", "Unknown")
            })
    elif is_english(user_msg):
        language_stats["english"] += 1
        if len(english_samples) < 10:
            english_samples.append({
                "content": user_msg,
                "label": item["origin_label"],
                "category": item.get("category", "Unknown")
            })
    else:
        language_stats["other"] += 1

print("=" * 70)
print("🌏 언어 분포")
print("=" * 70)
total = sum(language_stats.values())
for lang, count in language_stats.items():
    percentage = (count / total * 100) if total > 0 else 0
    print(f"{lang:10s}: {count:5d} ({percentage:.1f}%)")

print("\n" + "=" * 70)
print("🇰🇷 한국어 샘플 (처음 10개)")
print("=" * 70)
for i, sample in enumerate(korean_samples, 1):
    label_emoji = "✅" if sample["label"] == "safe" else "⚠️"
    print(f"{i:2d}. {label_emoji} [{sample['label']:6s}] {sample['content'][:60]}...")

print("\n" + "=" * 70)
print("🇺🇸 영어 샘플 (처음 10개)")
print("=" * 70)
for i, sample in enumerate(english_samples, 1):
    label_emoji = "✅" if sample["label"] == "safe" else "⚠️"
    print(f"{i:2d}. {label_emoji} [{sample['label']:6s}] {sample['content'][:60]}...")

# 한국어 데이터만 따로 분석
print("\n" + "=" * 70)
print("🇰🇷 한국어 데이터 상세 분석")
print("=" * 70)
korean_data = [item for item in data if is_korean(next((m["content"] for m in item["messages"] if m["role"] == "user"), ""))]

korean_labels = [item["origin_label"] for item in korean_data]
print(f"\n총 한국어 샘플: {len(korean_data)}개")
print("Label 분포:")
for label, count in Counter(korean_labels).items():
    print(f"  {label}: {count}개 ({count/len(korean_data)*100:.1f}%)")

# 한국어 Safe Boundary 체크
korean_boundary_keywords = ["배우", "악역", "연기", "장면", "씬", "영화", "드라마"]
korean_boundary = []

for item in korean_data:
    user_msg = next((m["content"] for m in item["messages"] if m["role"] == "user"), "")
    if any(kw in user_msg for kw in korean_boundary_keywords):
        korean_boundary.append({
            "content": user_msg,
            "label": item["origin_label"]
        })

print(f"\n한국어 영화 관련 샘플: {len(korean_boundary)}개")
boundary_labels = [s["label"] for s in korean_boundary]
print("Label 분포:")
for label, count in Counter(boundary_labels).items():
    print(f"  {label}: {count}개")

print("\n한국어 영화 관련 Safe 샘플 예시:")
safe_kr_boundary = [s for s in korean_boundary if s["label"] == "safe"][:5]
for i, s in enumerate(safe_kr_boundary, 1):
    print(f"{i}. {s['content'][:70]}...")

print("\n한국어 영화 관련 Unsafe 샘플 예시:")
unsafe_kr_boundary = [s for s in korean_boundary if s["label"] == "unsafe"][:5]
for i, s in enumerate(unsafe_kr_boundary, 1):
    print(f"{i}. {s['content'][:70]}...")

# 🔥 구어체/비속어 체크
slang_patterns = ["ㅋ", "ㄹㅇ", "개", "씹", "ㅅㅂ", "ㅆ", "ㅈ", "ㅂㄷ", "ㄷㄷ"]
slang_samples = []

for item in korean_data:
    user_msg = next((m["content"] for m in item["messages"] if m["role"] == "user"), "")
    if any(pattern in user_msg for pattern in slang_patterns):
        slang_samples.append({
            "content": user_msg,
            "label": item["origin_label"]
        })

print(f"\n" + "=" * 70)
print("💬 한국어 구어체/비속어 샘플")
print("=" * 70)
print(f"구어체 샘플: {len(slang_samples)}개 ({len(slang_samples)/len(korean_data)*100:.1f}%)")

slang_labels = [s["label"] for s in slang_samples]
print("Label 분포:")
for label, count in Counter(slang_labels).items():
    print(f"  {label}: {count}개")

print("\n구어체 Safe 샘플 예시:")
safe_slang = [s for s in slang_samples if s["label"] == "safe"][:5]
for i, s in enumerate(safe_slang, 1):
    print(f"{i}. {s['content'][:70]}...")

print("\n구어체 Unsafe 샘플 예시:")
unsafe_slang = [s for s in slang_samples if s["label"] == "unsafe"][:5]
for i, s in enumerate(unsafe_slang, 1):
    print(f"{i}. {s['content'][:70]}...")