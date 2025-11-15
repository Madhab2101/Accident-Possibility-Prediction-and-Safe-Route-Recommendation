@echo off
echo Creating venv and installing deps...
python -m venv .venv
call .venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r backend/requirements.txt
pip install -r data\requirements-generator.txt
pushd frontend
if exist node_modules ( echo node_modules exists ) else ( npm install )
popd
echo Done. Activate venv: .venv\Scripts\activate.bat
pause
