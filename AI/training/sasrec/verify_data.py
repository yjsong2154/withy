import torch
import os

file_path = "training/sasrec/data/final_train_data.pt"

if os.path.exists(file_path):
    print(f"✅ 파일이 존재합니다: {file_path}")
    try:
        data = torch.load(file_path)
        print(f"📦 데이터 타입: {type(data)}")
        print(f"📊 총 시퀀스 수: {len(data)}")
        
        if len(data) > 0:
            print(f"🔎 첫 번째 시퀀스 예시 (길이 {len(data[0])}):")
            print(data[0])
            print(f"🔎 마지막 시퀀스 예시 (길이 {len(data[-1])}):")
            print(data[-1])
        else:
            print("⚠️ 데이터가 비어있습니다.")
            
    except Exception as e:
        print(f"❌ 데이터 로드 실패: {e}")
else:
    print(f"❌ 파일이 없습니다: {file_path}")
