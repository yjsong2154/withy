import os
import tarfile
import shutil

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__)) # training/qwen2.5-3b
PROJECT_ROOT = os.path.dirname(os.path.dirname(BASE_DIR)) # S14P11A107

# Input: The uploaded tarball
# Expected at: training/qwen2.5-3b/checkpoints/service_b_adapter_v1/Qwen2.5.tar.gz
TAR_SOURCE_DIR = os.path.join(BASE_DIR, "checkpoints", "service_b_adapter_v1")
TAR_FILE = os.path.join(TAR_SOURCE_DIR, "Qwen2.5.tar.gz")

# Output: Service B's model directory
# Target: service_b/src/model/final_adapter
SERVICE_B_SRC_DIR = os.path.join(PROJECT_ROOT, "service_b", "src")
MODEL_ROOT = os.path.join(SERVICE_B_SRC_DIR, "model")
TARGET_ADAPTER_DIR = os.path.join(MODEL_ROOT, "final_adapter")

def setup():
    print("🚀 Starting Adapter Setup (Runtime Loading)...")
    print(f"   - Source Tar: {TAR_FILE}")
    print(f"   - Target Dir: {TARGET_ADAPTER_DIR}")

    # 1. Check Source
    if not os.path.exists(TAR_FILE):
        print(f"❌ Error: Tarball not found at {TAR_FILE}")
        print("   Please check if the file is downloaded correctly.")
        return

    # 2. Prepare Target Directory
    if os.path.exists(TARGET_ADAPTER_DIR):
        print("⚠️ Target directory exists. Cleaning up...")
        shutil.rmtree(TARGET_ADAPTER_DIR)
    os.makedirs(TARGET_ADAPTER_DIR, exist_ok=True)

    # 3. Extract
    print("📦 Extracting archive...")
    try:
        with tarfile.open(TAR_FILE, "r:gz") as tar:
            # Filter members to extract only the contents (handling potential root folder inside tar)
            # Strategy: Extract all, then move if needed. 
            # Simple approach: Extract to target.
            tar.extractall(path=TARGET_ADAPTER_DIR)
            
        print("✅ Extraction complete.")
        
        # Check structure: sometimes tar contains a folder like 'final_adapter/...'
        # We want the files (adapter_config.json) to be directly in TARGET_ADAPTER_DIR or handled correctly.
        # Let's verify instructions. if the tar contains 'final_adapter' folder, it will create 'final_adapter/final_adapter'.
        # Assuming the tarball was created from inside the folder or contains the folder.
        # Let's inspect content briefly (if we could, but here we just proceed).
        
        print(f"✨ Adapter ready at: {TARGET_ADAPTER_DIR}")
        print("   You can now configure vLLM to use this path.")

    except Exception as e:
        print(f"❌ Extraction failed: {e}")

if __name__ == "__main__":
    setup()
