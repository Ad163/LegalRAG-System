@echo off
echo ============================================
echo  LegalRAG Project Structure Setup
echo  Production-Grade Legal RAG System
echo ============================================
echo.

REM Create main project directory
echo Creating main project directory...
mkdir LegalRAG-System
cd LegalRAG-System

REM Create documentation folders
echo Creating documentation structure...
mkdir docs
mkdir docs\images
mkdir docs\diagrams

REM Create source code folders
echo Creating source code structure...
mkdir src
mkdir src\ingestion
mkdir src\normalization
mkdir src\chunking
mkdir src\retrieval
mkdir src\generation
mkdir src\evaluation
mkdir src\audit
mkdir src\utils

REM Create API folders
echo Creating API structure...
mkdir api
mkdir api\routes
mkdir api\schemas
mkdir api\middleware

REM Create test folders
echo Creating test structure...
mkdir tests
mkdir tests\unit
mkdir tests\integration
mkdir tests\fixtures

REM Create data folders
echo Creating data structure...
mkdir data
mkdir data\sample
mkdir data\processed
mkdir data\raw
mkdir data\embeddings

REM Create scripts folder
echo Creating scripts folder...
mkdir scripts

REM Create deployment folders
echo Creating deployment structure...
mkdir docker
mkdir .github
mkdir .github\workflows

REM Create configuration folder
echo Creating config folder...
mkdir config

REM ============================================
REM Create Python __init__.py files
REM ============================================
echo Creating Python package files...

echo. > src\__init__.py
echo. > src\ingestion\__init__.py
echo. > src\normalization\__init__.py
echo. > src\chunking\__init__.py
echo. > src\retrieval\__init__.py
echo. > src\generation\__init__.py
echo. > src\evaluation\__init__.py
echo. > src\audit\__init__.py
echo. > src\utils\__init__.py
echo. > api\__init__.py
echo. > api\routes\__init__.py
echo. > api\schemas\__init__.py
echo. > api\middleware\__init__.py
echo. > tests\__init__.py

REM ============================================
REM Create Core Python Files
REM ============================================
echo Creating core Python files...

REM Main API file
echo # LegalRAG API Entry Point > api\main.py
echo from fastapi import FastAPI >> api\main.py
echo from fastapi.middleware.cors import CORSMiddleware >> api\main.py
echo. >> api\main.py
echo app = FastAPI( >> api\main.py
echo     title="LegalRAG API", >> api\main.py
echo     description="Production-Grade Legal RAG System", >> api\main.py
echo     version="0.1.0" >> api\main.py
echo ) >> api\main.py
echo. >> api\main.py
echo @app.get("/health") >> api\main.py
echo async def health_check(): >> api\main.py
echo     return {"status": "healthy", "version": "0.1.0"} >> api\main.py

REM Ingestion module
echo # Document Ingestion Module > src\ingestion\ingestion.py
echo """Handle document upload, validation, and initial processing.""" >> src\ingestion\ingestion.py
echo. >> src\ingestion\ingestion.py
echo class DocumentIngestion: >> src\ingestion\ingestion.py
echo     def __init__(self): >> src\ingestion\ingestion.py
echo         pass >> src\ingestion\ingestion.py

REM Normalization module
echo # Document Normalization Module > src\normalization\normalizer.py
echo """Convert documents to canonical JSON format.""" >> src\normalization\normalizer.py
echo. >> src\normalization\normalizer.py
echo class DocumentNormalizer: >> src\normalization\normalizer.py
echo     def __init__(self): >> src\normalization\normalizer.py
echo         pass >> src\normalization\normalizer.py

REM Chunking module
echo # Semantic Chunking Module > src\chunking\chunker.py
echo """Legal-domain semantic chunking engine.""" >> src\chunking\chunker.py
echo. >> src\chunking\chunker.py
echo class LegalChunker: >> src\chunking\chunker.py
echo     def __init__(self): >> src\chunking\chunker.py
echo         pass >> src\chunking\chunker.py

REM Retrieval module
echo # Hybrid Retrieval Module > src\retrieval\retriever.py
echo """Hybrid retrieval engine: metadata + BM25 + vector.""" >> src\retrieval\retriever.py
echo. >> src\retrieval\retriever.py
echo class HybridRetriever: >> src\retrieval\retriever.py
echo     def __init__(self): >> src\retrieval\retriever.py
echo         pass >> src\retrieval\retriever.py

REM Generation module
echo # Grounded Generation Module > src\generation\generator.py
echo """Evidence-only generation with LLM constraints.""" >> src\generation\generator.py
echo. >> src\generation\generator.py
echo class GroundedGenerator: >> src\generation\generator.py
echo     def __init__(self): >> src\generation\generator.py
echo         pass >> src\generation\generator.py

REM Evaluation module
echo # Evaluation Module > src\evaluation\evaluator.py
echo """Evaluation framework for RAG system.""" >> src\evaluation\evaluator.py
echo. >> src\evaluation\evaluator.py
echo class RAGEvaluator: >> src\evaluation\evaluator.py
echo     def __init__(self): >> src\evaluation\evaluator.py
echo         pass >> src\evaluation\evaluator.py

REM Audit module
echo # Audit & Traceability Module > src\audit\audit_logger.py
echo """Audit logging and traceability system.""" >> src\audit\audit_logger.py
echo. >> src\audit\audit_logger.py
echo class AuditLogger: >> src\audit\audit_logger.py
echo     def __init__(self): >> src\audit\audit_logger.py
echo         pass >> src\audit\audit_logger.py

REM ============================================
REM Create Configuration Files
REM ============================================
echo Creating configuration files...

REM .env.example
echo # Database Configuration > .env.example
echo POSTGRES_HOST=localhost >> .env.example
echo POSTGRES_PORT=5432 >> .env.example
echo POSTGRES_DB=legalrag >> .env.example
echo POSTGRES_USER=legalrag_user >> .env.example
echo POSTGRES_PASSWORD=change_me_in_production >> .env.example
echo. >> .env.example
echo # API Configuration >> .env.example
echo API_HOST=0.0.0.0 >> .env.example
echo API_PORT=8000 >> .env.example
echo API_RELOAD=true >> .env.example
echo. >> .env.example
echo # LLM Configuration (Optional) >> .env.example
echo OPENAI_API_KEY=sk-your-key-here >> .env.example
echo OPENAI_MODEL=gpt-4-turbo-preview >> .env.example
echo. >> .env.example
echo # Embedding Configuration >> .env.example
echo EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2 >> .env.example
echo EMBEDDING_DEVICE=cpu >> .env.example
echo. >> .env.example
echo # Retrieval Configuration >> .env.example
echo RETRIEVAL_TOP_K=10 >> .env.example
echo RETRIEVAL_CONFIDENCE_THRESHOLD=0.75 >> .env.example
echo RERANK_TOP_K=5 >> .env.example
echo. >> .env.example
echo # Application Settings >> .env.example
echo LOG_LEVEL=INFO >> .env.example
echo ENABLE_AUDIT_LOGGING=true >> .env.example

REM requirements.txt
echo # Core API > requirements.txt
echo fastapi==0.109.0 >> requirements.txt
echo uvicorn[standard]==0.27.0 >> requirements.txt
echo pydantic==2.5.3 >> requirements.txt
echo pydantic-settings==2.1.0 >> requirements.txt
echo python-dotenv==1.0.0 >> requirements.txt
echo. >> requirements.txt
echo # Database >> requirements.txt
echo psycopg2-binary==2.9.9 >> requirements.txt
echo pgvector==0.2.4 >> requirements.txt
echo sqlalchemy==2.0.25 >> requirements.txt
echo alembic==1.13.1 >> requirements.txt
echo. >> requirements.txt
echo # ML/NLP >> requirements.txt
echo sentence-transformers==2.3.1 >> requirements.txt
echo transformers==4.37.2 >> requirements.txt
echo torch==2.1.2 >> requirements.txt
echo numpy==1.26.3 >> requirements.txt
echo. >> requirements.txt
echo # Retrieval >> requirements.txt
echo rank-bm25==0.2.2 >> requirements.txt
echo. >> requirements.txt
echo # Document Processing >> requirements.txt
echo PyPDF2==3.0.1 >> requirements.txt
echo python-docx==1.1.0 >> requirements.txt
echo pdfplumber==0.10.3 >> requirements.txt
echo. >> requirements.txt
echo # LLM (Optional) >> requirements.txt
echo openai==1.10.0 >> requirements.txt
echo. >> requirements.txt
echo # Utilities >> requirements.txt
echo httpx==0.26.0 >> requirements.txt
echo pytest==7.4.4 >> requirements.txt
echo pytest-asyncio==0.23.3 >> requirements.txt
echo python-multipart==0.0.6 >> requirements.txt

REM .gitignore
echo # Python > .gitignore
echo __pycache__/ >> .gitignore
echo *.py[cod] >> .gitignore
echo *$py.class >> .gitignore
echo *.so >> .gitignore
echo .Python >> .gitignore
echo. >> .gitignore
echo # Virtual Environment >> .gitignore
echo venv/ >> .gitignore
echo env/ >> .gitignore
echo ENV/ >> .gitignore
echo. >> .gitignore
echo # Environment Variables >> .gitignore
echo .env >> .gitignore
echo .env.local >> .gitignore
echo. >> .gitignore
echo # IDEs >> .gitignore
echo .vscode/ >> .gitignore
echo .idea/ >> .gitignore
echo *.swp >> .gitignore
echo *.swo >> .gitignore
echo. >> .gitignore
echo # Data >> .gitignore
echo data/raw/* >> .gitignore
echo data/processed/* >> .gitignore
echo data/embeddings/* >> .gitignore
echo !data/sample/.gitkeep >> .gitignore
echo. >> .gitignore
echo # Logs >> .gitignore
echo *.log >> .gitignore
echo logs/ >> .gitignore
echo. >> .gitignore
echo # Database >> .gitignore
echo *.db >> .gitignore
echo *.sqlite >> .gitignore
echo. >> .gitignore
echo # Testing >> .gitignore
echo .pytest_cache/ >> .gitignore
echo .coverage >> .gitignore
echo htmlcov/ >> .gitignore
echo. >> .gitignore
echo # OS >> .gitignore
echo .DS_Store >> .gitignore
echo Thumbs.db >> .gitignore

REM Dockerfile
echo # Production Dockerfile > Dockerfile
echo FROM python:3.11-slim >> Dockerfile
echo. >> Dockerfile
echo WORKDIR /app >> Dockerfile
echo. >> Dockerfile
echo COPY requirements.txt . >> Dockerfile
echo RUN pip install --no-cache-dir -r requirements.txt >> Dockerfile
echo. >> Dockerfile
echo COPY . . >> Dockerfile
echo. >> Dockerfile
echo EXPOSE 8000 >> Dockerfile
echo. >> Dockerfile
echo CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"] >> Dockerfile

REM docker-compose.yml
echo version: '3.8' > docker-compose.yml
echo. >> docker-compose.yml
echo services: >> docker-compose.yml
echo   postgres: >> docker-compose.yml
echo     image: pgvector/pgvector:pg16 >> docker-compose.yml
echo     environment: >> docker-compose.yml
echo       POSTGRES_DB: legalrag >> docker-compose.yml
echo       POSTGRES_USER: legalrag_user >> docker-compose.yml
echo       POSTGRES_PASSWORD: legalrag_password >> docker-compose.yml
echo     ports: >> docker-compose.yml
echo       - "5432:5432" >> docker-compose.yml
echo     volumes: >> docker-compose.yml
echo       - postgres_data:/var/lib/postgresql/data >> docker-compose.yml
echo. >> docker-compose.yml
echo   api: >> docker-compose.yml
echo     build: . >> docker-compose.yml
echo     ports: >> docker-compose.yml
echo       - "8000:8000" >> docker-compose.yml
echo     environment: >> docker-compose.yml
echo       - POSTGRES_HOST=postgres >> docker-compose.yml
echo     depends_on: >> docker-compose.yml
echo       - postgres >> docker-compose.yml
echo     volumes: >> docker-compose.yml
echo       - .:/app >> docker-compose.yml
echo. >> docker-compose.yml
echo volumes: >> docker-compose.yml
echo   postgres_data: >> docker-compose.yml

REM ============================================
REM Create Documentation Files
REM ============================================
echo Creating documentation files...

REM Main README
echo # LegalRAG: Production-Grade RAG System for Legal/Compliance Domains > README.md
echo. >> README.md
echo ^> **Zero-hallucination architecture. Citation-backed responses only. Built for regulated domains where accuracy = liability.** >> README.md
echo. >> README.md
echo [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT) >> README.md
echo [![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/) >> README.md
echo. >> README.md
echo ## Quick Start >> README.md
echo. >> README.md
echo ```bash >> README.md
echo # Clone the repository >> README.md
echo git clone https://github.com/Ad163/LegalRAG-System.git >> README.md
echo cd LegalRAG-System >> README.md
echo. >> README.md
echo # Create virtual environment >> README.md
echo python -m venv venv >> README.md
echo venv\Scripts\activate  # Windows >> README.md
echo. >> README.md
echo # Install dependencies >> README.md
echo pip install -r requirements.txt >> README.md
echo. >> README.md
echo # Copy environment variables >> README.md
echo copy .env.example .env >> README.md
echo. >> README.md
echo # Start the system >> README.md
echo uvicorn api.main:app --reload >> README.md
echo ``` >> README.md
echo. >> README.md
echo ## Project Status >> README.md
echo. >> README.md
echo **Current Phase:** Architecture ^& Core Implementation >> README.md
echo. >> README.md
echo - [x] System design complete >> README.md
echo - [x] Project structure initialized >> README.md
echo - [ ] Data ingestion module (In Progress) >> README.md
echo - [ ] Chunking engine (Next) >> README.md
echo - [ ] Retrieval implementation >> README.md
echo - [ ] Evaluation suite >> README.md
echo. >> README.md
echo ## Documentation >> README.md
echo. >> README.md
echo - [Architecture](docs/architecture.md) - System design rationale >> README.md
echo - [SOP](docs/sop.md) - Build and operate guide >> README.md
echo - [Threat Model](docs/threat-model.md) - Security and compliance >> README.md
echo - [Evaluation](docs/evaluation.md) - Testing approach >> README.md

REM Create empty doc files
echo # Architecture Documentation > docs\architecture.md
echo # Standard Operating Procedure > docs\sop.md
echo # Threat Model > docs\threat-model.md
echo # Evaluation Methodology > docs\evaluation.md
echo # Design Decisions > docs\design-decisions.md

REM Create .gitkeep files for empty directories
echo. > data\sample\.gitkeep
echo. > data\raw\.gitkeep
echo. > data\processed\.gitkeep
echo. > data\embeddings\.gitkeep
echo. > tests\fixtures\.gitkeep

REM ============================================
REM Create Helper Scripts
REM ============================================
echo Creating helper scripts...

REM Setup script
echo @echo off > scripts\setup_dev.bat
echo echo Setting up development environment... >> scripts\setup_dev.bat
echo python -m venv venv >> scripts\setup_dev.bat
echo call venv\Scripts\activate >> scripts\setup_dev.bat
echo pip install --upgrade pip >> scripts\setup_dev.bat
echo pip install -r requirements.txt >> scripts\setup_dev.bat
echo copy .env.example .env >> scripts\setup_dev.bat
echo echo Development environment ready! >> scripts\setup_dev.bat

REM Run tests script
echo @echo off > scripts\run_tests.bat
echo call venv\Scripts\activate >> scripts\run_tests.bat
echo pytest tests/ -v >> scripts\run_tests.bat

REM Start API script
echo @echo off > scripts\start_api.bat
echo call venv\Scripts\activate >> scripts\start_api.bat
echo uvicorn api.main:app --reload --host 0.0.0.0 --port 8000 >> scripts\start_api.bat

REM ============================================
REM Create GitHub Actions Workflow
REM ============================================
echo name: Tests > .github\workflows\tests.yml
echo. >> .github\workflows\tests.yml
echo "on:" >> .github\workflows\tests.yml
echo   push: >> .github\workflows\tests.yml
echo     branches: [ main, develop ] >> .github\workflows\tests.yml
echo   pull_request: >> .github\workflows\tests.yml
echo     branches: [ main ] >> .github\workflows\tests.yml
echo. >> .github\workflows\tests.yml
echo jobs: >> .github\workflows\tests.yml
echo   test: >> .github\workflows\tests.yml
echo     runs-on: ubuntu-latest >> .github\workflows\tests.yml
echo     steps: >> .github\workflows\tests.yml
echo     - uses: actions/checkout@v3 >> .github\workflows\tests.yml
echo     - name: Set up Python >> .github\workflows\tests.yml
echo       uses: actions/setup-python@v4 >> .github\workflows\tests.yml
echo       with: >> .github\workflows\tests.yml
echo         python-version: '3.11' >> .github\workflows\tests.yml
echo     - name: Install dependencies >> .github\workflows\tests.yml
echo       run: pip install -r requirements.txt >> .github\workflows\tests.yml
echo     - name: Run tests >> .github\workflows\tests.yml
echo       run: pytest tests/ -v >> .github\workflows\tests.yml

REM ============================================
REM Final Summary
REM ============================================
echo.
echo ============================================
echo  Project Setup Complete!
echo ============================================
echo.
echo Project structure created successfully.
echo.
echo Next steps:
echo 1. cd LegalRAG-System
echo 2. Run: scripts\setup_dev.bat
echo 3. Edit .env with your configuration
echo 4. Start coding!
echo.
echo To start the API:
echo   scripts\start_api.bat
echo.
echo To run tests:
echo   scripts\run_tests.bat
echo.
echo ============================================
pause
