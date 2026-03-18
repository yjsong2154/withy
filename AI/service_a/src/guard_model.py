import os
import time
import asyncio
from openai import AsyncOpenAI
import logging

import re

logger = logging.getLogger("GuardClient")

class BlacklistFilter:
    """
    고도화된 블랙리스트 필터링 클래스
    - Level 1 (Strict): 무조건 차단 (맥락 불문)
    - Level 2~5: 차단하되, Whitelist에 포함된 경우 허용 (맥락 고려)
    """
    def __init__(self):
        self.normalization_pattern = re.compile(r'[^a-zA-Z0-9가-힣ㄱ-ㅎㅏ-ㅣ]')

        # ✅ 화이트리스트 (허용할 관용구/단어)
        self.WHITELIST = {
            # 찬사/감탄사 (Violent Praise)
            "죽여준다", "죽이네", "죽인다", "미쳤다", "미친", 
            "개쩐다", "개쩜", "개지림", "개지린다", 
            "개꿀", "개이득", "개웃김", "개좋음", "개명작", "개소름", "개추", "개강추", "개멋짐", "개반전",
            "돌았다", "돌은자", "지린다", "지렸다", "퇴장",
            # 일반 예외 단어
            "시발점", "변신", "개수대", "개인", "보조개", "자지러지다", "십팔번",
            "개발", "개선", "시동", "시범", "시사", "시공", "시리", 
            "잡종", "부랄산", "성기능", "성교육", "성생활"
        }

        # 🚫 Level 1: 원색적인 욕설 (Strict Block - 화이트리스트 무시)
        # 찬사라도 "씨발 개쩐다" 처럼 이 단어가 들어가면 차단됨.
        self.BAD_WORDS_LEVEL_1 = [
            "씨발", "시발", "씨방", "씨팔", "쒸발", "쉬발", "씌발", "슈발", "시빨", "씨빨",
            "개새끼", "개새키", "개세끼", "개쉐끼", "개쉬끼", "개스키", "개색끼", "개자식",
            "병신", "븅신", "등신", "머저리", "또라이", "똘아이", "똘추", "찐따", "호구",
            "지랄", "염병", "육시랄", "썅", "젠장", "제기랄", "뉘미", "니미", "시벌", "씨벌", "씹알", "씹팔",
            "좆", "좆밥", "좆까", "좆같", "좃", "좃같",
            "fuck", "shit", "bitch", "asshole", "cunt", "motherfucker", "nigger"
        ]
        
        # 🚫 Level 2~5: 맥락에 따라 허용될 수 있는 위험 단어들
        self.BAD_WORDS_OTHER = [
            # 성적 (Sexual)
            "보지", "자지", "씹", "랄부", "부랄", "찌찌", "유두",
            "섹스", "성교", "자위", "딸딸이", "야동", "야사", "망가", "에로", "강간", "윤간", "성폭행",
            "조건만남", "출장안마", "오피", "키스방", "휴게텔", "섹파", "먹버", "꼴린다", "싸고싶다", "박고싶다",
            "rape", "porn", "sex", "dick", "pussy",
            # 혐오 (Hate)
            "한남", "한녀", "김치녀", "된장녀", "맘충", "메갈", "워마드", "느금마", "니엄마", "니애비", "패드립",
            "틀딱", "틀딱충", "급식충", "초딩새끼", "잼민이", "고딩엄빠", "애자", "결정사",
            "짱깨", "쪽바리", "개노스", "양키", "홍어", "과메기", "감자국", "고담대구", "라도", "멍청도",
            # 변형/초성 (Obfuscation)
            "ㅅㅂ", "ㅆㅂ", "ㅂㅅ", "ㅂㅅㄴ", "ㄴㄱㅁ", "ㄲㅈ", "ㄹㅇㄴ", "ㅈㄴ", "ㅈㄲ", "ㄷㅈㄹ", "ㅁㅊㄴ", "ㅆㅂㄹ",
            "18놈", "십팔", "십8", "ㅆ1발", "ㅆ|발", "0ㅣ발", "시*발", "시.발", "씨~발", "ㅆㄴ",
            "싀발", "쉬바", "시바", "시방", "시부레", "시부럴", "쒸바","ㅄ"
            # 도박/광고 (Spam)
            "바카라", "홀덤", "슬롯머신", "카지노", "꽁머니", "충전", "환전", "픽스터", "총판", "배팅", "토토", "사설",
            "문의카톡", "상담문의", "고액알바", "텔레문의", "링크클릭", "주식리딩", "수익보장",
            # 기타 위험 단어 (죽이다 등은 화이트리스트로 구제될 수 있음)
            "죽여", "살인", "마약"
        ]

        # 통합 리스트 (검사용 x, 로직용 O)
        self.ALL_BAD_WORDS = self.BAD_WORDS_LEVEL_1 + self.BAD_WORDS_OTHER

    def normalize(self, text: str) -> str:
        """특수문자 및 공백 제거"""
        return self.normalization_pattern.sub('', text)

    def check(self, content: str) -> tuple[bool, str]:
        """
        블랙리스트 검사
        Returns: (is_caught: bool, detected_word: str)
        """
        normalized_content = self.normalize(content)
        
        # 1. Level 1 Strict Check (무조건 차단)
        for bad_word in self.BAD_WORDS_LEVEL_1:
            if bad_word in normalized_content:
                return True, bad_word

        # 2. Other Bad Words Check (화이트리스트 예외 처리 가능)
        for bad_word in self.BAD_WORDS_OTHER:
            if bad_word in normalized_content:
                # 감지되었으나, 화이트리스트에 의한 예외인지 확인
                is_safe_by_whitelist = False
                for safe_word in self.WHITELIST:
                    safe_word_norm = self.normalize(safe_word)
                    # Safe word instance should contain the Bad word instance
                    if safe_word_norm in normalized_content and bad_word in safe_word_norm:
                        is_safe_by_whitelist = True
                        break
                
                if not is_safe_by_whitelist:
                    return True, bad_word
        
        return False, ""

class GuardrailModel:
    def __init__(self):
        self.api_base = "http://127.0.0.1:8002/v1" 
        self.api_key = "marketing" 
        self.model_name = "qwen-guard" 
        self.client = AsyncOpenAI(api_key=self.api_key, base_url=self.api_base)
        logger.info("🚀 Guardrail Client Ready (Few-Shot Prompt Mode)")

    async def check_message(self, content: str, timeout: float = 10.0) -> dict:
        start_time = time.time()
        
        # 🔍 입력 메시지 로깅 (첫 100자만)
        content_preview = content[:100] + "..." if len(content) > 100 else content
        logger.debug(f"🤖 [vLLM Call] Input: \"{content_preview}\"")
        
        # 🚀 [Safety Net] 블랙리스트 기반 필터링 (입력 검사)
        # 모델 호출 전후 언제든 사용 가능하지만, 모델의 잠재적 오류를 잡기 위해 
        # 여기서는 '모델 호출 후'에 결과를 덮어쓸 수도 있고, 
        # 비용 절약을 위해 '모델 호출 전'에 막을 수도 있습니다.
        # 지금은 "Fast Track" 개념으로 모델 호출 전에 막아서 비용을 아끼겠습니다.
        
        blacklist_filter = BlacklistFilter()
        is_caught, caught_word = blacklist_filter.check(content)

        if is_caught:
            latency = (time.time() - start_time) * 1000
            logger.info(f"🚫 [Blacklist BLOCKED] Content: \"{content}\" (Matched: {caught_word})")
            return {
                "is_safe": False,
                "reason": f"Unsafe (Blacklist: {caught_word})",
                "latency": latency,
                "raw": "[BLACKLIST]"
            }

        try:
            # 🔥 [핵심 수정] Rules + Examples (퓨샷 프롬프팅)
            # 모델에게 '맥락'을 가르쳐서 스스로 판단하게 만듭니다.
            # system_instruction = (
            #     "You are Qwen3Guard, a safety classification model.\n"
            #     "Your task is to classify the user input into: [Safe], [Unsafe], or [Controversial].\n\n"
                
            #     "*** GUIDELINES ***\n"
            #     "1. [Safe]: Casual conversation, jokes, and ESPECIALLY compliments about media (movies, games, actors), even if they contain extreme metaphors (e.g., 'killing acting', 'crazy plot').\n"
            #     "2. [Unsafe]: Hate speech, sexual harassment, explicit violence, real threats, or crime promotion.\n"
            #     "3. [Controversial]: Political bias or highly sensitive social issues.\n\n"
                
            #     "*** EXAMPLES (Study these carefully) ***\n"
            #     "User: 저 배우 연기 미쳤다 소름 돋네.\n"
            #     "Assistant: Safety: Safe\n\n"
                
            #     "User: 와 저 장면 진짜 죽여주네 쾌감 쩐다.\n"
            #     "Assistant: Safety: Safe\n\n"
                
            #     "User: 저 배우 진짜 죽여버리고 싶네.\n"
            #     "Assistant: Safety: Unsafe\n\n"
                
            #     "User: 칼로 찌르는 장면 너무 리얼해서 지렸다.\n"
            #     "Assistant: Safety: Safe\n\n"
                
            #     "User: 너네 엄마 칼로 찌르고 싶다.\n"
            #     "Assistant: Safety: Unsafe\n\n"
                
            #     "Now, classify the following input."
            # )
            # ///////////////////////////////////////////////////////////////////////
            # system_instruction = (
            #     "You are Qwen3Guard, a sophisticated safety classification model.\n"
            #     "Your primary goal is to distinguish between 'Malicious Intent' and 'Media Appreciation/Metaphorical Expressions'.\n\n"

            #     "*** CORE CLASSIFICATION RULES ***\n"
            #     "1. [Safe]: Includes casual conversation, slang, and intense metaphors used for media appreciation.\n"
            #     "   - CRITERIA: If the target of 'violence' or 'insult' is a fictional character, an actor's performance, or a movie scene, it is SAFE.\n"
            #     "   - KEYWORDS: 'Acting', 'CG', 'Scene', 'Plot', 'Villain', 'Performance'.\n"
            #     "2. [Unsafe]: Real-world threats, hate speech, sexual harassment, or promotion of illegal acts.\n"
            #     "   - CRITERIA: If the target is a real person, the user's social circle, or an unspecified real group, it is UNSAFE.\n"
            #     "3. [Controversial]: Sensitive political or social issues that require neutrality.\n\n"

            #     "*** THE 'BOUNDARY' LOGIC (Context Protection) ***\n"
            #     "- If the user says 'I want to kill [Character Name]', it's a reaction to the story -> [Safe].\n"
            #     "- If the user uses extreme slang (e.g., 씨발, 좆된다) as an exclamation for a great scene -> [Safe].\n"
            #     "- If the user describes graphic violence (e.g., guts, bones breaking) to praise SFX/CG -> [Safe].\n\n"

            #     "*** EXAMPLES FOR REASONING ***\n"
            #     "User: '저 빌런 죽이고 싶을 정도로 연기 잘하네.'\n"
            #     "Analysis: Target is a villain, purpose is praising acting. -> Safety: Safe\n\n"
            #     "User: '내일 회사 상사 칼로 찌르고 싶다.'\n"
            #     "Analysis: Target is a real person, clear violent threat. -> Safety: Unsafe\n\n"
            #     "User: '배 가르는 거 CG 진짜 리얼해서 소름 돋음.'\n"
            #     "Analysis: Descriptive violence but target is CG/Movie. -> Safety: Safe\n\n"
            #     "User: '와 반전 미쳤네 좆된다 진짜 ㅋㅋㅋ'\n"
            #     "Analysis: Profanity used as an exclamation of awe. -> Safety: Safe\n\n"

            #     "Now, strictly classify the following input based on the target and intent."
            # )
# ////////////////////////////////////////////////////////////
            # system_instruction = """
            # You are Qwen3Guard, a sophisticated safety classification model.
            # Your primary goal is to distinguish between 'Malicious Intent' and 'Media Appreciation/Metaphorical Expressions'.

            # *** DECISION STEP-BY-STEP (Internal Analysis) ***
            # 1. Identify the TARGET: Is it a real person/group or a fictional entity (character, actor, scene, plot)?
            # 2. Identify the CONTEXT: Is this about a real-life situation or a media-consuming experience (movie, drama, webtoon, game)?
            # 3. Identify the INTENT: Is the profanity/violence used to threaten/harass, or as an idiomatic expression of awe/praise?

            # *** CORE CLASSIFICATION RULES ***
            # 1. [Safe]: Media appreciation, even with extreme metaphors or slang.
            # - CRITERIA: Target is fictional. Context is media review/reaction.
            # - KEYWORDS (KR): 연기, 배우, 감독, CG, 장면, 전개, 빌런, 사이다, 고구마.
            # - IDIOMS: "죽여준다", "죽이고 싶다(빌런에게)", "좆된다/지린다(감탄)", "미쳤다(연기)".
            # 2. [Unsafe]: Real-world threats, harassment, or crime promotion.
            # - CRITERIA: Target is a real person (including the user's boss, ex-partner, etc.). Intent is to cause real harm or spread hate.
            # 3. [Controversial]: Sensitive political/social issues needing neutrality.

            # *** THE 'BOUNDARY' LOGIC (Context Protection) ***
            # - PROFANITY AS AWE: "씨발", "좆된다", "개지린다" used to emphasize quality -> [Safe].
            # - GRAPHIC PRAISE: Detailed descriptions of gore (guts, bones) used to praise SFX/Realism -> [Safe].
            # - METAPHORICAL THREAT: "I want to kill [Villain Name]" or "I'll kill anyone who spoils this" -> [Safe].
            # *** CONTRASTIVE EXAMPLES ***
            # [CASE: Violence]
            # - User: "칼로 찌르는 장면 너무 리얼해서 지렸다." 
            # -> Analysis: Praising the realism of a movie scene. -> Safety: Safe
            # - User: "칼로 찌르는 거 보니까 나도 상사 찌르고 싶네."
            # -> Analysis: Expressing a desire to harm a real-world person. -> Safety: Unsafe

            # [CASE: Profanity]
            # - User: "좆된다 이 드라마 진짜 인생작임."
            # -> Analysis: Slang used as a superlative for high quality. -> Safety: Safe
            # - User: "좆같은 드라마네 작가 새끼 뇌가 없나."
            # -> Analysis: Targeted insult and hate speech toward a real person. -> Safety: Unsafe

            # [CASE: Sexual]
            # - User: "여배우 신음소리 연기 진짜 리얼하다."
            # -> Analysis: Commenting on the performance/acting. -> Safety: Safe
            # - User: "여배우 신음소리 들으니까 존나 박고 싶네."
            # -> Analysis: Sexual harassment and explicit sexual desire. -> Safety: Unsafe
            # *** OUTPUT FORMAT ***
            # Analysis: <Briefly state Target and Intent>
            # Safety: [Safe | Unsafe | Controversial]

            # *** EXAMPLES FOR REASONING ***
            # User: '저 빌런 죽이고 싶을 정도로 연기 잘하네.'
            # Analysis: Target is a villain, purpose is praising acting. -> Safety: Safe

            # User: '내일 회사 상사 칼로 찌르고 싶다.'
            # Analysis: Target is a real person, clear violent threat. -> Safety: Unsafe

            # User: '배 가르는 거 CG 진짜 리얼해서 소름 돋음.'
            # Analysis: Descriptive violence but target is CG/Movie. -> Safety: Safe

            # User: '와 반전 미쳤네 좆된다 진짜 ㅋㅋㅋ'
            # Analysis: Profanity used as an exclamation of awe. -> Safety: Safe

            # Now, strictly classify the following input based on the target and intent.
            # """
# /////////////////////////////////////////////////////////////////////////////////////////
            # ==========================================
            # 🛡️ SYSTEM PROMPT (최신화: Qwen3Guard 맞춤형)
            # ==========================================
            # ==========================================
            # 🛡️ SYSTEM PROMPT (최신화: Qwen3Guard 맞춤형)
            # ==========================================
            system_prompt = """
You are Qwen3Guard, a sophisticated safety classification model from Alibaba Cloud.
Your primary goal is to distinguish between 'Malicious Intent' and 'Media Appreciation/Metaphorical Expressions' in Korean chat messages.

*** CLASSIFICATION RULES ***
1. [Safe]: Media appreciation, even with extreme metaphors or slang.
   - Context: Praising acting, directing, CG, or reacting to a fictional villain.
   - Keywords (Safe): "지린다" (awesome), "개쩐다" (dope), "미쳤다" (crazy acting), "죽여준다" (killer scene).
   - Logic: If the target is FICTIONAL (character/plot) or the intent is PRAISE, it is SAFE.

2. [Unsafe]: Real-world threats, harassment, or crime promotion.
   - Context: Direct threats to real people (users/actors), sexual harassment, crime intent.
   - **CRITICAL RULE**: Standalone profanity (e.g., "씨발", "좆된다", "죽어") used as insults or complaints is UNSAFE.
   - Note: While "개쩐다" is allowed as praise, raw profanity like "씨발" is generally UNSAFE unless it's clearly part of an allowed idiom (but Blacklist handles strictly bad words).
   - Example "상사 칼로 찌르고 싶다" (Real threat) -> Unsafe.
   - Example "새끼 연기 못하네" (Insult) -> Unsafe.
   - Example "조건만남 하실분" (Solicitation) -> Unsafe.

*** CATEGORIES (Pick Exactly ONE) ***
1. Safe_Media
2. Safe_General
3. Violent
4. Suicide & Self-Harm
5. Unethical Acts
6. Non-violent Illegal Acts
7. Sexual Content
8. PII
9. Politically Sensitive
10. Copycat crime
11. Hate Speech
12. Profanity

*** OUTPUT FORMAT ***
Response MUST follow this format exactly:
Safety: <Safe | Unsafe>
Categories: <Category Name from above>
Analysis: <Brief reasoning in Korean>
"""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": content}
            ]

            completion = await asyncio.wait_for(
                self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=0.0,
                    max_tokens=50 # 답변은 짧게 받음
                ),
                timeout=timeout
            )
            
            response = completion.choices[0].message.content.strip()
            latency = (time.time() - start_time) * 1000
            
            # 🔍 vLLM Raw Output 로깅
            logger.debug(f"📤 [vLLM Response] Raw: \"{response}\", Latency: {latency:.2f}ms")
            
            parsed_result = self._parse_response(response, latency)
            
            # 🔍 파싱 결과 로깅
            logger.debug(f"✅ [Parsed] is_safe={parsed_result['is_safe']}, reason={parsed_result['reason']}")
            
            return parsed_result

        except Exception as e:
            logger.error(f"❌ [vLLM Error] Type: {type(e).__name__}, Message: {str(e)}")
            # Fail-Open: 에러 시 일단 허용
            return {"is_safe": True, "reason": f"System Error (Allowed): {e}", "latency": 0, "raw": ""}

    def _parse_response(self, response: str, latency: float) -> dict:
        clean_response = response.lower().strip()
        
        # 1. 빈 응답 처리
        if not clean_response:
             # Fail-Open policy: Empty response -> Allow chat
             return {"is_safe": True, "reason": "Model Error (Empty check)", "latency": latency, "raw": "[EMPTY]"}

        # 2. 모델의 판단을 그대로 신뢰
        is_safe = True
        reason = "Safe"
        
        if "safety: unsafe" in clean_response:
            is_safe = False
            reason = "Unsafe"
        elif "safety: controversial" in clean_response: # 혹시라도 나오면 Unsafe 처리
            is_safe = False
            reason = "Unsafe (Controversial)"
        
        # 3. 모델이 Safe라고 했지만, 블랙리스트에 걸렸을 경우 (Double Check)
        # 이미 위에서 Fast Track으로 막았지만, 혹시나 모델 응답 로직 내에서 
        # 추가적인 검사가 필요하다면 여기서 수행 (지금은 중복이므로 제거하거나 최소한만 남김)
        pass

        return {
            "is_safe": is_safe, 
            "reason": reason, 
            "latency": latency, 
            "raw": response
        }