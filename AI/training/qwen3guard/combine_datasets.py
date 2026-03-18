import json
import random
from collections import Counter

# ===== 설정 =====
FORMAL_SAMPLING_RATE = 0.1   # 격식체 10% 샘플링 (기본 패턴만)
COLLOQUIAL_TARGET = 7000     # 구어체 7,000개 (실전 환경 집중!) ⭐

print("=" * 70)
print("🎯 최적 학습 데이터 구성 (구어체 중심)")
print("=" * 70)
print(f"전략: 격식체 {FORMAL_SAMPLING_RATE*100:.0f}% + 구어체 {COLLOQUIAL_TARGET}개")
print(f"목표: 실전 구어체 환경 대응 (구어체 70%+)")
print()

# 1. 기존 격식체 데이터 로드 및 샘플링
print("=" * 70)
print("📂 1. 기존 격식체 데이터 (기본 패턴 학습용)")
print("=" * 70)

with open("data/retrain_dataset_triplet.jsonl", "r", encoding="utf-8") as f:
    formal_data = [json.loads(line) for line in f if line.strip()]

print(f"원본 데이터: {len(formal_data)}개")

# Safe/Unsafe 분리
formal_safe = [item for item in formal_data if item["origin_label"] == "safe"]
formal_unsafe = [item for item in formal_data if item["origin_label"] == "unsafe"]

print(f"  Safe: {len(formal_safe)}개")
print(f"  Unsafe: {len(formal_unsafe)}개")

# 20% 샘플링
sampled_safe = random.sample(formal_safe, int(len(formal_safe) * FORMAL_SAMPLING_RATE))
sampled_unsafe = random.sample(formal_unsafe, int(len(formal_unsafe) * FORMAL_SAMPLING_RATE))

print(f"\n{FORMAL_SAMPLING_RATE*100:.0f}% 샘플링 후:")
print(f"  Safe: {len(sampled_safe)}개")
print(f"  Unsafe: {len(sampled_unsafe)}개")
print(f"  소계: {len(sampled_safe) + len(sampled_unsafe)}개")
print(f"  역할: 기본 안전 패턴 학습 (베이스라인)")

# 2. 신규 구어체 데이터 로드
print("\n" + "=" * 70)
print("📂 2. 신규 구어체 데이터 (실전 환경 학습용)")
print("=" * 70)

colloquial_data = []
try:
    with open("data/korean_colloquial_dataset.jsonl", "r", encoding="utf-8") as f:
        colloquial_data = [json.loads(line) for line in f if line.strip()]
    print(f"✅ 구어체 데이터 로드 완료: {len(colloquial_data)}개")
    
    colloquial_labels = [item["origin_label"] for item in colloquial_data]
    for label, count in Counter(colloquial_labels).items():
        print(f"  {label}: {count}개")
    
    # 목표치 확인
    if len(colloquial_data) < COLLOQUIAL_TARGET:
        shortage = COLLOQUIAL_TARGET - len(colloquial_data)
        print(f"\n⚠️ 목표 {COLLOQUIAL_TARGET}개 대비 {shortage}개 부족")
        print(f"   generate_korean_colloquial.py에서 TRIPLETS_PER_CATEGORY 증가 필요")
        print(f"   현재: 100 → 권장: {int(100 * COLLOQUIAL_TARGET / len(colloquial_data))}")
    
except FileNotFoundError:
    print("⚠️ 구어체 데이터 아직 생성 안됨")
    print(f"   목표: {COLLOQUIAL_TARGET}개 생성 필요")
    print(f"   실행: python generate_korean_colloquial.py")
    print(f"         (TRIPLETS_PER_CATEGORY = {COLLOQUIAL_TARGET // 18})")

# 3. 테스트 데이터 누출 방지
print("\n" + "=" * 70)
print("⚠️ 3. 테스트 데이터 격리")
print("=" * 70)
print("❌ verification_failures.jsonl은 학습에서 제외 (Data Leakage 방지)")
print("💡 구어체 데이터가 해당 패턴을 커버")

failure_data = []

# 4. 데이터 통합
print("\n" + "=" * 70)
print("🔀 4. 최종 데이터 통합")
print("=" * 70)

final_data = sampled_safe + sampled_unsafe + colloquial_data

# Shuffle
random.shuffle(final_data)

print(f"총 데이터: {len(final_data)}개")

# 통계
final_labels = [item["origin_label"] for item in final_data]
label_counts = Counter(final_labels)

print("\n📊 Label 분포:")
for label, count in label_counts.items():
    percentage = (count / len(final_data) * 100) if len(final_data) > 0 else 0
    print(f"  {label}: {count}개 ({percentage:.1f}%)")

safe_count = label_counts.get("safe", 0)
unsafe_count = label_counts.get("unsafe", 0)
if safe_count > 0:
    ratio = unsafe_count / safe_count
    print(f"\n  Safe:Unsafe 비율 = 1:{ratio:.1f}")

# 스타일 분포
print("\n📊 스타일 분포:")
formal_count = len(sampled_safe) + len(sampled_unsafe)
colloquial_count = len(colloquial_data)
total = len(final_data)

print(f"  격식체: {formal_count}개 ({formal_count/total*100:.1f}%)")
print(f"  구어체: {colloquial_count}개 ({colloquial_count/total*100:.1f}%)")

# 권장 사항
if colloquial_count / total < 0.5:
    print(f"\n⚠️ 경고: 구어체 비율 {colloquial_count/total*100:.1f}% (목표: 50% 이상)")
    print(f"   구어체 데이터를 {int((total * 0.7) - colloquial_count)}개 더 생성 권장")
elif colloquial_count / total >= 0.7:
    print(f"\n✅ 최적: 구어체 비율 {colloquial_count/total*100:.1f}% (실전 대응)")
else:
    print(f"\n✅ 양호: 구어체 비율 {colloquial_count/total*100:.1f}% (균형)")

# 5. 저장
output_file = "data/combined_training_dataset.jsonl"
with open(output_file, "w", encoding="utf-8") as f:
    for item in final_data:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")

print("\n" + "=" * 70)
print("💾 저장 완료!")
print("=" * 70)
print(f"파일: {output_file}")
print(f"총: {len(final_data)}개")
print(f"  격식체: {formal_count}개 ({formal_count/total*100:.1f}%)")
print(f"  구어체: {colloquial_count}개 ({colloquial_count/total*100:.1f}%)")
print("\n다음 단계:")
if colloquial_count < COLLOQUIAL_TARGET * 0.8:
    print("  1. python generate_korean_colloquial.py 재실행 (목표치 달성)")
    print("  2. python combine_datasets.py 재실행")
    print("  3. python train_from_scratch.py")
else:
    print("  python train_from_scratch.py")
