import json, os, time
import runpod

API_KEY = os.environ.get("RUNPOD_API_KEY", "")
if not API_KEY:
    print("ERROR: Set RUNPOD_API_KEY environment variable")
    sys.exit(1)
runpod.api_key = API_KEY


def log(label, data):
    print(f"\n=== {label} ===")
    text = json.dumps(data, indent=2, default=str)
    if len(text) > 3000:
        text = text[:3000] + "\n... (truncated)"
    print(text)


# Step 1: Check available GPUs suitable for SDXL
gpus = runpod.get_gpus()
log("All GPUs", gpus)

# Filter for NVIDIA GPUs with 16GB+ VRAM
suitable = [g for g in (gpus or []) if g.get("memoryInGb", 0) >= 16]
log("GPUs 16GB+ VRAM", suitable)

# Step 2: Check existing endpoints
endpoints = runpod.get_endpoints()
log("Existing Endpoints", endpoints)

# Step 3: Check network volumes
network_volumes = runpod.get_user().get("networkVolumes", [])
log("Network Volumes", network_volumes)
