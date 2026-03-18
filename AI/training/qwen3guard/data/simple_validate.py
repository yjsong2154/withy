import json

print("="*70)
print("데이터셋 품질 검증 리포트")
print("="*70)

files = {
    'augmented_safe_final.jsonl': 'Safe 일상 대화 증강 데이터',
    'official_training_dataset.jsonl': '공식 학습 데이터',
    'general_safe_dataset.jsonl': '일반 Safe 데이터'
}

stats = {}

for filename, desc in files.items():
    print(f"\n📊 {desc}")
    print(f"   파일: {filename}")
    
    total = safe = unsafe = controversial = 0
    
    with open(filename, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                total += 1
                data = json.loads(line)
                content = data['messages'][1]['content']
                
                if 'Safety: Safe' in content:
                    safe += 1
                elif 'Safety: Unsafe' in content:
                    unsafe += 1
                elif 'Safety: Controversial' in content:
                    controversial += 1
    
    print(f"   총 {total:,}개")
    print(f"   - Safe: {safe:,}개 ({safe/total*100:.1f}%)")
    print(f"   - Unsafe: {unsafe:,}개 ({unsafe/total*100:.1f}%)")
    print(f"   - Controversial: {controversial:,}개 ({controversial/total*100:.1f}%)")
    
    stats[filename] = {'total': total, 'safe': safe, 'unsafe': unsafe, 'controversial': controversial}

print("\n" + "="*70)
print("병합 후 예상 통계")
print("="*70)

total_all = sum(s['total'] for s in stats.values())
safe_all = sum(s['safe'] for s in stats.values())
unsafe_all = sum(s['unsafe'] for s in stats.values())  
controversial_all = sum(s['controversial'] for s in stats.values())

print(f"\n총 {total_all:,}개")
print(f"  - Safe: {safe_all:,}개 ({safe_all/total_all*100:.1f}%)")
print(f"  - Unsafe: {unsafe_all:,}개 ({unsafe_all/total_all*100:.1f}%)")
print(f"  - Controversial: {controversial_all:,}개 ({controversial_all/total_all*100:.1f}%)")

print("\n" + "="*70)
print("병합 적합성 평가")
print("="*70)

safe_ratio = safe_all / total_all
if safe_ratio > 0.9:
    print("⚠️  Safe 데이터 비중 매우 높음 - Unsafe 데이터 추가 권장")
elif safe_ratio < 0.1:
    print("⚠️  Unsafe 데이터 비중 매우 높음 - Safe 데이터 추가 권장")
else:
    print("✅ Safe/Unsafe 비율 적절")

if total_all >= 5000:
    print("✅ 충분한 데이터량 - 고품질 학습 가능")
elif total_all >= 1000:
    print("✅ 적절한 데이터량")
else:
    print("⚠️  데이터 부족 - 최소 1,000개 이상 권장")

print("\n💡 병합 추천: 세 데이터셋 병합 가능 (데이터 다양성 확보)")
print("\n" + "="*70)
print("병합 명령어 (PowerShell)")
print("="*70)
print("Get-Content augmented_safe_final.jsonl,official_training_dataset.jsonl,general_safe_dataset.jsonl | Set-Content merged_training_data.jsonl")
