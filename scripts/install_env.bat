@echo off
cd /d %~dp0..
echo ==== installing CUDA torch ====
.venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
echo ==== installing requirements ====
.venv\Scripts\python.exe -m pip install -r requirements.txt
echo ==== DONE ====
