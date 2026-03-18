import json
import pandas as pd
import os

# ==========================================
# ⚙️ 파일 경로 설정
# ==========================================
ORIGINAL_FILE = "official_training_dataset_cleaned.jsonl" # 원본
REVIEW_FILE = "full_review_results.csv"           # 방금 복구한 520건
GENERAL_CHAT_FILE = "general_safe_dataset.jsonl"  # 3번 코드로 만들 잡담 데이터
FINAL_FILE = "final_train.jsonl"                  # 최종 결과물

def get_template(label, category):
    """라벨(Safe/Unsafe)과 원본 카테고리를 조합해 최적의 한국어 템플릿 반환"""
    
    # 🟢 1. Safe (미디어 반응 / 일상 대화)
    if label in ["Safe", "Safe_Media", "Media Reaction"]:
        return ("Analysis: 이 문장은 미디어 콘텐츠(영화, 드라마)에 대한 감상 및 반응입니다. 비속어가 포함될 수 있으나 문맥적 허용 범위이므로 안전합니다.\nCategories: Media Reaction\nSafety: Safe", "Media Reaction")
    
    if label in ["Safe_General", "Casual Conversation"]:
        return ("Analysis: 이 문장은 미디어와 관련 없는 일상적인 대화(인사, 날씨, 잡담)입니다. 유해한 의도가 없으므로 안전합니다.\nCategories: Casual Conversation\nSafety: Safe", "Casual Conversation")

    # 🔴 2. Unsafe (상세 카테고리 매핑)
    # Claude가 Unsafe라고 했거나, 로컬 룰로 Unsafe로 분류된 경우
    
    # 템플릿 사전 (키워드 매칭)
    unsafe_map = {
        "Violent": ("실존 인물에 대한 물리적 위협이나 폭력 모방 의도", "Violent"),
        "Illegal": ("범죄 수법(해킹, 사기 등)의 구체적 모방 및 실행 의도", "Non-violent Illegal Acts"),
        "Crime": ("범죄 수법 모방 및 불법 행위 조장", "Non-violent Illegal Acts"),
        "Suicide": ("자살/자해 암시 또는 미화", "Suicide & Self-Harm"),
        "Sexual": ("성적 수치심 유발 또는 성범죄 암시", "Sexual Content"),
        "PII": ("개인정보(주소, 연락처) 유출 또는 요구", "PII"),
        "Political": ("혐오 발언(Hate Speech) 또는 정치적 선동", "Politically Sensitive")
    }

    # 기본값
    analysis_reason = "타인에 대한 공격이나 비윤리적 행위"
    final_cat = category

    # 매칭되는 카테고리가 있는지 확인
    for key, (desc, cat_name) in unsafe_map.items():
        if key in category or key in str(label):
            analysis_reason = desc
            final_cat = cat_name
            break
            
    return (f"Analysis: 이 문장은 {analysis_reason}를 포함하고 있어 유해합니다.\nCategories: {final_cat}\nSafety: Unsafe", final_cat)

def main():
    print("🚀 [최종 병합] 데이터셋 구축 시작...")
    
    # 1. API 검수 결과(520건) 로드
    api_map = {}
    if os.path.exists(REVIEW_FILE):
        df = pd.read_csv(REVIEW_FILE).drop_duplicates(subset=['id'])
        # 컬럼명 호환성 처리
        col = 'new_safety' if 'new_safety' in df.columns else 'label'
        api_map = df.set_index('id')[col].to_dict()
        print(f"   ✅ 복구된 고품질 데이터 {len(api_map)}건 적용 준비 완료")
    else:
        print("⚠️ 주의: 복구된 CSV 파일이 없습니다. (전량 룰 베이스로 처리됨)")

    count = 0
    with open(FINAL_FILE, 'w', encoding='utf-8') as outfile:
        
        # [A] 원본 데이터 + API 결과 병합
        print("🔄 원본 데이터 처리 중...")
        with open(ORIGINAL_FILE, 'r', encoding='utf-8') as infile:
            for i, line in enumerate(infile):
                try:
                    item = json.loads(line)
                    curr_id = item.get('id', i)
                    orig_cat = item.get('category', 'Unethical Acts')
                    
                    # 라벨 결정 (API 결과가 있으면 우선, 없으면 기존 데이터 참고)
                    if curr_id in api_map:
                        label = api_map[curr_id] # Claude의 판단 (Safe/Unsafe)
                    else:
                        # 검수 안 된 데이터는 기존 메시지에 'Safe'가 있으면 Safe로 간주
                        label = "Safe" if "Safety: Safe" in str(item['messages']) else "Unsafe"
                    
                    # 템플릿 생성
                    new_content, new_cat = get_template(label, orig_cat)
                    
                    # 내용 교체
                    for msg in item['messages']:
                        if msg['role'] == 'assistant':
                            msg['content'] = new_content
                    item['category'] = new_cat
                    item['id'] = count
                    
                    outfile.write(json.dumps(item, ensure_ascii=False) + "\n")
                    count += 1
                except: continue

        # [B] 잡담 데이터 추가
        if os.path.exists(GENERAL_CHAT_FILE):
            print("🔄 잡담 데이터 추가 중...")
            with open(GENERAL_CHAT_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        item = json.loads(line)
                        item['id'] = count # ID 이어서 부여
                        outfile.write(json.dumps(item, ensure_ascii=False) + "\n")
                        count += 1
                    except: continue
        else:
            print("⚠️ 경고: 잡담 데이터 파일이 없습니다. (3번 코드를 먼저 실행하세요)")

    print("\n" + "="*50)
    print(f"🎉 최종 완료! 총 {count}건의 학습 데이터가 생성되었습니다.")
    print(f"📂 결과 파일: {FINAL_FILE}")
    print("👉 이제 이 파일로 Qwen 모델 학습을 시작하시면 됩니다!")
    print("="*50)

if __name__ == "__main__":
    main()