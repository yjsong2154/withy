import httpx
from bs4 import BeautifulSoup
import logging
import wikipediaapi
import re
from typing import Optional

logger = logging.getLogger("DataPipeline.Crawler")

class BaseCrawler:
    async def fetch(self, keyword: str, media_type: str = "MOVIE") -> Optional[str]:
        raise NotImplementedError

class WikiCrawler(BaseCrawler):
    """
    Global Content (Netflix Originals, etc.) -> English Wikipedia
    """
    def __init__(self):
        # User-Agent is required by Wikipedia API
        self.wiki = wikipediaapi.Wikipedia(
            user_agent='S14P11A107-ServiceB/1.0 (ssafy@example.com)',
            language='en'
        )
        self.media_keywords = [
            'film', 'movie', 'tv series', 'television series', 'drama', 'show', 
            'episode', 'season', 'cast', 'plot', 'netflix', 'miniseries', 
            'sitcom', 'animated', 'documentary', 'streaming', 'premise', 'characters'
        ]

    def _is_relevant_page(self, page, media_type: str) -> bool:
        """
        Check if the page content is relevant to the requested media type.
        """
        if not page.exists():
            return False
        
        summary_lower = page.summary.lower()
        title_lower = page.title.lower()

        # 1. Disambiguation Check
        if "may refer to" in summary_lower and len(summary_lower) < 500:
            return False
            
        # 2. Keyword Relevance Check
        # If the page title simply matches a generic word (e.g., "Beef", "Dark"), 
        # ensure it contains media keywords.
        has_keyword = any(k in summary_lower for k in self.media_keywords)
        
        # If it looks like a generic page (short summary, no media keywords), reject it.
        # Exception: complex pages that might miss keywords (unlikely for Wikipedia intros).
        if not has_keyword:
            logger.warning(f"Page '{page.title}' lacks media keywords. Summary start: {summary_lower[:100]}...")
            return False
            
        return True

    async def fetch(self, keyword: str, media_type: str = "MOVIE") -> Optional[str]:
        logger.info(f"🌍 [Data Collection] WikiCrawler searching for: {keyword} (Type: {media_type})")
        
        page = self.wiki.page(keyword)

        # 1. Validation & Disambiguation Handling
        # If page is invalid or irrelevant, try suffixes.
        if not self._is_relevant_page(page, media_type):
            found_better = False
            # Prioritize suffixes based on media type, but try all reasonable ones
            suffixes = [" (TV series)", " (film)", " (season 1)", " (miniseries)"]
            
            for suffix in suffixes:
                candidate = self.wiki.page(keyword + suffix)
                if self._is_relevant_page(candidate, media_type):
                    page = candidate
                    logger.info(f"WikiCrawler: Redirected to {keyword + suffix}")
                    found_better = True
                    break
            
            if not found_better:
                # Double check original page: if it exists but failed relevance, maybe we should still use it 
                # if there is absolutely no other option? No, safer to return None so NamuCrawler can try.
                if page.exists():
                    logger.warning(f"WikiCrawler: '{keyword}' exists but seems irrelevant (e.g. food instead of show).")
                else:
                    logger.warning(f"WikiCrawler: Page not found for {keyword}")
                return None

        # 2. Content Extraction
        content = ""
        # Expanded sections and partial matching
        target_sections = ["Plot", "Premise", "Synopsis", "Episodes", "Story", "Setting"]
        
        for section in page.sections:
            # Case-insensitive partial match for section titles
            if any(t.lower() in section.title.lower() for t in target_sections):
                content += f"[{section.title}]\n{section.text}\n\n"
                # Recursively get subsections (important for Episodes)
                for sub in section.sections:
                    content += f"[{sub.title}]\n{sub.text}\n"

        # 3. Fallback: If no specific plot sections found, use Summary + Main Sections
        if not content.strip():
            logger.info(f"WikiCrawler: No 'Plot' sections. Summary len: {len(page.summary)}, Sections: {len(page.sections)}")
            content = f"[Summary]\n{page.summary}\n\n"
            
            exclude_sections = ["References", "External links", "See also", "Cast", "Production", "Reception"]
            for section in page.sections:
                if section.title not in exclude_sections:
                    content += f"[{section.title}]\n{section.text}\n\n"
                    if len(content) > 5000:
                        break

        # 4. Deep Fallback: Use full page text if extraction failed
        clean_content = content.strip()
        if len(clean_content) < 50:
            logger.warning(f"WikiCrawler: Section extraction failed. Trying full page text...")
            # Limit to first 5000 chars to avoid massive dumps
            clean_content = page.text[:5000] if page.text else ""

        if len(clean_content) < 50:
            logger.warning(f"WikiCrawler: Content too short ({len(clean_content)} chars). Treating as failure.")
            return None

        return clean_content

class NamuCrawler(BaseCrawler):
    """
    Local Content (Korean Dramas) -> Namuwiki
    Target: '작중 행적' of main characters or specific plot sections.
    """
    def __init__(self):
        self.base_url = "https://namu.wiki/w"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

    async def _fetch_raw(self, keyword: str, client: httpx.AsyncClient) -> Optional[str]:
        try:
            url = f"{self.base_url}/{keyword}"
            resp = await client.get(url, headers=self.headers, follow_redirects=True)
            
            if resp.status_code != 200:
                logger.warning(f"NamuCrawler: Failed to access page {url} (Status: {resp.status_code})")
                return None

            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Simple content extraction
            text_content = ""
            for tag in soup.find_all(['h2', 'h3', 'h4', 'p', 'li']):
                text = tag.get_text().strip()
                if text:
                    text_content += text + "\n"
            
            return text_content
        except Exception as e:
            logger.error(f"NamuCrawler Raw Fetch Error: {e}")
            return None

    async def fetch(self, keyword: str, media_type: str = "MOVIE") -> Optional[str]:
        logger.info(f"🌲 [Data Collection] NamuCrawler searching for: {keyword}")
        
        async with httpx.AsyncClient() as client:
            # 1. Try original keyword
            content = await self._fetch_raw(keyword, client)
            if content:
                logger.info(f"✅ [Data Collection] NamuCrawler: Hit '{keyword}' (Length: {len(content)})")
            
            # Heuristic checks
            is_ambiguous = False
            if content:
                if len(content) < 500: 
                     is_ambiguous = True
                if "동음이의어" in content[:300]: 
                     is_ambiguous = True
                if "문서는 동음이의어 문서입니다" in content:
                    is_ambiguous = True

            if not content or is_ambiguous:
                logger.info(f"NamuCrawler: '{keyword}' seems ambiguous or missing. Retrying with suffixes...")
                
                suffixes = [" (드라마)", " (영화)", " (한국 드라마)", " (미국 드라마)", " (애니메이션)", " (2020년 영화)", " (2023년 영화)"]
                
                for suffix in suffixes:
                    new_keyword = keyword + suffix
                    new_content = await self._fetch_raw(new_keyword, client)
                    
                    if new_content and len(new_content) > 500:
                        logger.info(f"NamuCrawler: Found better match at '{new_keyword}'")
                        return new_content[:15000]

            if content and len(content) >= 500:
                return content[:15000]
            
            return None

class ContentDispatcher:
    def __init__(self):
        self.wiki = WikiCrawler()
        self.namu = NamuCrawler()

    async def get_raw_text(self, title: str, eng_title: str = None, media_type: str = "MOVIE") -> tuple[str, str]:
        """
        Returns (raw_text, source_used)
        """
        # Logic: 
        # If AUTO/Default, try Wiki (Global) first if eng_title is present.
        # If that fails or if it's likely Korean, try Namu.
        
        raw_text = None
        
        # 1. Try English Wiki if English title exists (High quality for Originals)
        if eng_title:
            raw_text = await self.wiki.fetch(eng_title, media_type)
            if raw_text:
                return raw_text, "WIKI_EN"

        # 2. Try NamuWiki (Korean Database)
        # Use Korean title (title field)
        raw_text = await self.namu.fetch(title, media_type)
        if raw_text:
            return raw_text, "NAMUWIKI"
            
        return "", "FAILED"
