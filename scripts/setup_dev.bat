@echo off 
echo Setting up development environment... 
python -m venv venv 
call venv\Scripts\activate 
pip install --upgrade pip 
pip install -r requirements.txt 
copy .env.example .env 
echo Development environment ready! 
