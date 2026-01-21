import os
import glob
import pandas as pd
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import re

# Constants
DEFAULT_FOLDER_NAME = "Methanol SLCA"
DEFAULT_OUTPUT_FILE = "Social_Matrix_Results.xlsx"
RISK_COLS = ["VHR", "HR", "MR", "LR", "VLR", "ND"]

STAKEHOLDER_GROUPS = {
    "Children": [
        "Children welfare",
        "Education",
        "Health and Safety (Children)",
    ],
    "Consumer": [
        "Consumer protection",
        "Fair competition",
    ],
    "Local Community": [
        "Access to immaterial resources",
        "Access to material resources",
        "Environmental footprints",
        "GHG footprints",
        "Respect of indigenous rights",
        "Secure living conditions",
    ],
    "Society": [
        "Access to immaterial resources",
        "Censorship and Oppression",
        "Contribution to economic development",
        "Corruption",
        "Education and upskilling opportunities",
        "Ethical treatment of animals",
        "Gender equality and empowerment",
        "Governance",
        "Health and Safety (Society)",
        "Local employment",
        "Migration",
        "Nature",
        "Poverty alleviation",
        "Promoting social responsibility",
        "Safe and healthy living conditions",
        "Secure living conditions",
        "Technology development",
    ],
    "Workers": [
        "Child labour",
        "Children welfare",
        "Discrimination",
        "Fair salary",
        "Forced labour",
        "Freedom of association and collective bargaining",
        "Health and Safety (Workers)",
        "Social benefits, legal issues",
        "Working time",
    ],
}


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

    # Regex: Capture leading digits/dots/commas/spaces/nbsp
    # Stops at the first character that isn't one of those (e.g. letters in "work hours")
    match = re.match(r"^([\d.,\u00a0 ]+)", s)
    if match:
        s = match.group(1)

    s = s.replace("\u00a0", "").replace(" ", "")

    if "," in s and "." in s:
        s = s.replace(".", "")
        s = s.replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")

    try:
        val = float(s)
    except ValueError:
        val = 0.0

    return val, unit


class MatrixApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Social Matrix Generator")
        self.root.geometry("1200x700")

        # Variables
        # Use script directory to be robust against different CWD
        script_dir = os.path.dirname(os.path.abspath(__file__))
        default_path = os.path.join(script_dir, DEFAULT_FOLDER_NAME)

        self.folder_path = tk.StringVar(value=default_path)
        self.subcategory = tk.StringVar()
        self.df_result = None

        # Layout
        self.create_widgets()

    def create_widgets(self):
        # Top Frame: Controls
        top_frame = ttk.Frame(self.root, padding=10)
        top_frame.pack(fill="x")

        # Folder Selection
        ttk.Label(top_frame, text="Carpeta de Archivos:").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Entry(top_frame, textvariable=self.folder_path, width=60).grid(
            row=0, column=1, padx=5, sticky="ew"
        )
        ttk.Button(top_frame, text="Seleccionar", command=self.select_folder).grid(
            row=0, column=2, padx=5
        )

        # Subcategory Filter
        ttk.Label(top_frame, text="Subcategoría (filtro):").grid(
            row=1, column=0, sticky="w", pady=5
        )

        # Menubutton for multi-select
        self.mb_subcat = ttk.Menubutton(
            top_frame, text="Seleccionar Subcategorías...", direction="flush"
        )
        self.mb_subcat.grid(row=1, column=1, padx=5, sticky="ew")

        self.menu_subcat = tk.Menu(self.mb_subcat, tearoff=0)
        self.mb_subcat.configure(menu=self.menu_subcat)

        # Store vars
        self.subcat_vars = {}

        for i, (stakeholder, categories) in enumerate(STAKEHOLDER_GROUPS.items()):
            # Add Separator/Header
            if i > 0:
                self.menu_subcat.add_separator()
            self.menu_subcat.add_command(
                label=f"--- {stakeholder} ---", state="disabled"
            )

            for cat in categories:
                # Share variable if category appears in multiple groups (e.g. Children welfare)
                if cat not in self.subcat_vars:
                    self.subcat_vars[cat] = tk.BooleanVar(value=False)

                var = self.subcat_vars[cat]
                self.menu_subcat.add_checkbutton(
                    label=cat, variable=var, onvalue=True, offvalue=False
                )

        # Generate Button
        ttk.Button(
            top_frame, text="Generar Matriz", command=self.start_generation
        ).grid(row=1, column=2, padx=5)

        top_frame.columnconfigure(1, weight=1)

        # Middle Frame: Results
        middle_frame = ttk.Frame(self.root, padding=10)
        middle_frame.pack(fill="both", expand=True)

        columns = [
            "Indicator (SOCA)",
            "Activity value (work hours)",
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
        self.tree = ttk.Treeview(middle_frame, columns=columns, show="headings")

        # Define headings and column properties
        for col in columns:
            self.tree.heading(col, text=col)
            width = 100
            if col == "Indicator (SOCA)":
                width = 300
            elif col == "File":
                width = 200
            elif col == "Unit":
                width = 80
            elif col == "Activity value (work hours)":
                width = 120
            else:
                width = 60
            self.tree.column(
                col, width=width, anchor="center" if col != "Indicator (SOCA)" else "w"
            )

        # Scrollbars
        vsb = ttk.Scrollbar(middle_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(middle_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        middle_frame.rowconfigure(0, weight=1)
        middle_frame.columnconfigure(0, weight=1)

        # Bottom Frame: Actions
        bottom_frame = ttk.Frame(self.root, padding=10)
        bottom_frame.pack(fill="x")

        self.btn_save = ttk.Button(
            bottom_frame,
            text="Guardar en Excel",
            command=self.save_excel,
            state="disabled",
        )
        self.btn_save.pack(side="right", padx=5)

        self.status_label = ttk.Label(bottom_frame, text="Listo.")
        self.status_label.pack(side="left", padx=5)

        self.progress = ttk.Progressbar(
            bottom_frame, orient="horizontal", mode="indeterminate"
        )
        # dynamic pack when needed

    def select_folder(self):
        folder = filedialog.askdirectory(initialdir=self.folder_path.get())
        if folder:
            self.folder_path.set(folder)

    def start_generation(self):
        target_dir = self.folder_path.get()
        if not os.path.isdir(target_dir):
            messagebox.showerror("Error", f"La carpeta no existe:\n{target_dir}")
            return

        print(f"DEBUG: Processing folder: {target_dir}")

        # Get selected subcategories
        selected_subcats = [cat for cat, var in self.subcat_vars.items() if var.get()]
        print(f"DEBUG: Selected subcats: {selected_subcats}")

        # Disable buttons, show progress
        self.toggle_ui(False)
        self.status_label.config(text="Procesando archivos...")
        self.progress.pack(side="left", padx=10, fill="x", expand=True)
        self.progress.start(10)

        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Run in thread
        threading.Thread(
            target=self.generate_matrix_thread,
            args=(target_dir, selected_subcats),
            daemon=True,
        ).start()

    def generate_matrix_thread(self, target_dir, selected_subcats):
        try:
            excel_files = glob.glob(os.path.join(target_dir, "*.xlsx"))
            print(f"DEBUG: Found {len(excel_files)} excel files")
            if not excel_files:
                self.root.after(
                    0,
                    lambda: self.finish_generation(
                        None, "No se encontraron archivos Excel en la carpeta."
                    ),
                )
                return

            # Convert to lower set for easier matching if we want case-insensitive,
            # or just keep as is. Let's keep as is but matching carefully.
            # If nothing selected, treat as "All".
            filter_active = len(selected_subcats) > 0

            # Hierarchical data structure: List of root items (Indicators), each with a 'children' list
            all_root_items = []

            for fpath in excel_files:
                filename = os.path.basename(fpath)
                file_label = filename.replace(".xlsx", "").replace(
                    "Methanol production, ", ""
                )

                try:
                    df_preview = pd.read_excel(fpath, header=None, nrows=30)
                    header_idx = find_header_row(df_preview)
                    if header_idx == -1:
                        print(f"DEBUG: Could not find header in {filename}")
                        continue

                    df = pd.read_excel(fpath, header=header_idx)
                    df.columns = [str(c).strip() for c in df.columns]

                    col_map = {}
                    raw_col_idx = -1
                    for idx, c in enumerate(df.columns):
                        cl = c.lower()
                        if "raw value" in cl:
                            col_map["raw"] = c
                            raw_col_idx = idx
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

                    if raw_col_idx > 0:
                        col_map["activity"] = df.columns[raw_col_idx - 1]

                    if len(df.columns) < 4:
                        print(f"DEBUG: Not enough columns in {filename}")
                        continue

                    cols = df.columns.tolist()
                    # Assumption:
                    # Col 0: Stakeholder
                    # Col 1: Subcategory
                    # Col 2: Indicator
                    # Col 3: Process

                    stk_col = cols[0]
                    subcat_col = cols[1]
                    ind_col = cols[2]
                    proc_col = cols[3]

                    current_subcat = ""
                    current_stk = ""
                    last_indicator_item = None  # To attach children

                    for _, row in df.iterrows():
                        # Track Stakeholder (if present)
                        if pd.notna(row[stk_col]) and str(row[stk_col]).strip():
                            current_stk = str(row[stk_col]).strip()

                        # Track Category
                        if pd.notna(row[subcat_col]) and str(row[subcat_col]).strip():
                            current_subcat = str(row[subcat_col]).strip()

                        # Determine derived subcategory for filtering
                        # Normalize a bit (lowercase check)
                        sc_lower = current_subcat.lower()
                        stk_lower = current_stk.lower()

                        derived_subcat = current_subcat

                        # H&S logic
                        if "health and safety" in sc_lower:
                            if "workers" in stk_lower:
                                derived_subcat = "Health and Safety (Workers)"
                            elif "society" in stk_lower or "local" in stk_lower:
                                derived_subcat = "Health and Safety (Society)"
                            elif "children" in stk_lower:
                                derived_subcat = "Health and Safety (Children)"
                            else:
                                # Fallback if neither detected, or maybe "Consumers"?
                                # Keep original name or map to one?
                                # Let's keep original if we can't decide,
                                # OR if user selected "Health and Safety (Workers)" and we have ambiguous, we skip?
                                # Ideally we map to one of the constants if possible.
                                pass

                        # Filter by Subcategory if needed
                        if filter_active:
                            # Check if derived_subcat is in selected list
                            if derived_subcat not in selected_subcats:
                                continue

                        is_indicator = False
                        is_process = False
                        name = ""
                        process_name = ""

                        # Check Indicator (Col C)
                        if pd.notna(row[ind_col]) and str(row[ind_col]).strip():
                            is_indicator = True
                            name = str(row[ind_col]).strip()

                        # Check Process (Col D)
                        if pd.notna(row[proc_col]) and str(row[proc_col]).strip():
                            # If it's an indicator row, it might sometimes have text in D?
                            # Usually indicator row has empty D.
                            # Let's assume if C is present, it's indicator.
                            # If C is empty and D is present, it's process.
                            if not is_indicator:
                                is_process = True
                                name = str(row[proc_col]).strip()
                                process_name = name

                        if not is_indicator and not is_process:
                            continue

                        # Extract Data
                        raw_val_col = col_map.get("raw")
                        raw_val, unit = (
                            parse_val_and_unit(row[raw_val_col])
                            if raw_val_col
                            else (0.0, "")
                        )

                        act_val_col = col_map.get("activity")
                        act_val, _ = (
                            parse_val_and_unit(row[act_val_col])
                            if act_val_col
                            else (0.0, "")
                        )

                        row_data = {
                            "Indicator (SOCA)": name,
                            "Process": process_name,  # New column
                            "Activity value (work hours)": act_val,
                            "Raw value": raw_val,
                            "Unit": unit,
                            "File": file_label,
                            "children": [],  # List to hold child rows
                            "type": "indicator" if is_indicator else "process",
                        }

                        # Extract Risks
                        for rk in RISK_COLS:
                            val = 0.0
                            if rk in col_map:
                                val, _ = parse_val_and_unit(row[col_map[rk]])
                            row_data[rk] = val * 100.0

                        if is_indicator:
                            all_root_items.append(row_data)
                            last_indicator_item = row_data
                        elif is_process and last_indicator_item:
                            last_indicator_item["children"].append(row_data)

                except Exception as e:
                    print(f"Skipping {filename} due to error: {e}")
                    continue

            if not all_root_items:
                self.root.after(
                    0,
                    lambda: self.finish_generation(
                        None, "No se encontraron datos que coincidan con los criterios."
                    ),
                )
            else:
                # Prepare flat dataframe for export/compatibility, but keep structure in self.df_result if needed?
                # For finish_generation, we will pass the hierarchical structure specially.
                # However, finish_generation expects a DF or we change it.
                # Let's change finish_generation to accept the list of dicts.

                # We sort the roots by name for display consistency
                all_root_items.sort(key=lambda x: x["Indicator (SOCA)"])

                self.root.after(
                    0,
                    lambda: self.finish_generation(
                        all_root_items,
                        f"Se generaron {len(all_root_items)} indicadores.",
                    ),
                )

        except Exception as e:
            err_msg = f"Error: {str(e)}"
            self.root.after(0, lambda: self.finish_generation(None, err_msg))

    def finish_generation(self, data, msg):
        self.progress.stop()
        self.progress.pack_forget()
        self.toggle_ui(True)
        self.status_label.config(text=msg)

        if data is not None:
            # data is now a list of dicts (hierarchical)
            self.hierarchical_data = data  # Store for export

            self.btn_save.config(state="normal")

            # Configure Treeview columns
            # We use #0 for the Name/Hierarchy
            display_cols = [
                "Activity value (work hours)",
                "Raw value",
                "Unit",
                "Process",
                "VHR",
                "HR",
                "MR",
                "LR",
                "VLR",
                "ND",
                "File",
            ]

            self.tree.configure(columns=display_cols, displaycolumns=display_cols)
            # Configure column heads
            self.tree.heading("#0", text="Indicator")
            self.tree.column("#0", width=400, anchor="w")

            for col in display_cols:
                self.tree.heading(col, text=col)
                width = 60
                if col == "File":
                    width = 150
                elif col == "Unit":
                    width = 80
                elif col == "Process":
                    width = 300
                elif col == "Activity value (work hours)":
                    width = 120
                self.tree.column(
                    col, width=width, anchor="center" if col != "Process" else "w"
                )

            # Recursive function to insert items
            def insert_item(parent_node, item):
                values = []
                for col in display_cols:
                    val = item.get(col, "")
                    if col in [
                        "Activity value (work hours)",
                        "Raw value",
                        "VHR",
                        "HR",
                        "MR",
                        "LR",
                        "VLR",
                        "ND",
                    ]:
                        try:
                            val = f"{float(val):.4f}"
                        except (ValueError, TypeError):
                            pass
                    values.append(val)

                # Name is in "Indicator (SOCA)"
                text = item.get("Indicator (SOCA)", "")
                node_id = self.tree.insert(
                    parent_node, "end", text=text, values=values, open=False
                )  # Start collapsed

                for child in item.get("children", []):
                    insert_item(node_id, child)

            for root_item in data:
                insert_item("", root_item)

            if "Error" in msg:
                messagebox.showerror("Error", msg)
            else:
                pass  # Silent success
        else:
            self.hierarchical_data = None
            self.btn_save.config(state="disabled")
            if "Error" in msg:
                messagebox.showerror("Error", msg)
            else:
                messagebox.showwarning("Aviso", msg)

    def save_excel(self):
        if not hasattr(self, "hierarchical_data") or self.hierarchical_data is None:
            return

        fpath = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel Files", "*.xlsx")],
            initialfile=DEFAULT_OUTPUT_FILE,
        )
        if fpath:
            try:
                # Flatten hierarchy for export
                flat_data = []
                for root_item in self.hierarchical_data:
                    # Add parent
                    flat_data.append(root_item.copy())
                    # Add children
                    for child in root_item.get("children", []):
                        flat_data.append(child.copy())

                # Create DataFrame
                cols_order = [
                    "Indicator (SOCA)",
                    "Process",
                    "Activity value (work hours)",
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

                df_export = pd.DataFrame(flat_data)

                # Filter/Order columns if they exist
                final_cols = [c for c in cols_order if c in df_export.columns]
                df_export = df_export[final_cols]

                with pd.ExcelWriter(fpath, engine="openpyxl") as writer:
                    df_export.to_excel(writer, index=False, sheet_name="Matrix")
                messagebox.showinfo(
                    "Guardado", f"Archivo guardado exitosamente en:\n{fpath}"
                )
            except Exception as e:
                messagebox.showerror("Error Guardando", str(e))

    def toggle_ui(self, enable):
        # self.btn_save state is managed separately based on data availability
        # but we should disable it during processing
        if not enable:
            self.btn_save.config(state="disabled")
        elif self.df_result is not None:
            self.btn_save.config(state="normal")

        # We can disable generate button
        # But for simplicity, let's just disabling text entries?
        # Actually usually filtering inputs is fine to keep enabled, but prevent re-entry.
        # Let's just update the status label which is enough for this simple tool.


if __name__ == "__main__":
    root = tk.Tk()
    app = MatrixApp(root)
    root.mainloop()
