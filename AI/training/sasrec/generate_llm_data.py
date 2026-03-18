import os
import json
import time
import random
import argparse
from typing import List, Dict
from openai import OpenAI
from tqdm import tqdm
from dotenv import load_dotenv

# Load env variables
load_dotenv()

# Configuration for GMS (SSAFY OpenAI Gateway)
GMS_BASE_URL = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"
MODEL_NAME = "gpt-4o-mini" 

class MovieDatabase:
    def __init__(self):
        self.title_to_id = {}
        self.id_to_meta = {} # id -> {title: str, genres: List[str], genre_ids: List[int]}
        self.next_id = 1
        self.genre_map = {} # genre_name -> genre_id
        self.next_genre_id = 1

    def get_or_create_movie(self, title: str, genres: List[str]) -> int:
        title_key = title.lower().strip()
        
        # Resolve Genres
        genre_ids = []
        for g in genres:
            g_key = g.lower().strip()
            if g_key not in self.genre_map:
                self.genre_map[g_key] = self.next_genre_id
                self.next_genre_id += 1
            genre_ids.append(self.genre_map[g_key])

        # Resolve Movie
        if title_key not in self.title_to_id:
            mid = self.next_id
            self.title_to_id[title_key] = mid
            self.id_to_meta[mid] = {
                "title": title,
                "genres": genres,
                "genre_ids": genre_ids
            }
            self.next_id += 1
            return mid
        else:
            # Check if existing movie needs genre update (simple merge)
            mid = self.title_to_id[title_key]
            # (Optional: Update logic could go here)
            return mid

    def save(self, output_dir):
        with open(os.path.join(output_dir, "movies.json"), "w", encoding="utf-8") as f:
            json.dump(self.id_to_meta, f, ensure_ascii=False, indent=2)
        
        with open(os.path.join(output_dir, "genres.json"), "w", encoding="utf-8") as f:
            inv_map = {v: k for k, v in self.genre_map.items()}
            json.dump(inv_map, f, ensure_ascii=False, indent=2)

class SyntheticDataGenerator:
    def __init__(self, api_key):
        self.client = OpenAI(api_key=api_key, base_url=GMS_BASE_URL)
        self.movies_db = MovieDatabase()
        self.interactions = []
        
        self.personas = {
            "Horror_Fan": "A dedicated fan of horror, thriller, and suspense movies. You love the adrenaline rush.",
            "Romance_Lover": "You enjoy romantic comedies, dramas, and heartfelt stories about love.",
            "SciFi_Geek": "You are obsessed with science fiction, space opera, and futuristic technology.",
            "Action_Junkie": "You love high-octane action, explosions, martial arts, and superhero movies.",
            "Indie_Buff": "You prefer artistic, independent, and foreign films over mainstream blockbusters.",
            "Crime_Mystery_Fan": "You like detective stories, noir, and complex crime dramas.",
            "Animation_Kid": "You love animated movies, Disney/Pixar, and family-friendly adventures."
        }

    def generate_user_sequence(self, user_id, persona_key, count=15):
        persona_desc = self.personas[persona_key]
        
        prompt = f"""
        You are simulating a user with this persona: '{persona_desc}'.
        
        Generate a chronological list of {count} movies that this user would have theoretically watched recently.
        
        Constraints:
        1. Mostly stick to your persona preferences.
        2. Occasionally (1-2 times) include a 'guilty pleasure' or completely random genre movie to simulate realistic variance.
        3. Output ONLY valid JSON in the following format:
        
        [
            {{"title": "Movie Title 1", "genres": ["Genre1", "Genre2"]}},
            {{"title": "Movie Title 2", "genres": ["Genre1"]}}
        ]
        
        Do not include markdown formatting or explanations. Just the JSON array.
        """

        try:
            response = self.client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": "You are a helpful data simulation assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8
            )
            
            content = response.choices[0].message.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
                
            data = json.loads(content)
            
            user_seq = []
            start_ts = int(time.time()) - (count * 86400 * 2) # Start from X days ago
            
            for item in data:
                title = item.get("title")
                genres = item.get("genres", [])
                
                mid = self.movies_db.get_or_create_movie(title, genres)
                
                # Increment timestamp
                start_ts += random.randint(3600, 172800) 
                
                user_seq.append({
                    "movie_id": mid,
                    "timestamp": start_ts,
                    "raw_genres": genres
                })
                
            self.interactions.append({
                "user_id": user_id,
                "persona": persona_key,
                "interactions": user_seq
            })
            
            return True

        except Exception as e:
            # Simple retry or skip
            print(f"Error generating for user {user_id}: {e}")
            return False

    def save(self, output_dir):
        with open(os.path.join(output_dir, "interactions.json"), "w", encoding="utf-8") as f:
            json.dump(self.interactions, f, ensure_ascii=False, indent=2)
        self.movies_db.save(output_dir)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--users", type=int, default=10, help="Number of users to generate")
    parser.add_argument("--output_dir", type=str, default="data", help="Output directory")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    api_key = os.getenv("GMS_KEY")
    if not api_key:
        print("Error: GMS_KEY environment variable not found.")
        return

    generator = SyntheticDataGenerator(api_key)
    
    print(f"🚀 Starting Data Generation for {args.users} users...")
    
    keys = list(generator.personas.keys())
    
    success_count = 0
    with tqdm(total=args.users) as pbar:
        for i in range(1, args.users + 1):
            persona = random.choice(keys)
            if generator.generate_user_sequence(i, persona):
                success_count += 1
            pbar.update(1)

    print(f"✅ Generation Complete. Success: {success_count}/{args.users}")
    generator.save(args.output_dir)
    print(f"📂 Data saved to {args.output_dir}/")

if __name__ == "__main__":
    main()
