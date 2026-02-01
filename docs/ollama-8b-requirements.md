# Running Ollama 8B Model on Windows

## System Requirements

Your system has:
- **Total RAM:** 16GB ✅
- **Processor:** Intel i7-1165G7 @ 2.80GHz ✅
- **System:** 64-bit x64 ✅

**Required for llama3.1:8b:**
- **Free RAM:** 4.8GB minimum
- **Disk Space:** ~5GB for model

## Why "model requires more system memory" Error Occurs

The error `model requires more system memory (4.8 GiB) than is available (3.6 GiB)` means:
- ❌ Not about **total** RAM (you have 16GB)
- ✅ About **available** RAM at runtime
- Windows + background apps are using ~12-13GB

## Solutions (in order of effectiveness)

### Option 1: Free System Memory (Quick)

**Before running evaluation:**
```powershell
# Check current available RAM
systeminfo | findstr /C:"Available Physical Memory"

# Close unnecessary applications:
- Chrome/Edge browsers (each tab uses RAM)
- Microsoft Teams
- OneDrive sync
- Background apps

# Run memory cleanup
scripts\free_memory.bat
```

### Option 2: Configure Ollama to Use Less RAM

Edit Ollama settings to reduce memory usage:

```bash
# Stop Ollama
ollama stop

# Set environment variable for lower memory usage
set OLLAMA_NUM_PARALLEL=1
set OLLAMA_MAX_LOADED_MODELS=1

# Restart Ollama service
```

### Option 3: Use Quantized Model (Smaller)

Use a compressed version that needs less RAM:

```bash
# Pull 4-bit quantized version (smaller)
ollama pull llama3.1:8b-instruct-q4_K_M

# Update test to use:
llm_model="llama3.1:8b-instruct-q4_K_M"  # Needs ~3.5GB instead of 4.8GB
```

### Option 4: Restart Windows

Memory fragmentation over time reduces available RAM:

```powershell
# Restart to clear fragmented memory
shutdown /r /t 0
```

### Option 5: Enable GPU Acceleration (Best for Production)

Your Intel i7-1165G7 has integrated Iris Xe graphics:

```bash
# Check if Ollama detects GPU
ollama list

# GPU offloading reduces RAM usage significantly
# Ollama should auto-detect Intel GPU
```

## Production Deployment Recommendations

For a production legal RAG system:

1. **Dedicated Server:** 32GB+ RAM, separate from user workstation
2. **GPU Server:** NVIDIA GPU (RTX 3060+) for 10x faster inference
3. **Cloud Options:**
   - AWS EC2 g4dn.xlarge (16GB GPU RAM) - $0.526/hr
   - Google Cloud n1-standard-8 with T4 GPU - ~$0.50/hr
   - Azure NC6 series with K80 GPU

4. **Container Deployment:**
   ```dockerfile
   # Dockerfile with memory limits
   FROM ollama/ollama:latest
   ENV OLLAMA_HOST=0.0.0.0:11434
   ENV OLLAMA_NUM_PARALLEL=1
   ```

5. **Monitoring:**
   ```python
   # Add to your code
   import psutil
   free_ram_gb = psutil.virtual_memory().available / (1024**3)
   print(f"Free RAM: {free_ram_gb:.1f}GB")
   ```

## Testing Before Production Run

```powershell
# 1. Check available RAM
systeminfo | findstr /C:"Available Physical Memory"

# 2. If < 5GB available, free memory
scripts\free_memory.bat

# 3. Test with single question first
ollama run llama3.1:8b "What is a software license?"

# 4. If successful, run full evaluation
.\.venv\Scripts\python.exe tests/integration/test_robust_evaluation.py
```

## Why 8B is Essential for Production

| Model | Quality | Speed | Best For |
|-------|---------|-------|----------|
| **3B** | 📊 Basic | ⚡ Fast | Development/Testing |
| **8B** | 📊📊📊 Good | ⚡⚡ Medium | **Production Legal RAG** |
| **70B** | 📊📊📊📊📊 Excellent | 🐌 Slow | Critical Analysis |

**For legal documents:** 8B minimum to handle:
- Multi-document reasoning
- Complex clause extraction
- Accurate citation generation
- Proper legal terminology

## Current Status

Run this to check if ready:
```powershell
systeminfo | findstr /C:"Available Physical Memory"
# Need: > 5000 MB available
# Current: Check output above
```
