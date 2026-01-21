import pandas as pd
import os

folder = r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\Methanol SLCA"
filename = (
    "Methanol production, biomass gasification  methanol, from biomass  Suiza.xlsx"
)
fpath = os.path.join(folder, filename)

print(f"Reading: {fpath}")

# Find header again
df_head = pd.read_excel(fpath, header=None, nrows=20)
header_idx = -1
for i, row in df_head.iterrows():
    row_str = row.astype(str).str.lower().tolist()
    if any("activity" in s for s in row_str) and any("raw" in s for s in row_str):
        header_idx = i
        break

print(f"Header index: {header_idx}")

if header_idx != -1:
    # Read a chunk of data with header
    df = pd.read_excel(fpath, header=header_idx, nrows=50)

    # Let's verify columns again
    print("Columns:", df.columns.tolist())

    # Let's print rows 0 to 20 to see the structure
    # We are looking for "Indicator" rows and subsequent "Process" rows
    # In the screenshot:
    # Indicator: "Living wage, per month"
    # Processes: "synthetic gas production...", "methanol production..."

    # We need to identify which column holds the process name.
    # Usually, the "Activity" or "Indicator" column might be used for hierarchy.
    # In previous debug, 'Activity value' was col E.
    # Let's look at the first few columns.

    print("\n--- First 20 rows ---")
    for i, row in df.head(20).iterrows():
        # Print relevant columns to identify structure
        # Assuming first few columns might contain the hierarchy info
        # Col 0, 1, 2...
        vals = row.tolist()[:6]  # Take first 6 columns
        print(f"Row {i}: {vals}")
