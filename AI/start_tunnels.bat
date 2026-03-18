@echo off
echo Starting Service A Tunnel (gRPC)...
start "Ngrok A (gRPC)" ngrok.exe start --config=ngrok-a.yml --all

echo Starting Service B Tunnel (HTTP)...
start "Ngrok B (HTTP)" ngrok.exe start --config=ngrok-b.yml --all

echo.
echo ========================================================
echo [Service A] gRPC Address: https://inger-sacred-diffusedly.ngrok-free.dev
echo [Service B] HTTP Address: https://dino-granulocytic-lyda.ngrok-free.dev
echo ========================================================
echo Tunnels are running in background windows. Do not close them!
pause
