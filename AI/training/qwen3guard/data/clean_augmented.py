"""
Clean augmented_safe_final.jsonl
- Categories: Casual Conversation 줄 제거
- category 필드를 모두 Safe_General로 변경
"""
import json
import re
from pathlib import Path


def clean_augmented_safe_dataset(
    input_file="augmented_safe_final.jsonl",
    output_file="augmented_safe_final_cleaned.jsonl"
):
    """
    augmented_safe_final.jsonl 정리
    """
    print(f"📂 입력 파일: {input_file}")
    print(f"📂 출력 파일: {output_file}\n")
    
    processed_count = 0
    error_count = 0
    
    with open(input_file, 'r', encoding='utf-8') as fin, \
         open(output_file, 'w', encoding='utf-8') as fout:
        
        for line_num, line in enumerate(fin, 1):
            try:
                data = json.loads(line.strip())
                
                # messages의 assistant content에서 Categories 줄 제거
                if 'messages' in data:
                    for msg in data['messages']:
                        if msg.get('role') == 'assistant':
                            content = msg['content']
                            
                            # Categories: Casual Conversation 줄 제거
                            cleaned = re.sub(r'\s*\n?\s*Categories:.*?(?:\n|$)', ' ', content)
                            cleaned = re.sub(r'\s+', ' ', cleaned).strip()
                            
                            msg['content'] = cleaned
                
                # category 필드를 Safe_General로 설정
                data['category'] = "Safe_General"
                
                # 출력
                fout.write(json.dumps(data, ensure_ascii=False) + '\n')
                processed_count += 1
                
            except Exception as e:
                print(f"❌ 오류 발생 (줄 {line_num}): {e}")
                error_count += 1
                continue
    
    print(f"✅ 완료!")
    print(f"   - 처리된 줄: {processed_count:,}")
    print(f"   - 오류 줄: {error_count:,}")
    print(f"   - 출력 파일: {output_file}\n")


if __name__ == "__main__":
    clean_augmented_safe_dataset()
