#!/usr/bin/env python3
import os
import json
import re
import csv

DB_PATH = (
    r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\SOCA JSON"
)


def load_json_file(path):
    with open(path, encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            # JSONL improbable aquí, ignoramos
            return None


def find_process_name(obj):
    """
    Extrae el nombre de un proceso: label o name (str o dict)
    """
    if not isinstance(obj, dict):
        return None
    # Check for direct string name (common in this dataset)
    if "name" in obj and isinstance(obj["name"], str):
        return obj["name"]
    # Check for label
    if "label" in obj and isinstance(obj["label"], str):
        return obj["label"]
    # Check for localized name
    if "name" in obj and isinstance(obj["name"], dict):
        return obj["name"].get("en")
    return None


def gather_json_files(root):
    """
    Recursivamente encuentra todos los archivos .json
    """
    files = []
    print(f"Scanning directory: {root}")
    for dirpath, _, filenames in os.walk(root):
        for f in filenames:
            if f.lower().endswith(".json"):
                files.append(os.path.join(dirpath, f))
    print(f"Found {len(files)} JSON files.")
    return files


def main():
    term = input("Introduce la palabra a buscar (ej. methanol): ").strip()
    if not term:
        print("No se introdujo palabra. Abortando.")
        return

    json_files = gather_json_files(DB_PATH)
    results = []

    print("Searching...")
    count = 0
    for jf in json_files:
        count += 1
        if count % 1000 == 0:
            print(f"Processed {count}/{len(json_files)} files...", end="\r")

        data = load_json_file(jf)
        if not data:
            continue

        # Filtrar solo procesos
        # Check both "type" and "@type"
        type_val = data.get("@type") or data.get("type")
        if not type_val or type_val.lower() != "process":
            continue

        name = find_process_name(data)
        if name and re.search(term, name, re.IGNORECASE):
            results.append(
                {
                    "name": name,
                    "id": data.get("@id") or data.get("id"),
                    "folder": os.path.relpath(os.path.dirname(jf), DB_PATH),
                    "file": os.path.basename(jf),
                }
            )
    print(f"Processed {count}/{len(json_files)} files... Done.")

    if not results:
        print(f"No se encontraron procesos que contengan '{term}'.")
        return

    print(f"\nEncontradas {len(results)} coincidencias:\n")
    for r in results:
        print(f"Name  : {r['name']}")
        print(f"ID    : {r['id']}")
        print(f"Folder: {r['folder']}")
        print(f"File  : {r['file']}\n")

    # Guardar CSV
    safe_term = re.sub(r"\W+", "_", term)
    csv_path = os.path.join(DB_PATH, f"search_results_{safe_term}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "id", "folder", "file"])
        writer.writeheader()
        for r in results:
            writer.writerow(r)
    print(f"CSV guardado en: {csv_path}")


if __name__ == "__main__":
    main()
