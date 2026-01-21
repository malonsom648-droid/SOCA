#!/usr/bin/env python3
"""
gui.py

Interfaz gráfica (Tkinter) para:
 - Buscar procesos en la base SOCA JSON por palabras (coma-separadas).
 - Ejecutar el cálculo LCA (separa flujos ambientales y sociales) para un ID seleccionado.

Basado en la lógica que proporcionaste (search + calculate).
"""

import os
import json
import json
import re
import threading
import queue
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import lca_logic  # Import the new logic module

# -----------------------
# Ajusta esta ruta si es necesario
# -----------------------
DB_PATH = (
    r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\SOCA JSON"
)

# -----------------------
# Heurísticas sociales (mismas que en tu script)
# -----------------------
SOCIAL_KEYWORDS = {
    "forced",
    "labour",
    "labor",
    "child",
    "wage",
    "poverty",
    "gender",
    "rights",
    "employment",
    "corruption",
    "education",
    "safety",
    "human",
    "work",
    "living wage",
    "displaced",
    "unemployment",
    "union",
    "illiteracy",
    "maternity",
    "forced labour",
    "forced labor",
    "food insecurity",
    "access to internet",
    "health expenditure",
    "freedom",
    "traffick",
    "child marriage",
    "human rights",
}

RISK_OPPORT_PATTERN = re.compile(
    r";\s*(very\s+high|high|medium|low|very\s+low|no\s+data)\b(?:\s*(risk|opportunity))?",
    flags=re.IGNORECASE,
)


# -----------------------
# Utilidades JSON & búsqueda
# -----------------------
def load_json_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def gather_json_files(root):
    files = []
    for dirpath, _, filenames in os.walk(root):
        for f in filenames:
            if f.lower().endswith(".json"):
                files.append(os.path.join(dirpath, f))
    return files


def find_process_name(obj):
    if not isinstance(obj, dict):
        return None
    if "name" in obj and isinstance(obj["name"], str):
        return obj["name"]
    if "label" in obj and isinstance(obj["label"], str):
        return obj["label"]
    if "name" in obj and isinstance(obj["name"], dict):
        return obj["name"].get("en")
    return None


# search worker (runs in a thread)
def search_worker(terms, work_queue, stop_event):
    """
    terms: list of regex strings
    work_queue: queue to send back results/progress
    stop_event: threading.Event to cancel early
    """
    root = DB_PATH
    if not os.path.isdir(root):
        work_queue.put(("error", f"Carpeta no encontrada: {root}"))
        return

    files = gather_json_files(root)
    total = len(files)
    if total == 0:
        work_queue.put(("error", f"No se encontraron ficheros JSON en {root}"))
        return

    # compile regex patterns for terms
    term_patterns = [re.compile(re.escape(t), re.IGNORECASE) for t in terms]

    found = []

    for idx, jf in enumerate(files, start=1):
        if stop_event.is_set():
            work_queue.put(("stopped", None))
            return
        data = load_json_file(jf)
        if not data:
            # update progress anyway
            work_queue.put(("progress", (idx, total)))
            continue
        type_val = data.get("@type") or data.get("type")
        if not type_val or str(type_val).lower() != "process":
            work_queue.put(("progress", (idx, total)))
            continue
        name = find_process_name(data)
        if name:
            for pat in term_patterns:
                if pat.search(name):
                    pid = data.get("@id") or data.get("id")
                    folder = os.path.relpath(os.path.dirname(jf), root)
                    found.append(
                        {
                            "name": name,
                            "id": pid,
                            "folder": folder,
                            "file": os.path.basename(jf),
                        }
                    )
                    break
        # send incremental progress and occasional result
        if idx % 50 == 0:
            # send batch of results
            if found:
                work_queue.put(("results", found.copy()))
                found.clear()
        work_queue.put(("progress", (idx, total)))

    # send any remaining
    if found:
        work_queue.put(("results", found.copy()))
    work_queue.put(("done_search", None))


# -----------------------
# LCA logic (separation environmental/social)
# -----------------------
def looks_like_social_by_name(name):
    if not name or not isinstance(name, str):
        return False
    nl = name.lower()
    if RISK_OPPORT_PATTERN.search(name):
        return True
    for k in SOCIAL_KEYWORDS:
        if k in nl:
            return True
    return False


def calculate_lca_for_process(process, work_queue=None, stop_event=None):
    """
    process: dict loaded from JSON
    work_queue: optional, to send progress updates (current, total)
    Returns: env dict, soc dict
    """
    # Use the separated logic
    env = lca_logic.calculate_environmental(process, stop_event=stop_event)
    soc = lca_logic.calculate_social_hierarchical(process, stop_event=stop_event)

    return env, soc


# -----------------------
# GUI App
# -----------------------
class LCAApp:
    def __init__(self, root):
        self.root = root
        root.title("SOCA LCA GUI")
        # main frames
        frm_top = ttk.Frame(root, padding=8)
        frm_top.pack(fill="x")
        frm_middle = ttk.Frame(root, padding=8)
        frm_middle.pack(fill="both", expand=True)
        frm_bottom = ttk.Frame(root, padding=8)
        frm_bottom.pack(fill="x")

        # --- Top: Search controls
        ttk.Label(frm_top, text="Palabras búsqueda (coma-separadas):").grid(
            row=0, column=0, sticky="w"
        )
        self.entry_terms = ttk.Entry(frm_top, width=60)
        self.entry_terms.grid(row=0, column=1, padx=6, sticky="w")
        self.entry_terms.insert(0, "methanol")  # ejemplo

        self.btn_search = ttk.Button(frm_top, text="Buscar", command=self.on_search)
        self.btn_search.grid(row=0, column=2, padx=6)

        ttk.Label(frm_top, text="Process ID:").grid(
            row=1, column=0, sticky="w", pady=(6, 0)
        )
        self.entry_id = ttk.Entry(frm_top, width=60)
        self.entry_id.grid(row=1, column=1, sticky="w", padx=6, pady=(6, 0))

        self.btn_run = ttk.Button(frm_top, text="Ejecutar LCA", command=self.on_run_lca)
        self.btn_run.grid(row=1, column=2, padx=6, pady=(6, 0))

        # Search progress
        self.search_progress = ttk.Progressbar(
            frm_top, orient="horizontal", mode="determinate", length=300
        )
        self.search_progress.grid(row=0, column=3, padx=8)

        # LCA progress
        self.lca_progress = ttk.Progressbar(
            frm_top, orient="horizontal", mode="determinate", length=300
        )
        self.lca_progress.grid(row=1, column=3, padx=8)

        # --- Middle: left=results, right=outputs
        left = ttk.Frame(frm_middle)
        left.pack(side="left", fill="y", padx=(0, 8))

        ttk.Label(left, text="Resultados (doble-clic para seleccionar ID)").pack(
            anchor="w"
        )

        # Frame for listbox + scrollbars
        frm_list = ttk.Frame(left)
        frm_list.pack(side="left", fill="both", expand=True)

        self.lst_results = tk.Listbox(frm_list, width=80, height=20)  # Increased width

        vsb = ttk.Scrollbar(frm_list, orient="vertical", command=self.lst_results.yview)
        hsb = ttk.Scrollbar(
            frm_list, orient="horizontal", command=self.lst_results.xview
        )

        self.lst_results.config(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.lst_results.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        frm_list.grid_rowconfigure(0, weight=1)
        frm_list.grid_columnconfigure(0, weight=1)

        right = ttk.Frame(frm_middle)
        right.pack(side="left", fill="both", expand=True)

        # Tabs
        self.notebook = ttk.Notebook(right)
        self.notebook.pack(fill="both", expand=True)

        # Tab Environmental
        self.tab_env = ttk.Frame(self.notebook, padding=4)
        self.notebook.add(self.tab_env, text="Flujos Ambientales")

        self.txt_env = scrolledtext.ScrolledText(self.tab_env, width=80, height=20)
        self.txt_env.pack(fill="both", expand=True)

        # Tab Social
        self.tab_soc = ttk.Frame(self.notebook, padding=4)
        self.notebook.add(self.tab_soc, text="Aspectos Sociales")

        # Treeview for Social
        cols = ("value", "raw_value", "unit")
        self.tree_soc = ttk.Treeview(self.tab_soc, columns=cols, selectmode="browse")
        self.tree_soc.heading("#0", text="Indicador / Categoría")
        self.tree_soc.heading("value", text="Activity Value")
        self.tree_soc.heading("raw_value", text="Raw Value")
        self.tree_soc.heading("unit", text="Unidad (Risk/Hrs)")

        self.tree_soc.column("#0", width=400)
        self.tree_soc.column("value", width=100, anchor="e")
        self.tree_soc.column("raw_value", width=100, anchor="e")
        self.tree_soc.column("unit", width=120, anchor="center")

        vsb_soc = ttk.Scrollbar(
            self.tab_soc, orient="vertical", command=self.tree_soc.yview
        )
        vsb_soc.pack(side="right", fill="y")
        self.tree_soc.configure(yscrollcommand=vsb_soc.set)
        self.tree_soc.pack(side="left", fill="both", expand=True)

        # Bottom: status
        self.lbl_status = ttk.Label(frm_bottom, text="Listo")
        self.lbl_status.pack(anchor="w")

        # internal
        self.search_thread = None
        self.search_stop = threading.Event()
        self.lca_thread = None
        self.lca_stop = threading.Event()
        self.queue = queue.Queue()
        self.results = []  # list of dicts {name,id,folder,file}

        # start queue polling
        self.root.after(100, self.poll_queue)

    # --------------
    # GUI actions
    # --------------
    def on_search(self):
        if self.search_thread and self.search_thread.is_alive():
            # already running -> request stop
            self.search_stop.set()
            return
        terms_raw = self.entry_terms.get().strip()
        if not terms_raw:
            messagebox.showwarning("Entrada vacía", "Introduce palabras para buscar.")
            return
        terms = [t.strip() for t in terms_raw.split(",") if t.strip()]
        if not terms:
            messagebox.showwarning("Entrada inválida", "No hay términos válidos.")
            return

        # reset
        self.lst_results.delete(0, "end")
        self.results.clear()
        self.search_progress["value"] = 0
        self.search_progress["maximum"] = 1
        self.lbl_status.config(text="Iniciando búsqueda...")
        self.search_stop.clear()

        # start thread
        self.search_thread = threading.Thread(
            target=search_worker,
            args=(terms, self.queue, self.search_stop),
            daemon=True,
        )
        self.search_thread.start()
        self.btn_search.config(text="Cancelar búsqueda")

    def on_result_double(self, event):
        sel = self.lst_results.curselection()
        if not sel:
            return
        idx = sel[0]
        item = self.results[idx]
        pid = item.get("id")
        if pid:
            self.entry_id.delete(0, "end")
            self.entry_id.insert(0, pid)

    def on_run_lca(self):
        pid = self.entry_id.get().strip()
        if not pid:
            messagebox.showwarning(
                "ID vacío", "Introduce un Process ID o selecciona un resultado."
            )
            return
        if self.lca_thread and self.lca_thread.is_alive():
            self.lca_stop.set()
            return

        # find process file quickly: look for filename matching id or scan
        self.lbl_status.config(text="Buscando proceso para LCA...")
        self.txt_env.delete("1.0", "end")
        for item in self.tree_soc.get_children():
            self.tree_soc.delete(item)
        self.lca_progress["value"] = 0
        self.lca_progress["maximum"] = 1
        self.lca_stop.clear()

        # start LCA worker in a thread
        self.lca_thread = threading.Thread(
            target=self.lca_worker, args=(pid,), daemon=True
        )
        self.lca_thread.start()
        self.btn_run.config(text="Cancelar LCA")

    # --------------
    # Workers
    # --------------
    def poll_queue(self):
        """Poll queue for messages from worker threads and update UI"""
        try:
            while True:
                msg = self.queue.get_nowait()
                typ = msg[0]
                data = msg[1]
                if typ == "error":
                    messagebox.showerror("Error", data)
                    self.lbl_status.config(text="Error")
                    self.btn_search.config(text="Buscar")
                elif typ == "progress":
                    idx, total = data
                    self.search_progress["maximum"] = total
                    self.search_progress["value"] = idx
                    self.lbl_status.config(text=f"Buscando... {idx}/{total}")
                elif typ == "results":
                    items = data
                    for it in items:
                        display = f"{it['name']}  —  {it['id']}"
                        self.lst_results.insert("end", display)
                        self.results.append(it)
                    self.lbl_status.config(
                        text=f"Resultados parciales: {len(self.results)}"
                    )
                elif typ == "done_search":
                    self.lbl_status.config(
                        text=f"Búsqueda finalizada. {len(self.results)} resultados."
                    )
                    self.btn_search.config(text="Buscar")
                    self.search_progress["value"] = self.search_progress["maximum"]
                elif typ == "stopped":
                    self.lbl_status.config(text="Búsqueda cancelada.")
                    self.btn_search.config(text="Buscar")
                elif typ == "lca_progress":
                    idx, total = data
                    self.lca_progress["maximum"] = total
                    self.lca_progress["value"] = idx
                    self.lbl_status.config(text=f"Calculando LCA... {idx}/{total}")
                elif typ == "lca_done":
                    env, soc = data
                    # pretty print to text widgets
                    self.txt_env.delete("1.0", "end")
                    if env:
                        for k, v in sorted(env.items(), key=lambda x: -abs(x[1])):
                            self.txt_env.insert("end", f"{k}: {v}\n")
                    else:
                        self.txt_env.insert(
                            "end", "No se detectaron flujos ambientales.\n"
                        )

                    # Update Social Treeview
                    # Clear previous items
                    for item in self.tree_soc.get_children():
                        self.tree_soc.delete(item)

                    if soc:
                        # soc is hierarchical: soc[stakeholder][category] -> list of items

                        # Sort stakeholders
                        for stakeholder in sorted(soc.keys()):
                            st_id = self.tree_soc.insert(
                                "", "end", text=stakeholder, open=True
                            )

                            cats = soc[stakeholder]
                            for category in sorted(cats.keys()):
                                cat_id = self.tree_soc.insert(
                                    st_id, "end", text=category, open=True
                                )

                                items = cats[category]
                                # Sort items by value desc
                                items.sort(key=lambda x: -abs(x["value"]))

                                for it in items:
                                    name = it["name"]
                                    val = it["value"]
                                    raw = it.get("raw_value", 0.0)
                                    risk = it["risk"]

                                    try:
                                        disp_val = f"{val:.6f}"
                                    except:
                                        disp_val = str(val)

                                    try:
                                        disp_raw = f"{raw:.6f}"
                                    except:
                                        disp_raw = str(raw)

                                    disp_unit = risk if risk else "Risk/Hrs"

                                    self.tree_soc.insert(
                                        cat_id,
                                        "end",
                                        text=name,
                                        values=(disp_val, disp_raw, disp_unit),
                                    )

                    else:
                        self.tree_soc.insert(
                            "",
                            "end",
                            text="No se detectaron flujos sociales",
                            values=("", "", ""),
                        )
                    self.lbl_status.config(text="LCA completado.")
                    self.btn_run.config(text="Ejecutar LCA")
                    self.lca_progress["value"] = self.lca_progress["maximum"]
                elif typ == "lca_stopped":
                    self.lbl_status.config(text="LCA cancelado.")
                    self.btn_run.config(text="Ejecutar LCA")
                else:
                    # unknown message
                    pass
                self.queue.task_done()
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.poll_queue)

    def lca_worker(self, pid):
        """
        Busca el proceso por ID (scan) y ejecuta calculate_lca_for_process.
        Envia progreso y resultados por self.queue.
        """
        # first try fast filename matching
        folder = DB_PATH
        candidate = os.path.join(folder, f"{pid}.json")
        process = None
        if os.path.isfile(candidate):
            data = load_json_file(candidate)
            if data:
                pid_in = data.get("@id") or data.get("id")
                if pid_in == pid or pid_in is None:
                    process = data

        if process is None:
            # scan files (with progress)
            files = gather_json_files(folder)
            total_files = len(files)
            found_path = None
            for idx, jf in enumerate(files, start=1):
                if self.lca_stop.is_set():
                    self.queue.put(("lca_stopped", None))
                    return
                data = load_json_file(jf)
                if not data:
                    self.queue.put(("lca_progress", (idx, total_files)))
                    continue
                pid_in = data.get("@id") or data.get("id")
                if pid_in == pid:
                    process = data
                    found_path = jf
                    self.queue.put(("lca_progress", (idx, total_files)))
                    break
                # update progress occasionally
                if idx % 200 == 0:
                    self.queue.put(("lca_progress", (idx, total_files)))
            # if not found, inform
            if process is None:
                self.queue.put(("error", f"No se encontró el proceso con ID {pid}"))
                return

        # now we have the process dict, call calculate_lca_for_process
        env, soc = calculate_lca_for_process(
            process, work_queue=self.queue, stop_event=self.lca_stop
        )
        if self.lca_stop.is_set():
            self.queue.put(("lca_stopped", None))
            return

        self.queue.put(("lca_done", (env, soc)))


# -----------------------
# Entrypoint
# -----------------------
def main():
    root = tk.Tk()
    app = LCAApp(root)
    root.geometry("1200x700")
    root.mainloop()


if __name__ == "__main__":
    main()
