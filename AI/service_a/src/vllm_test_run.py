import subprocess
import os

def run_docker_vllm_service_a():
    # ==========================================
    # Service A: vLLM Runner (안전장치 추가 버전)
    # ==========================================
    
    USE_BASE_MODEL = True
    
    # [수정 1] 프로젝트 환경 최적화: Service B(0.5)와 공존하기 위해 0.4(40%) 할당
    # 0.5(B) + 0.4(A) = 0.9 (90%) -> 시스템 여유 10%
    GPU_UTIL = 0.4
    
    PORT = 8002
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # [추가] 윈도우 경로 호환성 처리
    home_dir = os.path.expanduser("~").replace("\\", "/") 
    
    if USE_BASE_MODEL:
        MODEL_ID = "Qwen/Qwen3Guard-Gen-0.6B"
        LOCAL_PATH = None
    else:
        MODEL_ID = "/app/model"
        LOCAL_PATH = os.path.join(current_dir, "model", "final_adapter").replace("\\", "/")

    # Docker Command
    if USE_BASE_MODEL:
        cmd = [
            "docker", "run", "--rm", "-it",
            "--runtime", "nvidia", 
            "--gpus", "all",
            "-p", f"{PORT}:8000",
            
            # [수정 2] 캐시 폴더 연결
            "-v", f"{home_dir}/.cache/huggingface:/root/.cache/huggingface",
            
            "--ipc=host",
            "vllm/vllm-openai:latest",
            "--model", MODEL_ID,
            "--served-model-name", "qwen-guard",
            "--gpu-memory-utilization", str(GPU_UTIL),
            
            # [수정 3] 프로젝트 맞춤 설정: 4096 (메모리 절약)
            "--max-model-len", "4096",
            "--dtype", "auto",
            "--enforce-eager"
        ]
    else:
        # (LoRA 부분도 동일한 로직 적용)
        cmd = [
            "docker", "run", "--rm", "-it",
            "--runtime", "nvidia", 
            "--gpus", "all",
            "-p", f"{PORT}:8000",
            "-v", f"{home_dir}/.cache/huggingface:/root/.cache/huggingface", # 캐시 추가
            "--ipc=host",
            "-v", f"{LOCAL_PATH}:/app/adapter",
            "vllm/vllm-openai:latest",
            "--model", "Qwen/Qwen3-0.6B",
            "--enable-lora",
            "--lora-modules", "korean-guard=/app/adapter",
            "--max-lora-rank", "64",
            "--served-model-name", "qwen-guard",
            "--gpu-memory-utilization", str(GPU_UTIL),
            "--max-model-len", "2048",
            "--dtype", "half",
            "--swap-space", "1", # 핵심
            "--enforce-eager"
        ]
    
    print("-" * 50)
    print(f"🚀 Service A: vLLM Server Starting on Port {PORT}")
    print(f"⚡ 설정: GPU {GPU_UTIL}, Swap 1GB (Service B 공존 모드)")
    print("-" * 50)
    
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\n🛑 vLLM Server Stopped.")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    run_docker_vllm_service_a()