============================
COLAB TRAINING GUIDE
============================
1️⃣ Upload the whole project to Google Drive.
2️⃣ Open notebooks/Train_SaferRoute_Models.ipynb in Colab.
3️⃣ Run all cells to train XGBoost and GNN models using GPU.
4️⃣ After training, models are saved to:
    /MyDrive/SaferRoute_Models/
5️⃣ In Windows, run:
    > .\sync_models_from_drive.ps1
   to copy them back to backend/app/
