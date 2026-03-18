import subprocess
import os

def run_docker_vllm():
    # ==========================================
    # [설정 영역] 사용하고 싶은 모델에 따라 주석을 해제하세요.
    # ==========================================
    
    # ==========================================
    # [설정 영역] Service B: Runtime LoRA Loading
    # ==========================================
    
    # 1. Base Model Check (HuggingFace)
    USE_LOCAL_BASE = False # True if using offline base model, False for HF
    BASE_MODEL_ID = "Qwen/Qwen2.5-3B-Instruct-AWQ" # Or quantization version
    
    # 2. LoRA Adapter Path (Local)
    # Windows: service_b/model/final_adapter
    CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
    # Go up one level (from src to service_b) then into model
    LOCAL_MODEL_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, "../model")).replace("\\", "/") 
    
    # LoRA Module Mapping:    # 🟢 Base Model (AWQ for 8GB VRAM Usage)
    # Hypothesis: The previous accuracy drop was due to Prompt Mismatch, not AWQ.
    # We retry AWQ with the fixed vllm_client.py.
    BASE_MODEL_ID = "Qwen/Qwen2.5-3B-Instruct-AWQ"
    LORA_MODULE_NAME = "qwen-service-b"
    LORA_PATH_IN_CONTAINER = "/app/model/final_adapter"
    
    # ==========================================
    # 공통 설정
    # ==========================================
    PORT = 8001
    GPU_UTIL = 0.65
    
    # vLLM Arguments (String formatted for bash -c)
    vllm_cmd = (
        f"python3 -m vllm.entrypoints.openai.api_server "
        f"--model {BASE_MODEL_ID} "
        f"--served-model-name {LORA_MODULE_NAME} "
        f"--port {PORT} "
        f"--gpu-memory-utilization {GPU_UTIL} "
        f"--max-model-len 4096 "
        f"--dtype auto "
        f"--enforce-eager "
        f"--enable-lora "
        f"--lora-modules {LORA_MODULE_NAME}={LORA_PATH_IN_CONTAINER} "
        f"--max-lora-rank 32 "
        f"--enable-prefix-caching"
    )
    
    # Docker Command (Safe Entrypoint Pattern)
    cmd = [
        "docker", "run", "--rm", "-it",
        "--runtime", "nvidia", 
        "--gpus", "all",
        "-p", f"{PORT}:{PORT}",
        "--ipc=host",
        
        # WSL2 Compatibility (Same as Service A)
        "-v", "/usr/lib/wsl/lib:/usr/lib/wsl/lib", 
        "-e", "LD_LIBRARY_PATH=/usr/lib/wsl/lib:/usr/local/nvidia/lib:/usr/local/nvidia/lib64",
        
        "-v", f"{LOCAL_MODEL_ROOT}:/app/model", # Mount Model Dir
    ]
    
    # Mount Cache
    home_dir = os.path.expanduser("~")
    cmd += ["-v", f"{home_dir}/.cache/huggingface:/root/.cache/huggingface"]

    # Entrypoint Override
    cmd += [
        "--entrypoint", "/bin/bash",
        "vllm/vllm-openai:latest",
        "-c",
        # Symlink hack for WSL + vLLM execution
        f"ln -s /usr/lib/wsl/lib/libcuda.so.1 /usr/lib/x86_64-linux-gnu/libcuda.so && {vllm_cmd}"
    ]

    print("-" * 50)
    print(f"🚀 Service B: vLLM Server with LoRA")
    print(f"   - Cmd: {vllm_cmd}")
    print("-" * 50)
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\n🛑 서버 종료됨.")
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")

if __name__ == "__main__":
    run_docker_vllm()