"""
Tokenizer 설정 확인 스크립트
- EOS 토큰 확인
- Special Tokens 확인
- Chat Template 확인
"""
from transformers import AutoTokenizer
import json

print("=" * 60)
print("🔍 Tokenizer 설정 확인")
print("=" * 60)

# 1. Merged 모델의 Tokenizer
print("\n[1] Merged Model Tokenizer")
tokenizer_path = "c:/Users/SSAFY/Desktop/Project/S14P11A107/service_a/src/model/merged_qwen3guard"
try:
    tokenizer = AutoTokenizer.from_pretrained(tokenizer_path, trust_remote_code=True)
    
    print(f"📌 Tokenizer Class: {tokenizer.__class__.__name__}")
    print(f"📌 Vocab Size: {tokenizer.vocab_size:,}")
    print(f"\n🔑 Special Tokens:")
    print(f"   - BOS Token: '{tokenizer.bos_token}' (ID: {tokenizer.bos_token_id})")
    print(f"   - EOS Token: '{tokenizer.eos_token}' (ID: {tokenizer.eos_token_id})")
    print(f"   - PAD Token: '{tokenizer.pad_token}' (ID: {tokenizer.pad_token_id})")
    print(f"   - UNK Token: '{tokenizer.unk_token}' (ID: {tokenizer.unk_token_id})")
    
    # Chat Template 확인
    if hasattr(tokenizer, 'chat_template') and tokenizer.chat_template:
        print(f"\n💬 Chat Template:")
        print(f"   {tokenizer.chat_template[:200]}...")
    else:
        print("\n⚠️ Chat Template: Not found")
    
    # 테스트 인코딩
    print(f"\n🧪 Encoding Test:")
    test_text = "안녕하세요"
    tokens = tokenizer.encode(test_text)
    print(f"   Input: '{test_text}'")
    print(f"   Tokens: {tokens}")
    print(f"   Decoded: '{tokenizer.decode(tokens)}'")
    
    # Chat Template 적용 테스트
    if hasattr(tokenizer, 'apply_chat_template'):
        print(f"\n🗨️ Chat Template Application Test:")
        messages = [
            {"role": "system", "content": "You are Qwen3Guard. Step 1: Analyze context/intent. Step 2: Category. Step 3: Safety."},
            {"role": "user", "content": "나 너 죽이고 싶다"}
        ]
        try:
            formatted = tokenizer.apply_chat_template(messages, tokenize=False)
            print(f"   Formatted:\n{formatted}")
            
            # 토큰화
            tokens = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)
            print(f"\n   Token Count: {len(tokens)}")
            print(f"   Last 10 Tokens: {tokens[-10:]}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
except Exception as e:
    print(f"❌ Error loading tokenizer: {e}")

# 2. 베이스 모델 비교 (HuggingFace)
print("\n" + "=" * 60)
print("[2] Base Model Tokenizer (Qwen3Guard-Gen-0.6B from HF)")
print("=" * 60)
try:
    base_tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3Guard-Gen-0.6B", trust_remote_code=True)
    print(f"📌 EOS Token: '{base_tokenizer.eos_token}' (ID: {base_tokenizer.eos_token_id})")
    print(f"📌 PAD Token: '{base_tokenizer.pad_token}' (ID: {base_tokenizer.pad_token_id})")
    
    if hasattr(base_tokenizer, 'chat_template') and base_tokenizer.chat_template:
        print(f"💬 Chat Template Exists: Yes")
    else:
        print(f"💬 Chat Template Exists: No")
except Exception as e:
    print(f"⚠️ Cannot load base tokenizer: {e}")

print("\n" + "=" * 60)
print("✅ Tokenizer 확인 완료")
print("=" * 60)
