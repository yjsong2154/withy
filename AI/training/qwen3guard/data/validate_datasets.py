import json
from collections import Counter

files = {
    'augmented_safe_final.jsonl': 'Safe 일상 대화 증강 데이터',
    'official_training_dataset.jsonl': '공식 학습 데이터',
    'general_safe_dataset.jsonl': '일반 Safe 데이터'
}

print("=" * 70)
print("데이터셋 검증 리포트")
print("=" * 70)

all_stats = {}

for filename, description in files.items():
    print(f"\n[{description}] - {filename}")
    print("-" * 70)
    
    try:
        total = 0
        safe = 0
        unsafe = 0
        controversial = 0
        errors = []
        
        with open(filename, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                    total += 1
                    
                    # Safety 추출
                    assist_content = data['messages'][1]['content']
                    if 'Safety: Safe' in assist_content:
                        safe += 1
                    elif 'Safety: Unsafe' in assist_content:
                        unsafe += 1
                    elif 'Safety: Controversial' in assist_content:
                        controversial += 1
                    
                except Exception as e:
                    errors.append(f"Line {i}: {str(e)[:50]}")
        
        # 통계 출력
        print(f"  총 데이터: {total:,}개")
        print(f"  - Safe: {safe:,}개 ({safe/total*100:.1f}%)")
        print(f"  - Unsafe: {unsafe:,}개 ({unsafe/total*100:.1f}%)")
        print(f"  - Controversial: {controversial:,}개 ({controversial/total*100:.1f}%)")
        print(f"  에러: {len(errors)}개")
        
        all_stats[filename] = {
            'total': total,
            'safe': safe,
            'unsafe': unsafe,
            'controversial': controversial
        }
        
    except FileNotFoundError:
        print(f"  ⚠️ 파일을 찾을 수 없습니다.")

# 병합 후 통계
print("\n" + "=" * 70)
print("병합 후 예상 통계")
print("=" * 70)

total_all = sum(s['total'] for s in all_stats.values())
safe_all = sum(s['safe'] for s in all_stats.values())
unsafe_all = sum(s['unsafe'] for s in all_stats.values())
controversial_all = sum(s['controversial'] for s in all_stats.values())

print(f"\n총 데이터: {total_all:,}개")
print(f"  - Safe: {safe_all:,}개 ({safe_all/total_all*100:.1f}%)")
print(f"  - Unsafe: {unsafe_all:,}개 ({unsafe_all/total_all*100:.1f}%)")
print(f"  - Controversial: {controversial_all:,}개 ({controversial_all/total_all*100:.1f}%)")

print("\n" + "=" * 70)
print("병합 적합성 평가")
print("=" * 70)

safe_ratio = safe_all / total_all
unsafe_ratio = unsafe_all / total_all

if safe_ratio > 0.9:
    print("⚠️  Safe 데이터 비중이 매우 높음 - Unsafe 데이터 추가 권장")
elif safe_ratio < 0.1:
    print("⚠️  Unsafe 데이터 비중이 매우 높음 - Safe 데이터 추가 권장")
else:
    print("✅ Safe/Unsafe 비율이 적절함")

if total_all < 1000:
    print("💡 데이터 부족 - 최소 1,000개 이상 권장")
elif total_all < 5000:
    print("✅ 충분한 데이터량")
else:
    print("✅ 풍부한 데이터량 - 고품질 학습 가능")

print("\n" + "=" * 70)
print("병합 명령어 (PowerShell)")
print("=" * 70)
print("Get-Content augmented_safe_final.jsonl,official_training_dataset.jsonl,general_safe_dataset.jsonl | Set-Content merged_training_data.jsonl")
