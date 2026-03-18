import re
import json
import pandas as pd

# ==========================================
# ⚙️ 설정
# ==========================================
INPUT_LOG_FILE = "raw_logs.txt"        # 여기에 로그 전체를 붙여넣으세요
OUTPUT_CSV_FILE = "full_review_results.csv"

def extract_json_from_logs():
    print("🚀 [로그 추출기] 파일 분석 시작...")
    
    try:
        with open(INPUT_LOG_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        print(f"❌ 오류: '{INPUT_LOG_FILE}' 파일이 없습니다.")
        return

    # 1. 1차 정제: GMS 로그의 이스케이프 문자(\")를 실제 따옴표(")로 변환
    # (주의: JSON 문자열 내부의 따옴표와 헷갈리지 않도록 전역 치환하되, 구조 유지)
    # GMS 로그는 전체가 JSON 포맷인 경우가 많으므로, content 필드 내부의 텍스트를 추출하는 것이 가장 안전함.
    
    extracted_data = []
    
    # 전략 A: "content" 필드 내부에 있는 JSON 문자열을 정규표현식으로 직접 조준
    # 패턴: "content":[{"type":"text","text":" ... "}] 구조에서 ... 부분 추출
    
    # 이 패턴은 text 필드 값 안에 있는 ```json ... ``` 블록을 찾습니다.
    # (이스케이프된 따옴표 처리가 까다로우므로, 단순화된 패턴 사용)
    
    # 2. 범용적인 JSON 배열 찾기 (대괄호 [ ... ] 로 둘러싸여 있고, 내부에 "new_safety"가 있는 것)
    # 이스케이프 문자(\n, \")가 섞여 있어도 찾을 수 있도록 유연한 패턴 사용
    
    # 먼저 \n, \r 등을 실제 줄바꿈으로 변경하여 가독성 확보
    content = content.replace('\\n', '\n').replace('\\r', '')
    content = content.replace('\\"', '"') # 이스케이프 된 따옴표 복구

    # 마크다운 코드 블록 패턴 (```json ... ```)
    pattern = r'```json\s*(\[\s*\{.*?\}\s*\])\s*```'
    matches = re.findall(pattern, content, re.DOTALL)
    
    # 만약 마크다운 없이 바로 리스트가 나오는 경우 대비
    if not matches:
        pattern_raw = r'(\[\s*\{.*?\"new_safety\".*?\}\s*\])'
        matches = re.findall(pattern_raw, content, re.DOTALL)

    print(f"🔍 총 {len(matches)}개의 데이터 블록을 발견했습니다.")

    for i, json_str in enumerate(matches):
        try:
            # JSON 파싱
            data = json.loads(json_str)
            if isinstance(data, list):
                extracted_data.extend(data)
            else:
                print(f"⚠️ {i+1}번째 블록은 리스트가 아닙니다.")
        except json.JSONDecodeError as e:
            # 혹시 파싱 에러가 나면, 조금 더 청소해서 재시도
            try:
                # 가끔 끝에 이상한 문자가 붙는 경우 제거
                cleaned_str = json_str.strip()
                data = json.loads(cleaned_str)
                extracted_data.extend(data)
            except:
                print(f"⚠️ {i+1}번째 블록 파싱 실패: {e}")
                continue

    # 3. 결과 저장
    if extracted_data:
        df = pd.DataFrame(extracted_data)
        
        # 중복 제거 (ID 기준)
        if 'id' in df.columns:
            df = df.drop_duplicates(subset=['id'])
        
        # 컬럼 이름 통일 (label -> new_safety)
        if 'label' in df.columns:
            if 'new_safety' not in df.columns:
                df['new_safety'] = df['label']
            else:
                df['new_safety'] = df['label'].fillna(df['new_safety'])

        df.to_csv(OUTPUT_CSV_FILE, index=False, encoding='utf-8-sig')
        
        print("\n" + "="*40)
        print(f"🎉 추출 성공! 총 {len(df)}건의 데이터를 복구했습니다.")
        print(f"📂 저장된 파일: {OUTPUT_CSV_FILE}")
        print("👉 이제 '2_merge_hybrid.py'를 실행하세요.")
        print("="*40)
    else:
        print("\n❌ 추출된 데이터가 없습니다. 로그 형식이 예상과 다릅니다.")
        print("팁: raw_logs.txt 파일에 GMS 로그 전체를 그대로 붙여넣었는지 확인해주세요.")

if __name__ == "__main__":
    extract_json_from_logs()