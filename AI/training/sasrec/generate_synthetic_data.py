"""
합성 데이터 생성기 (Synthetic Data Generator)
실제 프로젝트의 영화/장르 데이터를 기반으로 페르소나별 시청 기록을 생성합니다.
"""
import json
import random
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path

# ==========================================
# 1. 실제 프로젝트 데이터 로드 (Modified)
# ==========================================
def load_project_data():
    """실제 프로젝트의 movies.json 로드"""
    # 루트에서 실행 시 data/movies.json 참조
    data_dir = Path(__file__).parent / "data"
    
    # 영화 데이터 로드
    movie_path = data_dir / "movies.json"
    if not movie_path.exists():
        # 혹시 data/data 중복 경로 이슈 대응
        movie_path = data_dir / "data" / "movies.json"
        
    if not movie_path.exists():
        raise FileNotFoundError(f"movies.json not found at {data_dir}")

    with open(movie_path, "r", encoding="utf-8") as f:
        movies_data = json.load(f)
    
    genre_name_to_id = {} 

    # 영화 데이터 정리
    movies = {}
    for movie_id_str, movie_info in movies_data.items():
        movie_id = int(movie_id_str)
        movies[movie_id] = {
            "title": movie_info["title"],
            "genres": movie_info["genres"],
            "genre_ids": movie_info["genre_ids"]
        }
    
    return movies, genre_name_to_id

# 프로젝트 데이터 로드 (전역 로드 방지 - 함수 내부에서 호출하도록 변경하거나 여기서 호출)
# 여기서는 prepare_data.py에서 import할 때 실행되므로, try-except로 감싸거나
# 필요한 시점에 로드하도록 하는게 좋지만, 기존 구조 유지.
try:
    MOVIES, GENRE_NAME_TO_ID = load_project_data()
    
    # 장르명 -> ID 매핑 (자동 생성)
    GENRE_TO_MOVIES = {}
    for movie_id, movie_data in MOVIES.items():
        for genre_name in movie_data["genres"]:
            if genre_name not in GENRE_TO_MOVIES:
                GENRE_TO_MOVIES[genre_name] = []
            GENRE_TO_MOVIES[genre_name].append(movie_id)
except Exception as e:
    print(f"init error in generate_synthetic_data: {e}")
    MOVIES = {}
    GENRE_TO_MOVIES = {}

# ==========================================
# 2. 페르소나 정의 (실제 장르 기반 - Korean)
# ==========================================
PERSONAS = [
    {
        "name": "Action_Lover",
        "description": "액션 영화 매니아",
        "primary_genre": "액션",
        "secondary_genre": "스릴러",
        "noise_genre": "코미디",
        "watch_count": (15, 25)
    },
    {
        "name": "Romance_Fan",
        "description": "로맨스 애호가",
        "primary_genre": "로맨스",
        "secondary_genre": "드라마",
        "noise_genre": "코미디",
        "watch_count": (12, 20)
    },
    {
        "name": "Animation_Family",
        "description": "가족 시청자 (애니메이션)",
        "primary_genre": "애니메이션",
        "secondary_genre": "가족",
        "noise_genre": "판타지",
        "watch_count": (15, 25)
    },
    {
        "name": "Horror_Enthusiast",
        "description": "공포 영화 매니아",
        "primary_genre": "공포",
        "secondary_genre": "스릴러",
        "noise_genre": "미스터리",
        "watch_count": (10, 18)
    },
    {
        "name": "Drama_Indie",
        "description": "드라마/인디 애호가",
        "primary_genre": "드라마",
        "secondary_genre": "로맨스", # Indie 대체
        "noise_genre": "다큐멘터리", # Foreign 대체
        "watch_count": (12, 20)
    },
    {
        "name": "Mixed_Taste",
        "description": "잡식성 시청자",
        "primary_genre": "드라마",
        "secondary_genre": "코미디",
        "noise_genre": None,  # 모든 장르
        "watch_count": (20, 30)
    }
]

# ==========================================
# 3. 시청 기록 생성 함수
# ==========================================
def generate_user_history(persona, user_id, start_date):
    """
    하나의 페르소나를 기반으로 유저의 시청 기록을 생성합니다.
    """
    watch_count = random.randint(*persona['watch_count'])
    
    # 장르별 비율 (primary 70%, secondary 20%, noise 10%)
    primary_count = int(watch_count * 0.7)
    secondary_count = int(watch_count * 0.2)
    noise_count = watch_count - primary_count - secondary_count
    
    movie_sequence = []
    
    # Primary 장르 영화 선택
    primary_movies = GENRE_TO_MOVIES.get(persona['primary_genre'], [])
    if primary_movies:
        movie_sequence.extend(random.choices(primary_movies, k=min(primary_count, len(primary_movies) * 3)))
    
    # Secondary 장르 영화 선택
    secondary_movies = GENRE_TO_MOVIES.get(persona['secondary_genre'], [])
    if secondary_movies:
        movie_sequence.extend(random.choices(secondary_movies, k=min(secondary_count, len(secondary_movies) * 2)))
    
    # Noise 장르 영화 선택
    if persona['noise_genre'] and noise_count > 0:
        noise_movies = GENRE_TO_MOVIES.get(persona['noise_genre'], [])
        if noise_movies:
            movie_sequence.extend(random.choices(noise_movies, k=min(noise_count, len(noise_movies))))
    elif persona['noise_genre'] is None and noise_count > 0:
        # 잡식성: 모든 영화에서 랜덤 선택
        all_movies = list(MOVIES.keys())
        movie_sequence.extend(random.choices(all_movies, k=noise_count))
    
    random.shuffle(movie_sequence)
    
    # 타임스탬프 생성 (1~7일 간격으로 시청)
    interactions = []
    current_time = start_date
    
    for movie_id in movie_sequence:
        if movie_id not in MOVIES:
            continue
        
        movie_data = MOVIES[movie_id]
        interactions.append({
            "movie_id": movie_id,
            "title": movie_data["title"],
            "genres": movie_data["genres"],
            "genre_ids": movie_data["genre_ids"],
            "timestamp": int(current_time.timestamp())
        })
        current_time += timedelta(days=random.randint(1, 7), hours=random.randint(0, 23))
    
    return {
        "user_id": user_id,
        "persona": persona['name'],
        "description": persona['description'],
        "interactions": interactions
    }

# ==========================================
# 4. 전체 데이터셋 생성
# ==========================================
def generate_dataset(num_users=500, output_file=None):
    """
    여러 유저의 데이터를 생성하여 JSON 파일로 저장
    """
    print(f"🔄 {num_users}명의 유저 데이터 생성 중...")
    print(f"📚 로드된 영화 수: {len(MOVIES)}")
    print(f"📂 로드된 장르 수: {len(GENRE_NAME_TO_ID)}")
    
    if not MOVIES:
        print("❌ 영화 데이터가 로드되지 않았습니다.")
        return []

    dataset = []
    start_date = datetime.now() - timedelta(days=365)  # 1년 전부터 시작
    
    user_id = 1
    persona_distribution = []
    for _ in range(num_users):
        persona = random.choice(PERSONAS)
        persona_distribution.append(persona['name'])
        user_data = generate_user_history(persona, user_id, start_date)
        dataset.append(user_data)
        user_id += 1
    
    # JSON 저장
    if output_file is None:
        output_path = Path(__file__).parent / "data" / "synthetic_users.json"
    else:
        output_path = Path(output_file)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(dataset, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 생성 완료: {output_file}")
    
    return dataset

# ==========================================
# 5. 메인 실행
# ==========================================
if __name__ == "__main__":
    generate_dataset(num_users=500)
