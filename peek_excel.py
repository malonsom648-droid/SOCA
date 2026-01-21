import os
import pandas as pd

folder = r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\Methanol SLCA"
files = [f for f in os.listdir(folder) if f.endswith(".xlsx")]

if files:
    fpath = os.path.join(folder, files[0])
    print(f"Reading: {fpath}")
    df = pd.read_excel(fpath)
    print("Columns:", df.columns.tolist())
    print("First 5 rows:")
    print(df.head())
else:
    print("No Excel files found.")
