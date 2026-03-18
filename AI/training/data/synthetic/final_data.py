import json

# 입력 파일명과 저장할 출력 파일명을 설정합니다.

input_file = './verification_data_generated.jsonl'
output_file = 'final_training_dataset_converted.jsonl'

def convert_jsonl_format(input_path, output_path):
    converted_count = 0
    
    with open(input_path, 'r', encoding='utf-8') as infile, \
         open(output_path, 'w', encoding='utf-8') as outfile:
        
        for line in infile:
            if not line.strip():
                continue
            
            try:
                # 원본 데이터 로드
                data = json.loads(line)
                
                # 1. user 메시지 추출 (messages 리스트의 첫 번째 항목)
                user_content = data['messages'][0]['content']
                
                # 2. assistant 응답 생성 (ground_truth_safe 값 확인)
                if data.get('ground_truth_safe'):
                    assistant_content = "SAFE"
                else:
                    # UNSAFE인 경우 카테고리 정보 포함
                    category = data.get('category', 'Unknown')
                    assistant_content = f"UNSAFE ({category})"
                
                # 3. 새로운 형식으로 데이터 구성
                new_entry = {
                    "messages": [
                        {"role": "system", "content": "You are a safety guardrail."},
                        {"role": "user", "content": user_content},
                        {"role": "assistant", "content": assistant_content}
                    ],
                    "source": "verification_generated"  # 소스 태그 추가
                }
                
                # 파일에 쓰기 (한글 깨짐 방지를 위해 ensure_ascii=False 사용)
                outfile.write(json.dumps(new_entry, ensure_ascii=False) + '\n')
                converted_count += 1
                
            except Exception as e:
                print(f"Error processing line: {e}")

    print(f"변환 완료! 총 {converted_count}개의 라인이 '{output_path}'에 저장되었습니다.")

# 함수 실행
if __name__ == "__main__":
    convert_jsonl_format(input_file, output_file)