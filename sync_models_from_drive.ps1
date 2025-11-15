# sync_models_from_drive.ps1
$drivePath = "C:\Users\USER\Google Drive\MyDrive\SaferRoute_Models"
$localPath = "D:\Accident Possibility Prediction and Safe Route Recommendation\safer-route-bengaluru-final\backend\app"
if (!(Test-Path $drivePath)) { Write-Host "Drive path not found: $drivePath"; exit 1 }
if (!(Test-Path $localPath)) { New-Item -ItemType Directory -Path $localPath -Force }
Copy-Item -Path (Join-Path $drivePath 'model.bin') -Destination $localPath -Force
Copy-Item -Path (Join-Path $drivePath 'gnn_model_trained.pt') -Destination $localPath -Force
Write-Host "Models copied to $localPath"
