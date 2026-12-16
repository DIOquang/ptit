import os
import shutil
import tempfile
from huggingface_hub import snapshot_download

def download_mineru_models():
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    models_dir = os.path.join(backend_dir, "models", "mineru")
    
    # Check if key models already exist (e.g. PP-DocLayoutV2 weights)
    layout_weight = os.path.join(models_dir, "Layout", "PP-DocLayoutV2", "model.safetensors")
    mfr_weight = os.path.join(models_dir, "MFR", "unimernet_hf_small_2503", "model.safetensors")
    
    if os.path.exists(layout_weight) and os.path.exists(mfr_weight):
        print("✅ MinerU models are already present. Skipping download.")
        return

    print("🚀 MinerU models not found or incomplete. Downloading from Hugging Face...")
    print("This might take a few minutes as weights are around 1.1 GB. Please wait...")

    with tempfile.TemporaryDirectory() as temp_dir:
        # Download only the 'models/' folder contents from the Hugging Face repo
        snapshot_download(
            repo_id="opendatalab/PDF-Extract-Kit-1.0",
            allow_patterns="models/**",
            local_dir=temp_dir,
            max_workers=8
        )
        
        # Source 'models' directory in downloaded files
        src_models_dir = os.path.join(temp_dir, "models")
        if not os.path.exists(src_models_dir):
            print("❌ Error: Could not find 'models' folder in the downloaded repository.")
            return

        # Ensure destination models/mineru directory exists
        os.makedirs(models_dir, exist_ok=True)
        
        # Move all contents of the downloaded models/ folder to models/mineru/
        for item in os.listdir(src_models_dir):
            s = os.path.join(src_models_dir, item)
            d = os.path.join(models_dir, item)
            if os.path.exists(d):
                if os.path.isdir(d):
                    shutil.rmtree(d)
                else:
                    os.remove(d)
            shutil.move(s, d)
            print(f"🔹 Copied {item} to models/mineru/")

    print("✅ MinerU models downloaded and set up successfully!")

if __name__ == "__main__":
    download_mineru_models()
