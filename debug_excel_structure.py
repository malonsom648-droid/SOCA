import pandas as pd
import os

folder = r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\Methanol SLCA"
filename = (
    "Methanol production, biomass gasification  methanol, from biomass  Suiza.xlsx"
)
fpath = os.path.join(folder, filename)

print(f"Reading: {fpath}")

# Read without header to see raw row indices
df_raw = pd.read_excel(fpath, header=None, nrows=10)
print("\n--- RAW (header=None) ---")
print(df_raw)

# print specific cell: Row 5 (index 4), Column E (index 4)
try:
    val = df_raw.iloc[4, 4]
    print(f"\nValue at Index [4, 4] (Row 5, Col E): {val}")
except Exception as e:
    print(f"Could not read index [4, 4]: {e}")


# Try to find header using the logic in gui_matrix.py
def find_header_row(df):
    for i, row in df.iterrows():
        row_str = row.astype(str).str.lower().tolist()
        if any("activity" in s for s in row_str) and any("raw" in s for s in row_str):
            print(f"Found header at row index {i}: {row.tolist()}")
            return i
    return -1


header_idx = find_header_row(df_raw)
print(f"\nDetected Header Index: {header_idx}")

if header_idx != -1:
    df = pd.read_excel(fpath, header=header_idx, nrows=5)
    print("\n--- DataFrame with Header ---")
    print(df.columns.tolist())
    print(f"Columns count: {len(df.columns)}")

    # Check column indices
    for i, col in enumerate(df.columns):
        print(f"Col {i}: {col}")
