============================
LOCAL RUN (Windows)
============================
1️⃣ Unzip this folder into your project root.
2️⃣ Run `setup_windows.bat` to create venv and install all deps.
3️⃣ Run `data\download_kaggle.bat` to fetch India Road Accident dataset.
4️⃣ Run:
   > .venv\Scripts\activate
   > python data\generate_bangalore_dataset.py
   This will generate real dataset with live weather & traffic.
5️⃣ Train your model:
   > python backend\app\ml_model.py train
6️⃣ Start backend and frontend:
   > start_all.bat
7️⃣ Open http://localhost:3000 to use dashboard.
