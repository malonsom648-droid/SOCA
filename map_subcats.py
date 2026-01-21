import os
import glob
import pandas as pd


def find_header_row(df):
    for i, row in df.iterrows():
        row_str = row.astype(str).str.lower().tolist()
        if any("activity" in s for s in row_str) and any("raw" in s for s in row_str):
            return i
    return -1


def main():
    target_dir = "Methanol SLCA"
    if not os.path.exists(target_dir):
        print(f"Directory not found: {target_dir}")
        return

    mapping = {}  # Stakeholder -> Set of Subcategories

    files = glob.glob(os.path.join(target_dir, "*.xlsx"))
    print(f"Scanning {len(files)} files...")

    for fpath in files:
        try:
            df_preview = pd.read_excel(fpath, header=None, nrows=30)
            header_idx = find_header_row(df_preview)
            if header_idx == -1:
                continue

            print(f"File: {os.path.basename(fpath)}, Header Index: {header_idx}")
            df = pd.read_excel(fpath, header=header_idx)
            print(f"Columns: {df.columns.tolist()}")
            # Col 0: Stakeholder, Col 1: Subcategory
            # Verify columns length
            if len(df.columns) < 2:
                print("Not enough columns")
                continue

            # Forward fill to handle merged cells (common in these reports)
            df.iloc[:, 0] = df.iloc[:, 0].ffill()
            df.iloc[:, 1] = df.iloc[:, 1].ffill()

            stk_col = df.columns[0]
            sub_col = df.columns[1]

            # Iterate unique pairs
            pairs = df[[stk_col, sub_col]].dropna().drop_duplicates()

            for _, row in pairs.iterrows():
                stk = str(row[stk_col]).strip()
                sub = str(row[sub_col]).strip()

                # Filter out garbage (e.g. if header text got in)
                if len(stk) < 3 or len(sub) < 3:
                    continue
                if "val" in stk.lower() or "cat" in stk.lower() and len(stk) < 5:
                    continue

                mapping_key = sub
                # Special handling for Health and Safety
                if "health and safety" in sub.lower():
                    if "workers" in stk.lower():
                        mapping_key = "Health and Safety (Workers)"
                    elif "society" in stk.lower() or "local" in stk.lower():
                        mapping_key = "Health and Safety (Society)"

                if stk not in mapping:
                    mapping[stk] = set()
                mapping[stk].add(mapping_key)

        except Exception as e:
            print(f"Error reading {os.path.basename(fpath)}: {e}")

    # Print Result
    print("\n--- Mapping Result ---\n")
    for stk in sorted(mapping.keys()):
        print(f"Stakeholder: {stk}")
        for sub in sorted(mapping[stk]):
            print(f"  - {sub}")
    print("\n----------------------")


if __name__ == "__main__":
    main()
