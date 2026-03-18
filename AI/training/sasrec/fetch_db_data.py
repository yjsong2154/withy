import pymysql
import json
import os
from pathlib import Path

# ==========================================
# 0. DB 설정
# ==========================================
DB_CONFIG = {
    "host": "i14A107.p.ssafy.io",
    "port": 3306,
    "user": "root",
    "password": "withy1234",
    "db": "withy",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

# 저장 경로 (training/sasrec/data/movies.json)
OUTPUT_DIR = Path(__file__).parent / "data"
OUTPUT_FILE = OUTPUT_DIR / "real_movies.json" # 기존 파일 덮어쓰기 방지 (확인 후 변경)

def fetch_data():
    print(f"🔌 Connecting to DB ({DB_CONFIG['host']})...")
    
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # 1. 영화 데이터 조회
        # 테이블 구조를 모르므로 일단 가정해서 쿼리 작성
        # 실제 테이블명: movie (추정)
        # 필요한 컬럼: movie_id, title, genres (또는 genre_ids)
        
        print("🔍 Fetching movies...")
        # 영화 테이블 조회
        sql_movies = "SELECT * FROM movie" 
        cursor.execute(sql_movies)
        movies_rows = cursor.fetchall()
        
        print(f"   -> Found {len(movies_rows)} movies.")
        
        # 2. 장르 데이터 조회 (만약 별도 테이블이라면)
        # 보통 movie_genre 연결 테이블이 있거나, movie 테이블에 장르 컬럼이 있음.
        # 여기서는 movie 테이블에 장르 정보가 부족하면 genre 테이블도 조회해야 함.
        
        # 예시: genre 테이블이 있고, movie_genre로 연결된다고 가정
        # 일단 영화 테이블만으로 구성 시도
        
        movies_json = {}
        
        for row in movies_rows:
            # DB 컬럼명에 따라 수정 필요
            # 예: id, title, genre_ids (or genres string)
            
            # Case A: 컬럼명이 'id', 'title' 인 경우
            mid = row.get('id') or row.get('movie_id')
            title = row.get('title')
            
            # 장르 처리
            # DB에 장르가 'Action,Comedy' 문자열로 저장된 경우 vs 별도 테이블
            # 일단 빈 리스트로 초기화
            genres_list = [] 
            genre_ids_list = []
            
            # 만약 DB row에 장르 정보가 있다면 여기서 처리
            # if 'genre' in row: ...
            
            if mid:
                movies_json[str(mid)] = {
                    "title": title,
                    "genres": genres_list,     # ["Action", "Comedy"]
                    "genre_ids": genre_ids_list # [1, 5]
                }
        
        # 3. 장르 연결 (옵션: movie_genre 테이블이 있다면)
        # sql_genre_rel = "SELECT * FROM movie_genre"
        # cursor.execute(sql_genre_rel)
        # ...
        
        # 4. 저장
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(movies_json, f, indent=2, ensure_ascii=False)
            
        print(f"✅ Saved to {OUTPUT_FILE}")
        print("⚠️ 주의: DB 테이블 구조(컬럼명)에 맞춰 쿼리를 수정해야 합니다.")
        print("   현재 코드는 'movie' 테이블의 모든 컬럼을 조회하여 JSON으로 변환합니다.")
        
    except Exception as e:
        print(f"❌ DB Error: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    fetch_data()
