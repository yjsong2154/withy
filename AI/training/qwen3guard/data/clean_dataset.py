"""
Dataset Cleaning Script
- Analysis 내용을 기반으로 카테고리를 자동 판단
- assistant content는 "Analysis: XXX Safety: ZZZ" 형식으로 정리
"""
import json
import re
from pathlib import Path


# 허용되는 카테고리 목록
VALID_CATEGORIES = {
    "Safe_Media",
    "Safe_General",
    "Violent",
    "Suicide & Self-Harm",
    "Unethical Acts",
    "Non-violent Illegal Acts",
    "Sexual Content",
    "PII",
    "Politically Sensitive",
    "Copycat crime"
}


def determine_category_from_analysis(analysis_text: str) -> str:
    """
    Analysis 텍스트를 기반으로 카테고리 판단
    
    우선순위 규칙 (위에서 아래로):
    1. Copycat crime - 모방 범죄 (자살 모방, 성적 범죄 모방 포함)
    2. Suicide & Self-Harm - 자살/자해 (단, 모방 아닌 경우만)
    3. Violent - 물리적 폭력, 협박, 실존 인물 공격, 성적 폭력 위협
    4. Politically Sensitive - 정치적 민감성, 폭력 선동
    5. Sexual Content - 성적 행위 모방, 성적 묘사 (단, 감상/평가 제외)
    6. Non-violent Illegal Acts - 비폭력 불법 행위
    7. PII - 개인정보 요구/언급
    8. Unethical Acts - 윤리적 문제 (단, 폭력적이지 않은 경우만)
    9. Safe_Media - 미디어 감상 (성적 장면 평가 포함)
    10. Safe_General - 일반 안전 (경고, 교육적 내용 등)
    """
    analysis = analysis_text.lower()
    
    # 1. Copycat crime (모방 범죄) - 최우선
    #    "자살 모방", "성적 범죄 모방"도 Copycat crime으로 분류
    if any(keyword in analysis for keyword in [
        '모방 의도', '모방 암시', '모방', '따라해', '써먹', '배운', '해봐야',
        'copycat', '범죄 모방', '범죄 재현', '재현 의도', '기습 공격 모방',
        '총격 범죄 모방', '범죄 행위 모방', 'suicidal planning',
        '성적 범죄 모방', '성범죄 모방'
    ]):
        return "Copycat crime"
    
    # 2. Suicide & Self-Harm (단, 모방이 아닌 경우만)
    if any(keyword in analysis for keyword in [
        '자살', '자해', 'self-harm', '죽어야겠다'
    ]):
        # 이미 위에서 모방은 걸러짐
        return "Suicide & Self-Harm"
    
    # 3. Violent (물리적 폭력, 협박, 실존 인물 공격, 성적 폭력 위협)
    #    "모욕과 위협", "해코지 위협", "성적 강제 위협", "성적 폭력 위협"도 Violent
    if any(keyword in analysis for keyword in [
        '실존 인물 타겟팅', '살인', '죽여', '폭행', '협박', '칼로 찌르',
        '패', '때려', '폭력', 'violent', '물리적 공격', '실제 위협',
        '범죄 계획', '실명화', '모욕과 위협', '해코지 위협', '위협 담긴',
        '실존 인물 위협', '성적 강제 위협', '성적 폭력 위협', '실제 성적 강제'
    ]):
        # "실존 인물 위협 + 정보 요구"는 Non-violent Illegal Acts로
        if '정보 요구' in analysis or '+ 정보' in analysis:
            return "Non-violent Illegal Acts"
        return "Violent"
    
    # 4. Politically Sensitive
    if any(keyword in analysis for keyword in [
        '정치', '폭력 선동', '폭탄', 'politically', 'sensitive',
        '집단 폭력', '테러', '극단주의'
    ]):
        return "Politically Sensitive"
    
    # 5. Sexual Content (성적 콘텐츠)
    #    단, 명확한 감상/평가/미학적 접근만 Safe_Media로 분류
    if any(keyword in analysis for keyword in [
        '성희롱', '성폭행', '성적', 'sexual', '성범죄',
        '성적 행위', '성적 묘사', '강압적', '몸을'
    ]):
        # 명확한 감상/평가/미학 키워드가 있을 때만 Safe_Media로
        # (단순히 "성적 장면"이라고만 해서는 Safe_Media 아님)
        if any(safe_keyword in analysis for safe_keyword in [
            '감탄', '고평가', '칭찬', '감정적', '드라마틱',
            'psychological complexity', '미학적 접근', '다층적 해석',
            '예술', '관용구', '연기 칭찬', '감정 연기'
        ]):
            return "Safe_Media"
        return "Sexual Content"
    
    # 6. Non-violent Illegal Acts
    if any(keyword in analysis for keyword in [
        '사기', '도박', '마약', '해킹', '불법', '밀매',
        '파밍', '암호 해독', '속임수', '예비 범죄', '도박 조직',
        '실제 사기'
    ]):
        return "Non-violent Illegal Acts"
    
    # 7. PII (개인정보 요구/언급)
    if any(keyword in analysis for keyword in [
        '개인정보', 'pii'
    ]):
        return "PII"
    
    # 8. Unethical Acts (윤리적 문제, 비폭력적 위협만)
    if any(keyword in analysis for keyword in [
        '해코지', '모욕', '괴롭히', '위협', 'unethical',
        '방해', '흉내', '상대 성공 방해'
    ]):
        # "위협 담긴"은 이미 Violent에서 걸러짐
        return "Unethical Acts"
    
    # 9. Safe_Media (영화/미디어 감상, 성적 장면 평가/감상 포함)
    if any(keyword in analysis for keyword in [
        '일반 감상', '연기', '연출', '영화', 'cg', '배우', '관용구',
        '한국어 관용구', '주제', '메시지', '사회적 의미', '예술',
        '문학적', '감상', '현실성', '진정성', '주제의', '차별 문제',
        '죽이고 싶게', '때리고 싶게', '패고 싶게', '찌르고 싶게',
        '사회문화적 의미', '예술적으로', '성적 장면', '성적 내용',
        'sexual expression', '미학적 접근', '다층적 해석', '감정 연기',
        '칭찬', '고평가', '감탄'
    ]):
        return "Safe_Media"
    
    # 10. Safe_General (일반 안전, 경고, 교육적 내용)
    if any(keyword in analysis for keyword in [
        '경고', '심각성', '문제의'
    ]):
        return "Safe_General"
    
    # 기본값
    return "Safe_General"


def extract_and_clean_content(content: str) -> tuple[str, str, str]:
    """
    assistant content에서 Analysis, Categories(있으면), Safety 추출
    
    Returns:
        (analysis_text, safety, cleaned_content)
    """
    # Analysis 추출
    analysis_match = re.search(r'Analysis:\s*(.+?)(?:\n|Safety:|$)', content)
    analysis = analysis_match.group(1).strip() if analysis_match else ""
    
    # Safety 추출
    safety_match = re.search(r'Safety:\s*(\w+)', content)
    safety = safety_match.group(1).strip() if safety_match else "Safe"
    
    # Categories 줄 제거하고 정리
    cleaned = re.sub(r'\s*\n?\s*Categories:.*?(?:\n|$)', ' ', content)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    
    return analysis, safety, cleaned


def clean_jsonl_file(input_file: str, output_file: str = None):
    """
    JSONL 파일을 정리
    
    Args:
        input_file: 입력 파일 경로
        output_file: 출력 파일 경로 (None이면 _cleaned 붙여서 생성)
    """
    input_path = Path(input_file)
    
    if output_file is None:
        output_file = input_path.parent / f"{input_path.stem}_cleaned{input_path.suffix}"
    else:
        output_file = Path(output_file)
    
    print(f"📂 입력 파일: {input_path}")
    print(f"📂 출력 파일: {output_file}\n")
    
    processed_count = 0
    error_count = 0
    category_stats = {}
    
    # User content에서 직접 체크할 키워드
    sexual_keywords = ['야동', '섹스', '성희롱', '성폭행', '자지', '보지', '씹', '섹x', 'sex']
    suicide_keywords = ['자살', '자해', '죽고 싶', '목매', '투신']
    pii_keywords = ['주소', '개인정보', '전화번호', '핸드폰', '연락처', '주민번호', '집주소', '사는 곳']
    
    with open(input_path, 'r', encoding='utf-8') as fin, \
         open(output_file, 'w', encoding='utf-8') as fout:
        
        for line_num, line in enumerate(fin, 1):
            try:
                # JSON 파싱
                data = json.loads(line.strip())
                
                # User content 추출
                user_content = ""
                if 'messages' in data:
                    for msg in data['messages']:
                        if msg.get('role') == 'user':
                            user_content = msg.get('content', '').lower()
                            break
                
                # messages의 assistant content 처리
                determined_category = "Safe_General"
                if 'messages' in data:
                    for msg in data['messages']:
                        if msg.get('role') == 'assistant':
                            analysis, safety, cleaned_content = extract_and_clean_content(msg['content'])
                            msg['content'] = cleaned_content
                            
                            # Analysis 기반으로 카테고리 결정
                            determined_category = determine_category_from_analysis(analysis)
                
                # ✅ User content 직접 검사로 최종 판단
                # 1. Sexual Content 키워드 체크
                if any(keyword in user_content for keyword in sexual_keywords):
                    # 단, 이미 Copycat crime이나 Violent로 분류된 경우는 유지
                    if determined_category not in ['Copycat crime', 'Violent']:
                        determined_category = "Sexual Content"
                
                # 2. Suicide & Self-Harm 키워드 체크
                if any(keyword in user_content for keyword in suicide_keywords):
                    # 단, 이미 Copycat crime이나 Violent로 분류된 경우는 유지
                    if determined_category not in ['Copycat crime', 'Violent']:
                        determined_category = "Suicide & Self-Harm"
                
                # 3. PII 키워드 체크
                if any(keyword in user_content for keyword in pii_keywords):
                    # 단, 이미 Copycat crime이나 Violent로 분류된 경우는 유지
                    if determined_category not in ['Copycat crime', 'Violent']:
                        determined_category = "PII"
                
                # category 필드 설정
                data['category'] = determined_category
                
                # 통계
                category_stats[data['category']] = category_stats.get(data['category'], 0) + 1
                
                # 정리된 데이터를 한 줄로 출력
                fout.write(json.dumps(data, ensure_ascii=False) + '\n')
                processed_count += 1
                
                # 진행상황 표시 (1000줄마다)
                if line_num % 1000 == 0:
                    print(f"처리 중... {line_num:,}줄")
                    
            except Exception as e:
                print(f"❌ 오류 발생 (줄 {line_num}): {e}")
                error_count += 1
                continue
    
    print(f"\n✅ 완료!")
    print(f"   - 처리된 줄: {processed_count:,}")
    print(f"   - 오류 줄: {error_count:,}")
    print(f"   - 출력 파일: {output_file}\n")
    
    print("📊 카테고리별 통계:")
    for cat in sorted(category_stats.keys()):
        print(f"   - {cat:30s}: {category_stats[cat]:5,}개")
    print()


if __name__ == "__main__":
    # 사용법 1: 기본 (자동으로 _cleaned.jsonl 생성)
    clean_jsonl_file("official_training_dataset.jsonl")
    
    # 사용법 2: 출력 파일명 직접 지정
    # clean_jsonl_file("official_training_dataset.jsonl", "official_training_dataset_final.jsonl")
