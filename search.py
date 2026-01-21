#!/usr/bin/env python3
import os
import json
import re
import csv
from multiprocessing import Pool, cpu_count
from tqdm import tqdm  # barra de progreso

DB_PATH = (
    r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\SOCA JSON"
)

# ===============================
# FUNCIONES DE PROCESAMIENTO
# ===============================


def load_json_file(path):
    """Carga un JSON, devuelve dict o None"""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return None


def find_process_name(obj):
    """Extrae nombre de un proceso: name(str), label o name.en"""
    if not isinstance(obj, dict):
        return None
    if "name" in obj and isinstance(obj["name"], str):
        return obj["name"]
    if "label" in obj and isinstance(obj["label"], str):
        return obj["label"]
    if "name" in obj and isinstance(obj["name"], dict):
        return obj["name"].get("en")
    return None


def process_file(args):
    """Función para multiprocessing: procesa un solo archivo"""
    jf, terms, root_path = args
    results = []

    data = load_json_file(jf)
    if not data:
        return results

    # Solo procesos
    type_val = data.get("@type") or data.get("type")
    if not type_val or type_val.lower() != "process":
        return results

    name = find_process_name(data)
    if not name:
        return results

    matched_terms = [t for t in terms if re.search(t, name, re.IGNORECASE)]
    if matched_terms:
        results.append(
            {
                "name": name,
                "id": data.get("@id") or data.get("id"),
                "folder": os.path.relpath(os.path.dirname(jf), root_path),
                "file": os.path.basename(jf),
                "matches": ", ".join(matched_terms),
            }
        )
    return results


def gather_json_files(root):
    """Recursivamente recoge todos los archivos .json"""
    files = []
    for dirpath, _, filenames in os.walk(root):
        for f in filenames:
            if f.lower().endswith(".json"):
                files.append(os.path.join(dirpath, f))
    return files


# ===============================
# MAIN
# ===============================


def main():
    raw_input = input(
        "Introduce las palabras a buscar (separadas por coma, ej. methanol,ethanol): "
    ).strip()
    if not raw_input:
        print("No se introdujeron palabras. Abortando.")
        return
    terms = [t.strip() for t in raw_input.split(",") if t.strip()]
    if not terms:
        print("No hay términos válidos. Abortando.")
        return

    print("Escaneando carpetas...")
    json_files = gather_json_files(DB_PATH)
    print(f"Encontrados {len(json_files)} archivos JSON.")

    # Multiprocesamiento
    print(f"Buscando con {cpu_count()} cores...")

    args_list = [(jf, terms, DB_PATH) for jf in json_files]
    results = []

    with Pool() as pool:
        # tqdm para barra de progreso
        for res in tqdm(
            pool.imap_unordered(process_file, args_list),
            total=len(args_list),
            desc="Procesando archivos",
        ):
            if res:
                results.extend(res)

    if not results:
        print("No se encontraron coincidencias.")
        return

    print(f"\nEncontradas {len(results)} coincidencias.\n")
    for r in results:
        print(f"Name   : {r['name']}")
        print(f"ID     : {r['id']}")
        print(f"Folder : {r['folder']}")
        print(f"File   : {r['file']}")
        print(f"Matches: {r['matches']}\n")

    # Guardar CSV
    csv_path = os.path.join(DB_PATH, "search_results_advanced.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["name", "id", "folder", "file", "matches"]
        )
        writer.writeheader()
        for r in results:
            writer.writerow(r)
    print(f"CSV guardado en: {csv_path}")


if __name__ == "__main__":
    main()
