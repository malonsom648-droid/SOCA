import os
import pandas as pd

folder = r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\Methanol SLCA"
files = [f for f in os.listdir(folder) if f.endswith(".xlsx")]

if files:
    fpath = os.path.join(folder, files[0])
    print(f"Reading: {fpath}")
    df = pd.read_excel(fpath, header=None, nrows=50)
    df.to_csv("dump.csv", index=False)
    print("Dumped to dump.csv")
else:
    print("No Excel files found.")
