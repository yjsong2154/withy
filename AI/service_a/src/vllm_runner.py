import subprocess
import os

def run_docker_vllm_service_a():
    # ==========================================
    # Service A: vLLM Runner (Final Fix)
    # ==========================================
    
    # ⚙️ 설정 (학습된 모델 사용 -> flase)
    USE_BASE_MODEL = True 
    PORT = 8002 
    GPU_UTIL = 0.35  # 🔧 Service B(65%)와 공유 환경, 0.6B 소형 모델은 25%면 충분
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    
    # 윈도우 경로(\)를 리눅스 경로(/)로 변환+
    # 무조건 마운트 (LoRA, 템플릿, merged 모델 모두 사용 가능)
    LOCAL_MODEL_ROOT = os.path.join(current_dir, "model").replace("\\", "/")
    # LOCAL_PATH = os.path.join(current_dir, "model", "qwen3guard-korean-0.6b-merged").replace("\\", "/")

    if USE_BASE_MODEL:
        MODEL_ID = "Qwen/Qwen3Guard-Gen-0.6B"
        # 🟢 순정 모델 + LoRA 결합 (Rank 32 지원을 위해 max-lora-rank 64 추가)
        LORA_ARGS = "--enable-lora --lora-modules qwen-guard-lora=/app/model/final_adapter --max-lora-rank 64"
        CHAT_TEMPLATE_ARG = "--chat-template /app/model/final_adapter/chat_template.jinja"
    else:
        MODEL_ID = "/app/model/qwen3guard-korean-0.6b-merged"
        LORA_ARGS = ""
        CHAT_TEMPLATE_ARG = "--chat-template /app/model/final_adapter/chat_template.jinja"

    # vLLM 실행 명령어
    # 🔧 torch.compile 비활성화 (--enforce-eager)
    #    - 메모리 절약: ~1.5GB (컴파일 그래프 제거)
    #    - 시작 시간 단축: 19초 절약
    #    - 추론 속도: 약 9ms 느림 (42ms→51ms, 체감 불가)
    #    - 0.6B 모델에서는 컴파일 효과 미미하므로 메모리 안정성 우선
    vllm_args = (
        f"python3 -m vllm.entrypoints.openai.api_server "
        f"--model {MODEL_ID} "
        f"--served-model-name qwen-guard "
        f"--gpu-memory-utilization {GPU_UTIL} "
        f"--max-model-len 1024 "  # 🔧 KV 캐시 크기 감소 (스포일러 체크는 1024면 충분)
        f"--dtype half "
        f"--enforce-eager "  # 🟢 torch.compile 비활성화 (메모리 절약)
        f"--enable-prefix-caching "
        f"{CHAT_TEMPLATE_ARG} "
        f"{LORA_ARGS}"
    )
    
    # 기존 코드 (torch.compile 활성화 - 메모리 부족으로 주석 처리)
    # vllm_args = (
    #     f"python3 -m vllm.entrypoints.openai.api_server "
    #     f"--model {MODEL_ID} "
    #     f"--served-model-name qwen-guard "
    #     f"--gpu-memory-utilization {GPU_UTIL} "
    #     f"--max-model-len 2048 "
    #     f"--dtype half "
    #     f"--enable-prefix-caching "
    #     f"{CHAT_TEMPLATE_ARG} "
    #     f"{LORA_ARGS}"
    # )

    # Docker Command (WSL2 라이브러리 링크 트릭 적용)
    cmd = [
        "docker", "run", "--rm", "-it",
        "--runtime", "nvidia", 
        "--gpus", "all",
        "-p", f"{PORT}:8000",
        "--ipc=host",
         "-v", "/usr/lib/wsl/lib:/usr/lib/wsl/lib", # WSL2 필수
        "-e", "LD_LIBRARY_PATH=/usr/lib/wsl/lib:/usr/local/nvidia/lib:/usr/local/nvidia/lib64",
        "-v", f"{LOCAL_MODEL_ROOT}:/app/model" # 🟢 항상 마운트!
    ]

    # if not USE_BASE_MODEL: # ❌ 이 조건 제거
    #     cmd.extend(["-v", f"{LOCAL_PATH}:/app/model"])

    cmd.extend([
        "--entrypoint", "/bin/bash",
        "vllm/vllm-openai:latest",
        "-c", 
        # 심볼릭 링크 생성 후 서버 실행 (속도 20ms 보장)
        f"ln -s /usr/lib/wsl/lib/libcuda.so.1 /usr/lib/x86_64-linux-gnu/libcuda.so && {vllm_args}"
    ])
    
    print("-" * 60)
    print(f"🚀 Service A: vLLM Server (Template: {'Custom' if not USE_BASE_MODEL else 'Default'})")
    print("-" * 60)
    
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\n🛑 vLLM Server Stopped.")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    run_docker_vllm_service_a()