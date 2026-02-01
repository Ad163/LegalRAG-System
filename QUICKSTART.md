# Quick Reference

## Common Commands

### Setup
```bash
# Initial setup
git clone https://github.com/ad163/LegalRAG-System.git
cd LegalRAG-System
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env
```

### Ollama
```bash
# Pull model
ollama pull llama3.1:8b

# Test model
ollama run llama3.1:8b "What is 2+2?"

# List models
ollama list
```

### Database
```sql
-- Create database
CREATE DATABASE legalrag;

-- Create user
CREATE USER legalrag_user WITH PASSWORD 'legalrag_password';

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE legalrag TO legalrag_user;

-- Enable pgvector
CREATE EXTENSION IF NOT EXISTS vector;
```

### Evaluation
```bash
# Run full evaluation
python tests/integration/test_robust_evaluation.py --version "v1" --notes "Test run"

# View results
python tests/integration/view_results.py history
python tests/integration/view_results.py view
python tests/integration/view_results.py compare
```

### Development
```bash
# Run API server
uvicorn api.main:app --reload

# Run tests
pytest tests/unit/
pytest tests/integration/

# Code formatting
black src/ tests/ api/
```

## Key Files

| File | Purpose |
|------|---------|
| `src/generation/answer_generator.py` | Main RAG pipeline |
| `src/retrieval/retriever.py` | Hybrid retrieval logic |
| `src/generation/llm_client.py` | LLM abstraction layer |
| `src/evaluation/results_logger.py` | Evaluation tracking |
| `tests/integration/test_robust_evaluation.py` | Full evaluation suite |

## Configuration Quick Tweaks

### Use Different Model
```bash
# In .env
OLLAMA_MODEL=llama3.2:3b  # Smaller, faster
OLLAMA_MODEL=llama3.1:8b  # Better quality (default)
OLLAMA_MODEL=mistral:7b   # Alternative
```

### Adjust Retrieval
```bash
# In .env
RETRIEVAL_ALPHA=0.0  # Pure vector search
RETRIEVAL_ALPHA=0.5  # Balanced (default)
RETRIEVAL_ALPHA=1.0  # Pure BM25 keyword search
RETRIEVAL_TOP_K=10   # More context (slower)
```

### Change Temperature
```bash
# In .env
TEMPERATURE=0.0  # Deterministic
TEMPERATURE=0.3  # Balanced (default)
TEMPERATURE=0.7  # More creative
```

## Troubleshooting

### Ollama not responding
```bash
# Check if running
curl http://localhost:11434/api/version

# Restart Ollama (Windows)
# Kill Ollama from Task Manager, then restart
```

### Database connection error
```sql
-- Verify extension
SELECT * FROM pg_extension WHERE extname = 'vector';

-- Check permissions
\du legalrag_user
```

### Low confidence scores
- Increase `RETRIEVAL_TOP_K` for more context
- Try different `RETRIEVAL_ALPHA` values
- Check document chunking quality
- Review prompt in `answer_generator.py`

### Out of memory (Ollama)
```bash
# Use smaller model
ollama pull llama3.2:3b

# Or check available RAM
# Need ~5GB+ for 8B models
```

## Performance Benchmarks

| Operation | Time | Notes |
|-----------|------|-------|
| Document ingestion | ~2-5s/doc | Includes chunking + embedding |
| Hybrid retrieval | ~75ms | PostgreSQL + pgvector |
| LLM generation (3B) | ~50-60s | Ollama local |
| LLM generation (8B) | ~80-120s | Ollama local |
| Full evaluation (21Q) | ~40min | With 8B model |

## Common Errors

**"ModuleNotFoundError: No module named 'X'"**
```bash
pip install -r requirements.txt
```

**"asyncpg.exceptions.InvalidPasswordError"**
```bash
# Check .env credentials match database setup
```

**"ollama.ResponseError: model not found"**
```bash
ollama pull llama3.1:8b
```

**"confidence scores all low"**
- This is a known issue - see roadmap in README
- Retrieval score variance affects confidence calculation
- Answers may still be correct even with low confidence
