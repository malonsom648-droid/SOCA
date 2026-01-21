import os
import pandas as pd
import sys
import glob

# Constants
FOLDER_NAME = "Methanol SLCA"
OUTPUT_FILE = "Social_Matrix_Results.xlsx"
RISK_COLS = ["VHR", "HR", "MR", "LR", "VLR", "ND"]


def find_header_row(df):
    for i, row in df.iterrows():
        row_str = row.astype(str).str.lower().tolist()
        if any("activity" in s for s in row_str) and any("raw" in s for s in row_str):
            return i
    return -1


def parse_val_and_unit(v):
    if pd.isna(v):
        return 0.0, ""

    s = str(v).strip()
    if not s:
        return 0.0, ""

    unit = ""
    if "[" in s and "]" in s:
        unit = s[s.find("[") + 1 : s.find("]")]
        s = s[: s.find("[")].strip()

    s = s.replace("\u00a0", "").replace(" ", "")

    if "," in s and "." in s:
        s = s.replace(".", "")
        s = s.replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")

    try:
        val = float(s)
    except (ValueError, TypeError):
        val = 0.0

    return val, unit


def print_table_with_lines(df):
    col_widths = {
        col: max(len(col), df[col].astype(str).map(len).max()) for col in df.columns
    }

    def sep():
        return "+" + "+".join("-" * (col_widths[c] + 2) for c in df.columns) + "+"

    def row(values):
        return (
            "|"
            + "|".join(f" {str(values[c]).ljust(col_widths[c])} " for c in df.columns)
            + "|"
        )

    print(sep())
    print(row({c: c for c in df.columns}))
    print(sep())

    for _, r in df.iterrows():
        print(row(r))

    print(sep())


def generate_matrix(subcategory_filter):
    base_dir = os.getcwd()
    target_dir = os.path.join(base_dir, FOLDER_NAME)

    excel_files = glob.glob(os.path.join(target_dir, "*.xlsx"))
    print(f"Found {len(excel_files)} Excel files.")

    all_data = []

    for fpath in excel_files:
        filename = os.path.basename(fpath)
        file_label = filename.replace(".xlsx", "").replace("Methanol production, ", "")
        print(f"Processing: {filename}")

        df_preview = pd.read_excel(fpath, header=None, nrows=30)
        header_idx = find_header_row(df_preview)
        if header_idx == -1:
            continue

        df = pd.read_excel(fpath, header=header_idx)
        df.columns = [str(c).strip() for c in df.columns]

        col_map = {}
        for c in df.columns:
            cl = c.lower()
            if "raw value" in cl:
                col_map["raw"] = c
            elif "very high" in cl or c == "VHR":
                col_map["VHR"] = c
            elif ("high" in cl and "very" not in cl) or c == "HR":
                col_map["HR"] = c
            elif "medium" in cl or c == "MR":
                col_map["MR"] = c
            elif ("low" in cl and "very" not in cl) or c == "LR":
                col_map["LR"] = c
            elif "very low" in cl or c == "VLR":
                col_map["VLR"] = c
            elif "no data" in cl or c == "ND":
                col_map["ND"] = c

        cols = df.columns.tolist()
        subcat_col = cols[1]
        ind_col = cols[2]

        current_subcat = None

        for _, row in df.iterrows():
            if pd.notna(row[subcat_col]) and str(row[subcat_col]).strip():
                current_subcat = str(row[subcat_col]).strip()

            if (
                not current_subcat
                or subcategory_filter.lower() not in current_subcat.lower()
            ):
                continue

            if pd.isna(row[ind_col]) or not str(row[ind_col]).strip():
                continue

            if len(cols) > 3 and pd.notna(row[cols[3]]) and str(row[cols[3]]).strip():
                continue

            indicator = str(row[ind_col]).strip()
            raw_val, unit = parse_val_and_unit(row.get(col_map.get("raw")))

            row_data = {
                "Indicator (SOCA)": indicator,
                "Raw value": raw_val,
                "Unit": unit,
            }

            for rk in RISK_COLS:
                val = 0.0
                if rk in col_map:
                    val, _ = parse_val_and_unit(row[col_map[rk]])
                row_data[rk] = val * 100.0  # 🔴 EN %

            row_data["File"] = file_label
            all_data.append(row_data)

    df_out = pd.DataFrame(all_data)

    final_cols = [
        "Indicator (SOCA)",
        "Raw value",
        "Unit",
        "VHR",
        "HR",
        "MR",
        "LR",
        "VLR",
        "ND",
        "File",
    ]
    df_out = df_out[final_cols].sort_values("Indicator (SOCA)")

    print("\nRESULTADOS (RIESGOS EN %)\n")
    # Format for display
    df_display = df_out.copy()
    numeric_cols = ["Raw value", "VHR", "HR", "MR", "LR", "VLR", "ND"]
    for col in numeric_cols:
        if col in df_display.columns:
            df_display[col] = df_display[col].apply(
                lambda x: f"{x:.4f}" if isinstance(x, (int, float)) else x
            )

    print_table_with_lines(df_display)

    save = input("¿Guardar en Excel? (y/n): ").strip().lower()
    if save in ["y", "s", "yes", "si"]:
        with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
            df_out.to_excel(writer, index=False, sheet_name="Matrix")
        print(f"Guardado en {OUTPUT_FILE}")


if __name__ == "__main__":
    term = sys.argv[1] if len(sys.argv) > 1 else input("Subcategoría: ")
    generate_matrix(term)
