# EchoPoint AI – Garment Team Productivity

Group project for **Intelligent Systems 1** (Transport and Telecommunication Institute, 2026).
Author: Arman Nayem Hasan (ST91574)

EchoPoint AI predicts whether a garment production team will reach its daily productivity target
and how productive it will be. A line manager logs in to the desktop app, enters the plan for a team
and sees the risk before the shift starts, or loads a whole plan as a CSV file.

![Classifier comparison](figures/10_classifier_comparison.png)

## Results

| Task | Best model | Test result |
|---|---|---|
| Will the team meet the target? (classification) | Random Forest | accuracy 0.822, F1 0.882, ROC-AUC 0.880 |
| Actual productivity (regression) | Random Forest | MAE 0.073 (baseline 0.098), R² 0.49 |
| Work profiles (clustering) | K-Means, k = 4 | standard sewing 86 % met, finishing 60 % |

Algorithms compared: Logistic Regression, Decision Tree, Random Forest, AdaBoost, XGBoost,
MLP neural network, Linear Regression and K-Means. Details are in the notebook and the report.

## Project structure

```
EchoPoint-AI/
├── notebook/EchoPoint_AI_ST91574.ipynb   all analysis: EDA, models, experiments, clustering
├── app/echopoint_app.py                  desktop app (Tkinter UI)
├── app/auth.py                           log in, sign up, password reset (SQLite)
├── app/predictor.py                      loads the saved models and predicts
├── app/features.py                       data preparation used by the app
├── data/garment.csv                      original UCI data
├── data/clean_garment.csv                cleaned data (written by the notebook)
├── models/                               saved models + metadata.json (written by the notebook)
├── figures/                              all charts (written by the notebook)
├── report/                               project report (DOCX + PDF)
└── presentation/                         slides (PPTX + PDF)
```

## How to run (VS Code)

1. Open the `EchoPoint-AI` folder in VS Code and install the *Python* and *Jupyter* extensions.
2. Create a virtual environment with Python 3.12 and install the packages:

   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Notebook:** open `notebook/EchoPoint_AI_ST91574.ipynb`, choose the `.venv` kernel and *Run All*.
   It also runs in Google Colab (upload the notebook and `data/garment.csv`, or it downloads the data from UCI).
4. **Desktop app:** press **F5** (launch configuration *EchoPoint AI – desktop app*) or run

   ```powershell
   python app/echopoint_app.py
   ```

   Choose **Create account**, save the recovery code shown on screen and log in.
   Pages: Welcome, Prediction, Historical data, Batch prediction, Model results, Work profiles.
   Use **Forgot password?** with your email and the saved code; a reset gives a new code and ends older sessions.
   Accounts are stored locally in `.local/accounts.sqlite3` (salted PBKDF2 password hashes).

![Prediction page](figures/app/app_prediction.png)

## Data

[Productivity Prediction of Garment Employees](https://doi.org/10.24432/C51S6D), UCI Machine Learning Repository,
1197 records, January – March 2015, licence CC BY 4.0.
