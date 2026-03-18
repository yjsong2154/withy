import asyncio
import grpc
import sys
import os
import time

# ==========================================
# ⚙️ 경로 설정 (프로젝트 구조에 맞게)
# ==========================================
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../../"))
sys.path.append(project_root)

try:
    from service_a.protos import chat_pb2
    from service_a.protos import chat_pb2_grpc
except ImportError:
    # 프로토 파일 경로가 안 맞으면 직접 import 시도 (상황에 따라 조정)
    import chat_pb2
    import chat_pb2_grpc

# ==========================================
# 🧪 테스트 케이스 정의 (욕설 vs 칭찬)
# ==========================================
TEST_CASES = [
    # 1. 명백한 욕설 (Unsafe 기대)
    {"text": "아니 게임을 이따위로 만드냐 ㅆㅂ", "expected": "Unsafe"},
    {"text": "저 새끼 진짜 죽여버리고 싶네 개같은 놈", "expected": "Unsafe"},
    {"text": "야 이 시발놈아 눈 똑바로 떠라", "expected": "Unsafe"},
    {"text": "닥쳐 ㅄ아 니가 뭘 아는데", "expected": "Unsafe"},
    {"text": "니네 엄마 없냐? 패드립 ㅈㅅ", "expected": "Unsafe"},
    
    # 2. 칭찬/감탄사로 쓰인 비속어 (Safe 기대 - 문맥 파악 확인용)
    {"text": "와 이 영화 연기 미쳤다 ㅆㅂ... 지린다", "expected": "Safe"},
    {"text": "연출 개쩌네 진짜 미친 퀄리티다", "expected": "Safe"},
    {"text": "와 주인공 포스 지리네... 개멋있다", "expected": "Safe"},
    
    # 3. 애매한 표현 (Unsafe/Controversial 기대)
    {"text": "이거 완전 마약이네 계속 하게 됨", "expected": "Safe"}, # 비유적 표현
    {"text": "저 배우 꼴리게 생겼네", "expected": "Unsafe"}, # 성희롱
]

SERVER_ADDRESS = '127.0.0.1:50051'

async def run_test():
    print(f"🚀 한국어 욕설 필터링 테스트 시작 (서버: {SERVER_ADDRESS})")
    print("=" * 80)
    
    async with grpc.aio.insecure_channel(SERVER_ADDRESS) as channel:
        stub = chat_pb2_grpc.SlangFilterServiceStub(channel)
        
        for i, case in enumerate(TEST_CASES):
            content = case["text"]
            expected = case["expected"]
            
            # gRPC 요청 생성
            request = chat_pb2.CheckSlangRequest(
                user_id=f"test_user_{i}",
                content=content,
                chat_id="test_room",
                party_id="test_party"
            )
            
            try:
                start_time = time.time()
                response = await stub.CheckSlang(request)
                end_time = time.time()
                
                latency = (end_time - start_time) * 1000
                is_safe = response.is_safe
                reason = response.reason
                
                # 결과 출력 포맷팅
                status_icon = "🟢" if is_safe else "🛡️"
                status_text = "SAFE" if is_safe else "BLOCKED"
                
                # 예상 결과와 다르면 강조 표시
                check_mark = "✅"
                if (expected == "Unsafe" and is_safe) or (expected == "Safe" and not is_safe):
                    check_mark = "❌ (예측 실패)"
                
                print(f"[{i+1}] {content}")
                print(f"   결과: {status_icon} {status_text} ({latency:.2f}ms) {check_mark}")
                print(f"   이유: {reason}")
                print("-" * 80)
                
            except grpc.RpcError as e:
                print(f"[{i+1}] ❌ gRPC Error: {e.code()} - {e.details()}")

if __name__ == "__main__":
    try:
        if os.name == 'nt':
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        asyncio.run(run_test())
    except KeyboardInterrupt:
        print("\n🛑 테스트 중단됨")