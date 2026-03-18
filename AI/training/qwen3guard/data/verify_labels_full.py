import json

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

def check_label_accuracy(filename, output_file):
    """레이블 정확도 검증"""
    output_file.write(f"\n{'='*70}\n")
    output_file.write(f"📋 {filename} - 레이블 정확도 검증\n")
    output_file.write(f"{'='*70}\n\n")
    
    data_list = []
    with open(filename, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data_list.append(json.loads(line))
    
    output_file.write(f"✅ 전체 데이터: {len(data_list):,}개\n\n")
    
    suspicious = []
    
    for idx, data in enumerate(data_list):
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
    output_file.write(f"⚠️  의심스러운 레이블: {len(suspicious):,}개\n\n")
    
    if suspicious:
        output_file.write(f"🔍 레이블 불일치 항목 ({len(suspicious):,}개):\n\n")
        for item in suspicious:
            output_file.write(f"  [{item['index']}] 실제={item['actual']}, 예상={item['expected']}\n")
            output_file.write(f"  메시지: {item['message']}...\n\n")
    else:
        output_file.write("✅ 모든 데이터의 레이블이 정확합니다!\n\n")
    
    accuracy = (len(data_list) - len(suspicious)) / len(data_list) * 100
    output_file.write(f"📊 예상 정확도: {accuracy:.1f}%\n")
    
    return len(suspicious), len(data_list)

def main():
    files = [
        'augmented_safe_final.jsonl',
        'official_training_dataset.jsonl',
        'general_safe_dataset.jsonl'
    ]
    
    # UTF-8로 파일 열기
    with open('label_accuracy_report.txt', 'w', encoding='utf-8') as output_file:
        output_file.write("="*70 + "\n")
        output_file.write("데이터셋 레이블 정확도 전체 검증 리포트\n")
        output_file.write("="*70 + "\n")
        
        total_suspicious = 0
        total_checked = 0
        
        for filename in files:
            try:
                suspicious, checked = check_label_accuracy(filename, output_file)
                total_suspicious += suspicious
                total_checked += checked
            except FileNotFoundError:
                output_file.write(f"❌ {filename} 파일을 찾을 수 없습니다.\n\n")
            except Exception as e:
                output_file.write(f"❌ {filename} 처리 중 에러: {e}\n\n")
        
        output_file.write(f"\n{'='*70}\n")
        output_file.write(f"📊 전체 요약\n")
        output_file.write(f"{'='*70}\n\n")
        output_file.write(f"총 검증: {total_checked:,}개\n")
        output_file.write(f"의심 항목: {total_suspicious:,}개\n")
        if total_checked > 0:
            output_file.write(f"전체 예상 정확도: {(total_checked - total_suspicious)/total_checked*100:.1f}%\n")
        
        output_file.write(f"\n💡 참고:\n")
        output_file.write(f"   - 이 검증은 키워드 기반 휴리스틱입니다\n")
        output_file.write(f"   - 실제 레이블 정확도는 더 높을 수 있습니다\n")
        output_file.write(f"   - 의심 항목은 수동으로 재확인이 필요합니다\n")
        output_file.write(f"   - Controversial 케이스는 특히 정교한 판단이 필요합니다\n")
    
    print("✅ 리포트 생성 완료: label_accuracy_report.txt")

if __name__ == "__main__":
    main()
