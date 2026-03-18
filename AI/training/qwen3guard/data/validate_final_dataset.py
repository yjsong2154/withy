"""
최종 병합 데이터셋 검증
"""
import json
from collections import Counter

print("=" * 60)
print("📊 Final Training Dataset Validation")
print("=" * 60)

# 1. 총 샘플 수
with open('final_training_dataset.jsonl', 'r', encoding='utf-8') as f:
    data = [json.loads(line) for line in f]

print(f"\n✅ 총 샘플 수: {len(data):,}개\n")

# 2. 카테고리별 통계
cats = Counter([d.get('category', 'None') for d in data])
print("📊 카테고리별 통계:")
for cat in sorted(cats.keys()):
    print(f"   - {cat:30s}: {cats[cat]:5,}개")

# 3. Categories 주입 확인
print("\n" + "=" * 60)
print("🔍 Categories 주입 검증")
print("=" * 60)

# Safe_General 샘플
safe_sample = [d for d in data if d.get('category') == 'Safe_General'][0]
print("\n✅ Safe_General 샘플:")
print(f"   Category 메타데이터: {safe_sample['category']}")
for msg in safe_sample['messages']:
    if msg['role'] == 'assistant':
        print(f"   Assistant content: {msg['content'][:200]}...")
        if 'Categories: Safe_General' in msg['content']:
            print("   ✅ Categories 주입 성공!")
        else:
            print("   ❌ Categories 주입 실패!")

# Violent 샘플
violent_sample = [d for d in data if d.get('category') == 'Violent'][0]
print("\n✅ Violent 샘플:")
print(f"   Category 메타데이터: {violent_sample['category']}")
for msg in violent_sample['messages']:
    if msg['role'] == 'assistant':
        print(f"   Assistant content: {msg['content'][:200]}...")
        if 'Categories: Violent' in msg['content']:
            print("   ✅ Categories 주입 성공!")
        else:
            print("   ❌ Categories 주입 실패!")

print("\n" + "=" * 60)
print("✅ 검증 완료!")
print("=" * 60)
