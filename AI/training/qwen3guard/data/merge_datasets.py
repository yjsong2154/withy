"""
Dataset Merger for Qwen3Guard Training
3개의 JSONL 파일을 하나로 병합하여 최종 학습 데이터 생성
🔥 category 메타데이터를 보고 assistant content에 Categories 자동 추가
"""
import json
import re
from pathlib import Path
from collections import Counter


def inject_categories_to_content(data):
    """
    category 메타데이터를 읽어서 assistant content에 Categories 삽입
    
    Before: "Analysis: XXX Safety: ZZZ"
    After:  "Analysis: XXX Categories: Violent Safety: ZZZ"
    """
    category = data.get('category', 'Safe_General')
    
    if 'messages' in data:
        for msg in data['messages']:
            if msg.get('role') == 'assistant':
                content = msg['content']
                
                # 이미 Categories가 있으면 제거 (중복 방지)
                content = re.sub(r'\s*Categories:.*?(?=Safety:|$)', '', content)
                
                # Safety: 앞에 Categories 삽입
                if 'Safety:' in content:
                    content = content.replace('Safety:', f'Categories: {category} Safety:')
                else:
                    # Safety가 없으면 끝에 추가
                    content = f"{content} Categories: {category} Safety: Safe"
                
                msg['content'] = content.strip()
    
    return data


def merge_datasets(output_file="final_training_dataset.jsonl"):
    """
    3개 데이터셋 병합 + Categories 자동 삽입
    - official_training_dataset_cleaned.jsonl (7,879개)
    - general_safe_dataset_cleaned.jsonl (500개)
    - augmented_safe_final_cleaned.jsonl (500개)
    """
    
    input_files = [
        "official_training_dataset_cleaned.jsonl",
        "general_safe_dataset_cleaned.jsonl",
        "augmented_safe_final_cleaned.jsonl"
    ]
    
    print("=" * 60)
    print("📦 Dataset Merger for Qwen3Guard Training")
    print("🔥 Auto-injecting Categories from metadata")
    print("=" * 60)
    
    total_count = 0
    category_stats = Counter()
    
    with open(output_file, 'w', encoding='utf-8') as fout:
        for input_file in input_files:
            if not Path(input_file).exists():
                print(f"⚠️  파일을 찾을 수 없습니다: {input_file}")
                continue
            
            file_count = 0
            print(f"\n📂 처리 중: {input_file}")
            
            with open(input_file, 'r', encoding='utf-8') as fin:
                for line in fin:
                    try:
                        data = json.loads(line.strip())
                        
                        # ✅ category 메타데이터를 content에 주입
                        data = inject_categories_to_content(data)
                        
                        # category 통계
                        if 'category' in data:
                            category_stats[data['category']] += 1
                        
                        # 출력
                        fout.write(json.dumps(data, ensure_ascii=False) + '\n')
                        file_count += 1
                        total_count += 1
                        
                    except Exception as e:
                        print(f"   ⚠️  오류 (줄 건너뜀): {e}")
                        continue
            
            print(f"   ✅ {file_count:,}개 추가")
    
    print("\n" + "=" * 60)
    print("✅ 병합 완료!")
    print("=" * 60)
    print(f"📊 총 샘플 수: {total_count:,}개")
    print(f"📁 출력 파일: {output_file}\n")
    
    if category_stats:
        print("📊 카테고리별 통계:")
        for cat in sorted(category_stats.keys()):
            print(f"   - {cat:30s}: {category_stats[cat]:5,}개")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    merge_datasets()
