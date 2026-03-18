import sys
import os

# src 디렉토리를 경로에 추가
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from guard_model import BlacklistFilter

def test_whitelist():
    print("🚀 [화이트리스트 검증 시작] '퇴장' 키워드 테스트")
    
    f = BlacklistFilter()
    
    test_cases = [
        ("퇴장", True),
        ("이제 퇴장합니다", True),
        ("빠른 퇴장 부탁드립니다", True),
        ("강제 퇴장", True) 
    ]
    
    all_passed = True
    
    for text, expected_safe in test_cases:
        is_caught, caught_word = f.check(text)
        is_safe = not is_caught
        
        print(f"📥 Input: '{text}' -> Safe? {is_safe} (Caught: '{caught_word}')")
        
        if is_safe != expected_safe:
            print(f"❌ FAIL: Expected Safe={expected_safe}, but got {is_safe}")
            all_passed = False
        else:
            print("✅ PASS")
            
    if all_passed:
        print("\n✨ 모든 테스트 통과!")
    else:
        print("\n🔥 일부 테스트 실패!")

if __name__ == "__main__":
    test_whitelist()
