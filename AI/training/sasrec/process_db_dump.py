import json
import pandas as pd
import os

# Define file paths
DATA_DIR = r"c:\Users\SSAFY\Desktop\Project\S14P11A107\training\sasrec\data"
CONTENTS_PATH = os.path.join(DATA_DIR, "contents_202602021234.json")
GENRES_PATH = os.path.join(DATA_DIR, "genres_202602021239.csv")
CONTENT_GENRES_PATH = os.path.join(DATA_DIR, "content_genres_202602021405.csv")
OUTPUT_PATH = os.path.join(DATA_DIR, "movies.json")

def process_data():
    print("Loading data...")
    
    # 1. Load Contents (Movies)
    with open(CONTENTS_PATH, 'r', encoding='utf-8') as f:
        contents_data = json.load(f)
        # Handle 'contents' key if present, otherwise assume list
        if isinstance(contents_data, dict) and 'contents' in contents_data:
            movies_list = contents_data['contents']
        else:
            movies_list = contents_data
            
    print(f"Loaded {len(movies_list)} movies from contents file.")
    
    # 2. Load Genres
    genres_df = pd.read_csv(GENRES_PATH)
    # Map genre_id (from 'id' column) to genre_name (from 'name' column)
    # Remove any potential whitespace from column names
    genres_df.columns = genres_df.columns.str.strip()
    genre_map = dict(zip(genres_df['id'], genres_df['name']))
    print(f"Loaded {len(genre_map)} genre definitions.")
    
    # 3. Load Content-Genre Mapping
    content_genres_df = pd.read_csv(CONTENT_GENRES_PATH)
    content_genres_df.columns = content_genres_df.columns.str.strip()
    
    # Group by content_id to get list of genre_ids
    content_genre_map = content_genres_df.groupby('content_id')['genre_id'].apply(list).to_dict()
    print(f"Loaded genre mappings for {len(content_genre_map)} contents.")
    
    # 4. Merge and Format
    final_movies_json = {}
    
    for movie in movies_list:
        mid = str(movie.get('id')) # SASRec expects string IDs in JSON keys usually
        title = movie.get('title')
        
        # Get genre IDs for this movie
        g_ids = content_genre_map.get(movie['id'], [])
        
        # Map IDs to Names
        g_names = [genre_map.get(gid, "Unknown") for gid in g_ids]
        
        # Filter out Unknown if necessary, but keep for now to see issues
        
        final_movies_json[mid] = {
            "title": title,
            "genres": g_names,
            "genre_ids": g_ids
        }
        
    # 5. Save to movies.json
    with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(final_movies_json, f, ensure_ascii=False, indent=4)
        
    print(f"Successfully saved processed data to {OUTPUT_PATH}")
    print(f"Total processed movies: {len(final_movies_json)}")
    
    # Validation: Print first 3 items
    print("\nSample Output:")
    keys = list(final_movies_json.keys())[:3]
    for k in keys:
        print(f"ID: {k}, Data: {final_movies_json[k]}")

if __name__ == "__main__":
    try:
        process_data()
    except Exception as e:
        print(f"Error processing data: {e}")
