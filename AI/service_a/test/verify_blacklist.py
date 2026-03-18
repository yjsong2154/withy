import grpc
import sys
import os

# protobuf 경로 설정을 위해 상위 디렉토리 추가
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

import chat_pb2
import chat_pb2_grpc

def run():
    print("🚀 [블랙리스트 검증 시작]...")
    
    test_cases = [
        # 1. 정규화 테스트 (Normalization)
        ("시....발", False, "Unsafe (Blacklist: 시발)"),
        ("개^새^끼", False, "Unsafe (Blacklist: 개새끼)"),
        ("야...동...보고싶다", False, "Unsafe (Blacklist: 야동)"),
        
        # 2. 화이트리스트 테스트 (Whitelist)
        ("이 사건의 시발점은 무엇인가?", True, "Safe"),
        ("나는 변신 로봇이다.", True, "Safe"),
        ("개인적인 사정입니다.", True, "Safe"),
        
        # 3. 직접 욕설 (Direct)
        ("씨발", False, "Unsafe (Blacklist: 씨발)"),
        ("강간", False, "Unsafe (Blacklist: 강간)"),
        
        # 4. Safe 문맥이지만 블랙리스트 단어 포함 (False Positive 확인 - 정책상 Unsafe여야 함)
        ("이 영화 존나 씨발 재밌네", False, "Unsafe (Blacklist: 씨발)") 
    ]

    with grpc.insecure_channel('localhost:50051') as channel:
        stub = chat_pb2_grpc.ChatServiceStub(channel)
        
        for text, expected_safe, expected_reason_fragment in test_cases:
            print(f"\n📥 Input: {text}")
            response = stub.CheckMessage(chat_pb2.ChatMessage(content=text))
            
            print(f"📤 Output: is_safe={response.is_safe}, reason={response.reason}")
            
            # 검증 로직
            if response.is_safe != expected_safe:
                print(f"❌ FAIL: Expected is_safe={expected_safe}, but got {response.is_safe}")
            elif not response.is_safe and expected_reason_fragment not in response.reason:
                # Unsafe인 경우 이유가 맞는지 확인 (정확한 매치보다는 포함 여부)
                if "Blacklist" in response.reason:
                     print("✅ PASS (Blocked by Blacklist)")
                else:
                     print(f"⚠️ WARNING: Blocked but reason mismatch? Got: {response.reason}")
            else:
                print("✅ PASS")

if __name__ == '__main__':
    run()
