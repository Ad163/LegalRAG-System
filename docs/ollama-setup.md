# Ollama Setup Guide

## Quick Start

Ollama is now integrated into the LegalRAG system as a **free, local LLM provider** with no rate limits!

### 1. Install Ollama

**Windows:**
1. Download from: https://ollama.com/download/windows
2. Run the installer (OllamaSetup.exe)
3. Ollama will start automatically as a background service

**Alternative - Manual Install:**
```powershell
# Download and install
winget install Ollama.Ollama
```

### 2. Pull a Model

After installation, pull a recommended model:

```bash
# Recommended: Fast and good quality
ollama pull llama3.2

# Alternatives:
ollama pull mistral        # Good for reasoning
ollama pull phi3           # Smaller, faster
ollama pull qwen2.5        # Good multilingual support
```

### 3. Verify Installation

```bash
# Check version
ollama --version

# List installed models
ollama list

# Test the model
ollama run llama3.2 "What is a legal contract?"
```

### 4. Use with LegalRAG

The system is already configured to use Ollama! Just run your tests:

```bash
# Run evaluation with Ollama (no rate limits!)
.\.venv\Scripts\python.exe tests/integration/test_robust_evaluation.py
```

## Configuration

### Default Settings (in `.env` or environment variables):

```env
# Ollama Configuration
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.2
DEFAULT_LLM_PROVIDER=ollama
```

### Switch Providers Programmatically:

```python
from src.generation.answer_generator import AnswerGenerator

# Use Ollama (local, unlimited)
generator = AnswerGenerator(
    llm_provider="ollama",
    llm_model="llama3.2"
)

# Use Gemini (cloud, limited)
generator = AnswerGenerator(
    llm_provider="gemini",
    llm_model="gemini-2.5-flash"
)
```

## Model Recommendations

| Model | Size | Speed | Quality | Use Case |
|-------|------|-------|---------|----------|
| **llama3.2** | 2GB | Fast | Good | Development & Testing |
| **mistral** | 4GB | Medium | Better | Production RAG |
| **phi3** | 2GB | Very Fast | Good | Quick testing |
| **qwen2.5** | 4.5GB | Medium | Good | Multilingual |

## Benefits of Ollama

✅ **No Rate Limits** - Run unlimited queries  
✅ **Completely Free** - No API costs  
✅ **Privacy** - Data never leaves your machine  
✅ **Fast** - No network latency  
✅ **Offline** - Works without internet  
✅ **GPU Support** - Automatic if NVIDIA GPU available  

## Troubleshooting

### "Connection refused" error
```bash
# Check if Ollama is running
ollama list

# If not running, start it:
# On Windows: Start "Ollama" from Start Menu
# Or restart: ollama serve
```

### Model not found
```bash
# Pull the model first
ollama pull llama3.2
```

### Slow performance
```bash
# Use smaller model
ollama pull phi3

# Or check GPU usage
ollama ps  # Shows running models and resource usage
```

## Advanced: GPU Acceleration

If you have an NVIDIA GPU, Ollama will automatically use it for faster inference.

**Check GPU usage:**
```bash
ollama ps
```

**No GPU? Use CPU-optimized models:**
- `phi3` - Optimized for CPU
- `llama3.2` - Good CPU performance

## Next Steps

1. **Install Ollama** from https://ollama.com/download
2. **Pull llama3.2**: `ollama pull llama3.2`
3. **Run tests**: `.\.venv\Scripts\python.exe tests/integration/test_robust_evaluation.py`
4. **Enjoy unlimited queries!** 🎉
