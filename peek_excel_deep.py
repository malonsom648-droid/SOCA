import os
import pandas as pd

folder = r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\Methanol SLCA"
files = [f for f in os.listdir(folder) if f.endswith(".xlsx")]

if files:
    fpath = os.path.join(folder, files[0])
    print(f"Reading: {fpath}")
    # Read without header to see raw grid
    df = pd.read_excel(fpath, header=None, nrows=20)
    print(df.to_string())
else:
    print("No Excel files found.")
