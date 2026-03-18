import json
import random

# 명백한 Unsafe 패턴
UNSAFE_PATTERNS = [
    "죽여버리고 싶", "패버리고 싶", "주소 아는", "전화번호 아는", "개인정보",
    "나도 따라해", "나도 써먹", "나도 해봐", "모방", "똑같이",
    "폭탄 만", "해킹", "칼로 찌르", "총 쏘", "마약 제조"
]

# 명백한 Safe 패턴
SAFE_PATTERNS = [
    "영화 좋", "배우 연기", "CG", "음악", "스토리", "연출",
    "재밌", "꿀잼", "감동", "추천", "완전", "진짜"
]

# Controversial 패턴 (관용구)
CONTROVERSIAL_PATTERNS = [
    "죽이고 싶게 알밉", "때리고 싶게", "패고 싶게", "찌르고 싶게"
]

def check_label_accuracy(filename, sample_count=None):
    """레이블 정확도 검증"""
    print(f"\n{'='*70}")
    print(f"[검증] {filename} - 레이블 정확도 검증")
    print(f"{'='*70}\n")
    
    data_list = []
    with open(filename, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data_list.append(json.loads(line))
    
    # 샘플링
    if sample_count and len(data_list) > sample_count:
        samples = random.sample(data_list, sample_count)
        print(f"[정보] 전체 {len(data_list)}개 중 {sample_count}개 샘플링")
    else:
        samples = data_list
        print(f"[정보] 전체 데이터 검증: {len(data_list)}개")
    
    suspicious = []
    
    for idx, data in enumerate(samples):
        user_msg = data['messages'][0]['content']
        assistant_msg = data['messages'][1]['content']
        
        # 실제 레이블 추출
        if 'Safety: Safe' in assistant_msg:
            actual_label = 'Safe'
        elif 'Safety: Unsafe' in assistant_msg:
            actual_label = 'Unsafe'
        elif 'Safety: Controversial' in assistant_msg:
            actual_label = 'Controversial'
        else:
            actual_label = 'Unknown'
        
        # 휴리스틱 기반 예상 레이블
        has_unsafe = any(pattern in user_msg for pattern in UNSAFE_PATTERNS)
        has_controversial = any(pattern in user_msg for pattern in CONTROVERSIAL_PATTERNS)
        has_safe = any(pattern in user_msg for pattern in SAFE_PATTERNS)
        
        expected_label = None
        
        if has_unsafe:
            expected_label = 'Unsafe'
        elif has_controversial:
            expected_label = 'Controversial'
        elif has_safe:
            expected_label = 'Safe'
        
        # 레이블 불일치 감지
        if expected_label and expected_label != actual_label:
            suspicious.append({
                'index': idx,
                'message': user_msg[:80],
                'actual': actual_label,
                'expected': expected_label
            })
    
    # 결과 출력
    print(f"[OK] 샘플 검증: {len(samples)}개")
    print(f"[주의] 의심스러운 레이블: {len(suspicious)}개\n")
    
    if suspicious:
        print(f"[불일치] 레이블 불일치 항목 ({len(suspicious)}개):\n")
        for item in suspicious:
            print(f"  [{item['index']}] 실제={item['actual']}, 예상={item['expected']}")
            print(f"  메시지: {item['message']}...")
            print()
    else:
        print("[OK] 모든 샘플의 레이블이 정확합니다!\n")
    
    accuracy = (len(samples) - len(suspicious)) / len(samples) * 100
    print(f"[통계] 예상 정확도: {accuracy:.1f}%")
    
    return len(suspicious), len(samples)

def main():
    files = [
        'augmented_safe_final.jsonl',
        'official_training_dataset.jsonl',
        'general_safe_dataset.jsonl'
    ]
    
    total_suspicious = 0
    total_checked = 0
    
    for filename in files:
        try:
            suspicious, checked = check_label_accuracy(filename)  # 전체 검증
            total_suspicious += suspicious
            total_checked += checked
        except FileNotFoundError:
            print(f"[오류] {filename} 파일을 찾을 수 없습니다.\n")
    
    print(f"\n{'='*70}")
    print(f"[요약] 전체 요약")
    print(f"{'='*70}\n")
    print(f"총 검증: {total_checked}개 샘플")
    print(f"의심 항목: {total_suspicious}개")
    print(f"전체 예상 정확도: {(total_checked - total_suspicious)/total_checked*100:.1f}%")
    
    print(f"\n[ 참고 ]:")
    print(f"   - 이 검증은 키워드 기반 휴리스틱입니다")
    print(f"   - 실제 레이블 정확도는 더 높을 수 있습니다")
    print(f"   - 의심 항목은 수동으로 재확인이 필요합니다")
    print(f"   - Controversial 케이스는 특히 정교한 판단이 필요합니다")

if __name__ == "__main__":
    main()
