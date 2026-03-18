"""
Unified Data Preparation Pipeline
1. Download MovieLens Data (Optional, skipped if module missing)
2. Generate Synthetic Data
3. Map & Merge Datasets
4. Apply Augmentation (Masking, Cropping)
5. Save Final Dataset for Training
"""
import os
import json
import torch
import random
import copy
import argparse
from tqdm import tqdm
import sys
from pathlib import Path

# 현재 스크립트 위치(training/sasrec)를 시스템 경로에 추가
current_dir = Path(__file__).parent
sys.path.append(str(current_dir))

# --------------------------------------------------------------------
# 🛡️ 안전장치: download_movielens 모듈이 없으면 건너뛰기
# --------------------------------------------------------------------
try:
    from download_movielens import download_and_extract_movielens, load_project_movies, map_datasets, analyze_ratings
    HAS_MOVIELENS_MODULE = True
except ImportError:
    print("⚠️ 'download_movielens' 모듈을 찾을 수 없습니다. MovieLens 데이터 병합을 건너뜁니다.")
    HAS_MOVIELENS_MODULE = False
# --------------------------------------------------------------------

from generate_synthetic_data import generate_dataset

# 설정
DATA_DIR = current_dir / "data"
FINAL_DATA_PATH = DATA_DIR / "final_train_data.pt"
PROJECT_MOVIES_PATH = DATA_DIR / "movies.json" # ID 확인용

def apply_augmentation(sequences, item_num, aug_ratio=0.5):
    """
    데이터 증강 (Augmentation)
    - 주어진 시퀀스 리스트를 원본 + 증강된 데이터로 확장
    """
    augmented_seqs = []
    print(f"✨ 증강 적용 중 (Ratio: {aug_ratio})...")
    
    for seq in tqdm(sequences, desc="Augmenting"):
        # 원본 유지
        augmented_seqs.append(seq)
        
        # 확률적으로 증강 적용
        if random.random() < aug_ratio:
            # 1. Cropping (과거 데이터만 남기기)
            if len(seq) > 3:
                cut_idx = random.randint(2, len(seq) - 1)
                crop_seq = seq[:cut_idx]
                augmented_seqs.append(crop_seq)
            
            # 2. Masking
            if len(seq) > 4:
                mask_idx = random.randint(1, len(seq) - 2)
                mask_seq = seq[:mask_idx] + seq[mask_idx+1:]
                augmented_seqs.append(mask_seq)
                
    return augmented_seqs

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--download_movielens', action='store_true', help='Download MovieLens dataset')
    parser.add_argument('--gen_synthetic', action='store_true', help='Generate synthetic data')
    parser.add_argument('--augment', action='store_true', help='Apply data augmentation')
    args = parser.parse_args()
    
    # 1. MovieLens 준비
    ml_dir = None
    if HAS_MOVIELENS_MODULE:
        if args.download_movielens or not (DATA_DIR / "ml-latest-small").exists():
            ml_dir = download_and_extract_movielens()
        else:
            ml_dir = DATA_DIR / "ml-latest-small"
        
    # 2. 합성 데이터 생성
    # (서버에 이미 있다면 로드, 없으면 새로 생성)
    if args.gen_synthetic or not (DATA_DIR / "synthetic_users.json").exists():
        print("🤖 합성 데이터 생성 시작...")
        # generate_synthetic_data 모듈이 같은 경로에 있어야 함
        try:
            synthetic_dataset = generate_dataset(num_users=500, output_file=str(DATA_DIR / "synthetic_users.json"))
            synthetic_sequences = []
            for u in synthetic_dataset:
                seq = [i['movie_id'] for i in u['interactions']]
                if len(seq) > 2:
                    synthetic_sequences.append(seq)
        except Exception as e:
            print(f"❌ 합성 데이터 생성 실패: {e}")
            return
    else:
        print("📂 기존 합성 데이터 로드...")
        with open(DATA_DIR / "synthetic_users.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
            synthetic_sequences = [[i['movie_id'] for i in u['interactions']] for u in data if len(u['interactions']) > 2]

    # 3. MovieLens 데이터 매핑 및 로드
    ml_sequences = []
    if HAS_MOVIELENS_MODULE and ml_dir:
        print("🔗 MovieLens 데이터 매핑 및 로드...")
        try:
            import pandas as pd
            project_movies = load_project_movies()
            mapping, _ = map_datasets(ml_dir, project_movies)
            
            if mapping:
                ratings = pd.read_csv(ml_dir / "ratings.csv")
                ml2proj = {int(v): int(k) for k, v in mapping.items()}
                ratings = ratings[ratings['movieId'].isin(ml2proj.keys())]
                
                grouped = ratings.sort_values('timestamp').groupby('userId')
                for user_id, group in grouped:
                    seq = [ml2proj[mid] for mid in group['movieId'].tolist()]
                    if len(seq) > 2:
                        ml_sequences.append(seq)
        except Exception as e:
            print(f"⚠️ MovieLens 처리 중 에러 발생 (건너뜀): {e}")
    
    print(f"📊 데이터 병합 결과:")
    print(f"   - 합성 데이터: {len(synthetic_sequences)} 시퀀스")
    print(f"   - MovieLens 데이터: {len(ml_sequences)} 시퀀스")
    
    all_sequences = synthetic_sequences + ml_sequences
    
    if not all_sequences:
        print("❌ Error: 학습할 데이터가 없습니다!")
        return

    # 4. Augmentation
    if args.augment:
        all_sequences = apply_augmentation(all_sequences, item_num=12000)
        print(f"   -> 증강 후 총 시퀀스: {len(all_sequences)}")
        
    # 5. 저장
    print(f"💾 최종 데이터 저장 중... {FINAL_DATA_PATH}")
    # 폴더 없으면 생성
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    torch.save(all_sequences, FINAL_DATA_PATH)
    print("✅ 모든 준비 완료!")

if __name__ == "__main__":
    main()
