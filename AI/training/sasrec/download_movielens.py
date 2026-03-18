"""
MovieLens 데이터셋 다운로드 및 매핑 스크립트
1. ml-latest-small.zip 다운로드 및 압축 해제
2. 우리 프로젝트의 movies.json과 제목 기반 매칭
3. 매칭된 영화들의 실제 시청 패턴 추출하여 학습 데이터로 변환 가능성 확인
"""
import os
import io
import json
import zipfile
import requests
import pandas as pd
import numpy as np
import re
from pathlib import Path

# 설정
# 설정
MOVIELENS_URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"
# 현재 파일(download_movielens.py)이 있는 위치의 data 폴더 사용
current_dir = Path(__file__).parent
DATA_DIR = current_dir / "data"
SASREC_DATA_DIR = current_dir / "data"

def download_and_extract_movielens():
    """MovieLens 데이터셋 다운로드 및 압축 해제"""
    print(f"📥 다운로드 시작: {MOVIELENS_URL}")
    r = requests.get(MOVIELENS_URL)
    if r.status_code != 200:
        print(f"❌ 다운로드 실패: Status Code {r.status_code}")
        return None
    
    print("📦 압축 해제 중...")
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        z.extractall(DATA_DIR)
    
    ml_dir = DATA_DIR / "ml-latest-small"
    print(f"✅ 완료! 위치: {ml_dir}")
    return ml_dir

def normalize_title(title):
    """제목 정규화 (소문자, 연도 제거, 특수문자 제거)"""
    # 괄호 안의 연도 제거, 예: "Toy Story (1995)" -> "Toy Story"
    title = re.sub(r'\s*\(\d{4}\)', '', title)
    title = re.sub(r'[^\w\s]', '', title) # 특수문자 제거
    return title.lower().strip()

def load_project_movies():
    """우리 프로젝트의 movies.json 로드"""
    with open(SASREC_DATA_DIR / "movies.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    
    movies = []
    for mid, info in data.items():
        movies.append({
            "id": int(mid),
            "title": info["title"],
            "norm_title": normalize_title(info["title"])
        })
    return pd.DataFrame(movies)

def map_datasets(ml_dir, project_movies):
    """MovieLens와 프로젝트 영화 매핑"""
    # MovieLens 영화 로드
    ml_movies = pd.read_csv(ml_dir / "movies.csv")
    ml_movies["norm_title"] = ml_movies["title"].apply(normalize_title)
    
    print(f"\n🧩 매핑 시작 (Project: {len(project_movies)}개 vs MovieLens: {len(ml_movies)}개)")
    
    # 제목 기준으로 병합 (Inner Join)
    merged = pd.merge(project_movies, ml_movies, on="norm_title", how="inner", suffixes=("_proj", "_ml"))
    
    print(f"✅ 매핑 성공: {len(merged)}개 영화")
    
    # 매핑되지 않은 영화 확인
    matched_ids = merged["id"].unique()
    unmatched = project_movies[~project_movies["id"].isin(matched_ids)]
    
    if not unmatched.empty:
        print(f"⚠️ 매칭되지 않은 영화 ({len(unmatched)}개):")
        print(unmatched["title"].head(10).tolist())
    
    # 매핑 테이블 생성 (Project ID -> MovieLens ID)
    mapping = dict(zip(merged["id"], merged["movieId"]))
    return mapping, merged

def analyze_ratings(ml_dir, mapping):
    """매핑된 영화들에 대한 평점 데이터 분석"""
    ratings = pd.read_csv(ml_dir / "ratings.csv")
    
    # 매핑된 MovieLens ID만 필터링
    valid_ml_ids = list(mapping.values())
    filtered_ratings = ratings[ratings["movieId"].isin(valid_ml_ids)]
    
    print(f"\n📊 시청 데이터 분석:")
    print(f"   - 원본 평점 수: {len(ratings)}")
    print(f"   - 매칭된 영화 관련 평점 수: {len(filtered_ratings)}")
    print(f"   - 관련 유저 수: {filtered_ratings['userId'].nunique()}")
    
    return filtered_ratings

if __name__ == "__main__":
    # 1. 다운로드
    ml_dir = download_and_extract_movielens()
    if ml_dir:
        # 2. 데이터 로드
        project_movies = load_project_movies()
        
        # 3. 매핑
        mapping, merged_df = map_datasets(ml_dir, project_movies)
        
        # 4. 분석
        if mapping:
            filtered_ratings = analyze_ratings(ml_dir, mapping)
            
            # 매핑 정보 저장
            output_map_path = DATA_DIR / "movielens_mapping.json"
            with open(output_map_path, "w") as f:
                # int64는 json 직렬화 안되므로 int로 변환
                json_mapping = {int(k): int(v) for k, v in mapping.items()}
                json.dump(json_mapping, f, indent=2)
            print(f"\n💾 매핑 정보 저장 완료: {output_map_path}")
