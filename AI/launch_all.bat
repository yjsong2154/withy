@echo off
set PYTHONIOENCODING=utf-8
echo ========================================================
echo       S14P11A107 Integrated Launch System
echo ========================================================

:: Conda 'base' 환경 활성화
call "C:\Users\SSAFY\miniforge3\Scripts\activate.bat" base

:: 1. 로그 폴더 생성
if not exist "logs" mkdir "logs"
if not exist "logs\vllm_a" mkdir "logs\vllm_a"
if not exist "logs\vllm_b" mkdir "logs\vllm_b"
if not exist "logs\service_a" mkdir "logs\service_a"
if not exist "logs\service_b" mkdir "logs\service_b"
if not exist "logs\ngrok_a" mkdir "logs\ngrok_a"
if not exist "logs\ngrok_b" mkdir "logs\ngrok_b"

:: 0-A. vLLM Engine A 실행 (로그: logs/vllm_a/vllm_a.log)
echo [1/6] Starting vLLM Engine A (Slang Filter)...
start "vLLM A" cmd /c "python -u service_a/src/vllm_runner.py 2>&1 | python timestamp_logger.py > logs\vllm_a\vllm_a.log 2>&1"

:: 0-B. vLLM Engine B 실행 (로그: logs/vllm_b/vllm_b.log)
echo [2/6] Starting vLLM Engine B (Spoiler Check)...
start "vLLM B" cmd /c "python -u service_b/src/vllm_runner.py 2>&1 | python timestamp_logger.py > logs\vllm_b\vllm_b.log 2>&1"

:: 2. Service A 실행 (로그: logs/service_a/service_a.log)
echo [3/6] Starting Service A (gRPC)...
start "Service A" cmd /c "python -u service_a/src/main.py 2>&1 | python timestamp_logger.py > logs\service_a\service_a.log 2>&1"

:: 3. Service B 실행 (로그: logs/service_b/service_b.log)
echo [4/6] Starting Service B (HTTP)...
start "Service B" cmd /c "python -u service_b/src/main.py 2>&1 | python timestamp_logger.py > logs\service_b\service_b.log 2>&1"

:: 4. Ngrok Tunnel A 실행 (로그: logs/ngrok_a/ngrok_a.log)
echo [5/6] Starting Ngrok A (gRPC Tunnel)...
start "Ngrok A" cmd /c "ngrok.exe start --config=ngrok-a.yml --all --log=stdout 2>&1 | python timestamp_logger.py > logs\ngrok_a\ngrok_a.log 2>&1"

:: 5. Ngrok Tunnel B 실행 (로그: logs/ngrok_b/ngrok_b.log)
echo [6/6] Starting Ngrok B (HTTP Tunnel)...
start "Ngrok B" cmd /c "ngrok.exe start --config=ngrok-b.yml --all --log=stdout 2>&1 | python timestamp_logger.py > logs\ngrok_b\ngrok_b.log 2>&1"

echo.
echo ========================================================
echo  All Systems Operational!
echo   Logs are being saved to the 'logs' subfolders with Timestamps.
echo.
echo  [Service A] gRPC: https://inger-sacred-diffusedly.ngrok-free.dev
echo  [Service B] HTTP: https://dino-granulocytic-lyda.ngrok-free.dev
echo ========================================================
echo  Do not close the opened windows (they are running the processes).
pause
