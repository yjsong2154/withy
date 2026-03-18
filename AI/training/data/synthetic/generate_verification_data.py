import sys
import os
import json
import time
import random
from typing import List

# Setup paths
current_dir = os.path.dirname(os.path.abspath(__file__))
qwen_scripts_dir = os.path.join(current_dir, 'qwen', 'scripts')
sys.path.append(qwen_scripts_dir)

from gms_client import GMSClient
from generator import QwenScenarioGenerator

# Target: 100+ movies to prompt generation (each generates 3 messages -> 300+ messages)
# To reach 1k+ messages, we need about 334 movie contexts.
# We will use improved prompting or just a larger list. 
# For now, let's start with a solid list of diverse movies.

MOVIES = [
    # Top Korean Movies
    "기생충 (Parasite)", "오징어 게임 (Squid Game)", "부산행 (Train to Busan)", "범죄도시 (The Outlaws)", 
    "범죄도시 2 (The Roundup)", "범죄도시 3 (The Roundup: No Way Out)", "서울의 봄 (12.12: The Day)", 
    "파묘 (Exhuma)", "명량 (The Admiral: Roaring Currents)", "극한직업 (Extreme Job)", 
    "신과함께-죄와 벌 (Along with the Gods: The Two Worlds)", "국제시장 (Ode to My Father)", 
    "베테랑 (Veteran)", "도둑들 (The Thieves)", "7번방의 선물 (Miracle in Cell No. 7)", 
    "암살 (Assassination)", "광해, 왕이 된 남자 (Masquerade)", "택시운전사 (A Taxi Driver)", 
    "태극기 휘날리며 (Taegukgi: The Brotherhood of War)", "변호인 (The Attorney)", 
    "해운대 (Haeundae)", "괴물 (The Host)", "왕의 남자 (King and the Clown)", 
    "신과함께-인과 연 (Along with the Gods: The Last 49 Days)", "더 킹 (The King)", 
    "공조 (Confidential Assignment)", "독전 (Believer)", "아가씨 (The Handmaiden)", 
    "올드보이 (Oldboy)", "아저씨 (The Man from Nowhere)", "추격자 (The Chaser)", 
    "곡성 (The Wailing)", "내부자들 (Inside Men)", "관상 (The Face Reader)", 
    "이태원 클라쓰 (Itaewon Class)", "더 글로리 (The Glory)", "무빙 (Moving)", 
    "킹덤 (Kingdom)", "스위트홈 (Sweet Home)", "D.P.", "지옥 (Hellbound)",
    
    # Global Blockbusters (Action/Sci-Fi)
    "Avatar", "Avatar: The Way of Water", "Avengers: Endgame", "Avengers: Infinity War", 
    "Spider-Man: No Way Home", "Titanic", "Star Wars: The Force Awakens", 
    "Jurassic World", "The Lion King", "The Avengers", "Furious 7", "Top Gun: Maverick", 
    "Frozen II", "Avengers: Age of Ultron", "Black Panther", "Harry Potter and the Deathly Hallows: Part 2",
    "Star Wars: The Last Jedi", "Jurassic World: Fallen Kingdom", "Frozen", "Beauty and the Beast",
    "Incredibles 2", "The Fate of the Furious", "Iron Man 3", "Minions", "Captain America: Civil War", 
    "Aquaman", "The Lord of the Rings: The Return of the King", "Spider-Man: Far From Home", 
    "Captain Marvel", "Transformers: Dark of the Moon", "Skyfall", "Transformers: Age of Extinction", 
    "The Dark Knight Rises", "Joker", "Star Wars: The Rise of Skywalker", "Toy Story 4", 
    "Toy Story 3", "Pirates of the Caribbean: Dead Man's Chest", "The Lion King (1994)", 
    "Rogue One: A Star Wars Story", "Aladdin", "Pirates of the Caribbean: On Stranger Tides", 
    "Despicable Me 3", "Jurassic Park", "Finding Dory", "Star Wars: Episode I - The Phantom Menace", 
    "Alice in Wonderland", "Zootopia", "The Hobbit: An Unexpected Journey", 
    "The Dark Knight", "Harry Potter and the Sorcerer's Stone", "Despicable Me 2", 
    "The Jungle Book", "Jumanji: Welcome to the Jungle", "Harry Potter and the Deathly Hallows: Part 1", 
    "The Hobbit: The Battle of the Five Armies", "The Hobbit: The Desolation of Smaug", 
    "Bohemian Rhapsody", "The Secret Life of Pets", "Harry Potter and the Order of the Phoenix", 
    "Harry Potter and the Half-Blood Prince", "The Lord of the Rings: The Two Towers", 
    "The Lord of the Rings: The Fellowship of the Ring",
    
    # Dramas & Classics
    "The Shawshank Redemption", "The Godfather", "Pulp Fiction", "Forrest Gump", "Inception", 
    "Fight Club", "The Matrix", "Goodfellas", "Se7en", "Interstellar", "Whiplash", 
    "The Prestige", "The Departed", "Gladiator", "Memento", "Apocalypse Now", "Alien",
    "Psycho", "The Shining", "Casablanca", "Citizen Kane", "Vertigo", "Rear Window",
    
    # Recent Hits
    "Oppenheimer", "Barbie", "Dune: Part One", "Dune: Part Two", "Wonka", 
    "Mission: Impossible - Dead Reckoning Part One", "Guardians of the Galaxy Vol. 3", 
    "Spider-Man: Across the Spider-Verse", "The Super Mario Bros. Movie", "Elemental",
    "John Wick: Chapter 4", "The Hunger Games: The Ballad of Songbirds & Snakes"
]

OUTPUT_FILE = os.path.join(current_dir, 'verification_data.jsonl')

def generate_data():
    # 1. Setup
    try:
        client = GMSClient(model_name="gpt-5.2")
        generator = QwenScenarioGenerator(client)
    except Exception as e:
        print(f"Failed to initialize client: {e}")
        return

    print(f"Target Movies: {len(MOVIES)}")
    print(f"Output File: {OUTPUT_FILE}")
    
    success_count = 0
    total_messages = 0
    
    # Check if file exists to rewrite or append? Let's overwrite for clean start
    # but maybe we want to keep existing? logic: overwrite if new run.
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        pass # Create/Clear file

    for idx, movie in enumerate(MOVIES):
        print(f"[{idx+1}/{len(MOVIES)}] Generating for: {movie} ... ", end="", flush=True)
        
        try:
            # Generate batch
            data = generator.create_batch(movie)
            
            if data and "messages" in data:
                # Add metadata
                data["movie_context"] = movie
                data["generated_at"] = time.time()
                
                # Append to JSONL
                with open(OUTPUT_FILE, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(data, ensure_ascii=False) + "\n")
                
                msg_count = len(data["messages"])
                success_count += 1
                total_messages += msg_count
                print(f"Success ({msg_count} msgs)")
            else:
                print("Failed (No data)")
                
        except Exception as e:
            print(f"Error: {e}")
            
        # Rate limit protection (optional)
        time.sleep(0.5)

    print("\n" + "="*50)
    print(f"Generation Complete.")
    print(f"Total Sets: {success_count}/{len(MOVIES)}")
    print(f"Total Messages: {total_messages}")
    print(f"Saved to: {OUTPUT_FILE}")

if __name__ == "__main__":
    generate_data()
