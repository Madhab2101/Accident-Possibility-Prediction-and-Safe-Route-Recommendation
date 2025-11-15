
@echo off
echo ===============================================
echo 🚗 Downloading India Road Accident Dataset from Kaggle
echo ===============================================
mkdir data\raw 2>nul
kaggle datasets download -d data125661/india-road-accident-dataset -p data\raw --unzip
echo ✅ Download complete! Files are now in data\raw
pause
