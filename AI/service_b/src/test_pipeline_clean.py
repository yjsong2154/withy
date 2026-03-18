import asyncio
import os
import sys

# Add src to python path to allow imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_pipeline.crawler import ContentDispatcher
from data_pipeline.refiner import Refiner
from data_pipeline.db_loader import DBLoader
from main import RefineRequest

async def test_pipeline_verbose():
    print("🧪 [Test Start] Data Pipeline Verification (Verbose Mode)")
    print("=======================================================")

    dispatcher = ContentDispatcher()
    refiner = Refiner()
    db_loader = DBLoader() # DB 저장 활성화

    test_cases = [
        # 1. US / Global Hit (TV)
        RefineRequest(content_id=101, tmdb_id=66732, title="기묘한 이야기", eng_title="Stranger Things", media_type="TV"),
        # 2. US / Miniseries (TV)
        RefineRequest(content_id=102, tmdb_id=87739, title="퀸스 갬빗", eng_title="The Queen's Gambit", media_type="TV"),
        # 3. US / Crime (TV - Slightly Minor/Cult)
        RefineRequest(content_id=103, tmdb_id=67744, title="마인드헌터", eng_title="Mindhunter", media_type="TV"),
        # 4. US / Comedy-Drama (TV)
        RefineRequest(content_id=104, tmdb_id=119051, title="성난 사람들", eng_title="Beef", media_type="TV"),
        # 5. US / Sci-Fi Anthology (TV)
        RefineRequest(content_id=105, tmdb_id=86831, title="러브, 데스 + 로봇", eng_title="Love, Death & Robots", media_type="TV"),
        # 6. US / Movie (Action)
        RefineRequest(content_id=106, tmdb_id=545611, title="익스트랙션", eng_title="Extraction", media_type="MOVIE"),
        # 7. US / Movie (Mystery)
        RefineRequest(content_id=107, tmdb_id=661374, title="글래스 어니언", eng_title="Glass Onion: A Knives Out Mystery", media_type="MOVIE"),
        # 8. UK / Sci-Fi (Anthology) - Global
        RefineRequest(content_id=108, tmdb_id=42009, title="블랙 미러", eng_title="Black Mirror", media_type="TV"),
        # 9. KR / Creature (TV) - Global Netflix Original
        RefineRequest(content_id=109, tmdb_id=96648, title="스위트홈", eng_title="Sweet Home", media_type="TV"),
        # 10. DE / Sci-Fi (TV) - Minor/Niche but high quality
        RefineRequest(content_id=110, tmdb_id=70523, title="다크", eng_title="Dark", media_type="TV"),
    ]

    for req in test_cases:
        print(f"\n🎬 Processing: {req.title} ({req.eng_title})")
        print("-" * 30)

        # 1. Crawl
        print(f"   Searching sources...")
        raw_text, source = await dispatcher.get_raw_text(req.title, req.eng_title, req.media_type)
        
        if not raw_text:
            print(f"   ❌ Failed to find data.")
            continue
            
        print(f"   ✅ Source Found: {source}")
        print(f"   📄 Raw Text Length: {len(raw_text)} chars")
        
        # 2. Refine (GMS)
        print(f"   🤖 Sending to GMS (Refiner)...")
        refined_text = await refiner.refine(raw_text, source_type=source)
        
        print("\n" + "="*20 + " [GMS REFINED RESULT] " + "="*20)
        print(refined_text)
        print("="*60 + "\n")

        # 3. DB Save
        db_loader.save_context(req.content_id, refined_text, source)
        print(f"   💾 Saved to DB (Content ID: {req.content_id})")

    print("\n✅ Verification Finished.")

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(test_pipeline_verbose())
