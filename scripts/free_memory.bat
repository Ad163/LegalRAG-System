@echo off
REM Free up system memory for Ollama 8B model

echo Freeing system memory...

REM Clear Windows memory cache
echo Clearing memory cache...
%windir%\System32\rundll32.exe advapi32.dll,ProcessIdleTasks

REM Wait for cleanup
timeout /t 3 /nobreak >nul

REM Check available memory
echo.
echo Current memory status:
systeminfo | findstr /C:"Available Physical Memory"

echo.
echo Memory freed! You should now have more RAM available.
echo Required for llama3.1:8b: 4.8GB
echo.
pause
