import os
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).parent
RESULTS_DIR = BASE_DIR / "results_korean_lora"

def get_latest_checkpoint():
    """가장 최근 checkpoint 찾기"""
    checkpoints = sorted(
        [d for d in RESULTS_DIR.iterdir() if d.is_dir() and d.name.startswith("checkpoint-")],
        key=lambda x: int(x.name.split("-")[1]),
        reverse=True
    )
    return checkpoints[0] if checkpoints else None

def main():
    latest_checkpoint = get_latest_checkpoint()
    
    if not latest_checkpoint:
        print("❌ 체크포인트를 찾을 수 없습니다!")
        return
    
    print(f"✅ 가장 최근 체크포인트: {latest_checkpoint.name}")
    
    final_adapter_path = RESULTS_DIR / "final_adapter"
    
    # 기존 final_adapter 백업
    if final_adapter_path.exists():
        backup_path = RESULTS_DIR / "final_adapter_old_backup"
        if backup_path.exists():
            shutil.rmtree(backup_path)
        print(f"📦 기존 final_adapter를 백업 중...")
        shutil.move(str(final_adapter_path), str(backup_path))
    
    # 최신 checkpoint를 final_adapter로 복사
    print(f"📋 {latest_checkpoint.name} → final_adapter 복사 중...")
    shutil.copytree(latest_checkpoint, final_adapter_path)
    
    print("\n" + "="*60)
    print("🎉 완료!")
    print(f"✅ {latest_checkpoint.name}을 final_adapter로 설정했습니다.")
    print(f"📂 경로: {final_adapter_path}")
    print("="*60)

if __name__ == "__main__":
    main()
