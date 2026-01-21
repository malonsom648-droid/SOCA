#!/usr/bin/env python3
"""
calculo.py — SOCA-aware LCA with characterization index

- Construye un índice (char_map) escaneando todos los JSON en DB_PATH buscando
  pares (flow_id -> numeric factor) en estructuras de caracterización.
- Durante LCA, para flujos sociales:
    1) usa char_map if available (factor * amount if amount exists; else factor)
    2) busca numéricos en flow (recursivo)
    3) busca numéricos en exchange (recursivo)
    4) usa amount
    5) ultimo recurso: aplicar factor por sufijo riesgo (psilca_factor)
- Imprime diagnóstico con conteos por método y muestra ejemplos.
"""

import os
import json
import re
from collections import Counter
from tqdm import tqdm

DB_PATH = (
    r"C:\Users\alonsomm\OneDrive - UNICAN\Escritorio\Todo\Antigravity SOCA\SOCA JSON"
)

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
    "food insecurity",
    "internet",
    "health expenditure",
    "freedom",
    "traffick",
    "marriage",
}

RISK_OPPORT_PATTERN = re.compile(
    r";\s*(very\s+high|high|medium|low|very\s+low|no\s+data)\b(?:\s*(risk|opportunity))?",
    flags=re.IGNORECASE,
)

PSILCA_FACTOR = {
    "very low": 0.01,
    "low": 0.1,
    "medium": 1.0,
    "high": 10.0,
    "very high": 100.0,
    "no data": 0.1,
}

NUMERIC_HINT_KEYS = (
    "score",
    "factor",
    "value",
    "impact",
    "level",
    "amount",
    "quantity",
    "qty",
    "score_value",
)


def gather_json_files(root):
    files = []
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            if fn.lower().endswith(".json"):
                files.append(os.path.join(dirpath, fn))
    return files


def load_json_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def looks_like_social_by_name(name):
    if not name or not isinstance(name, str):
        return False
    if RISK_OPPORT_PATTERN.search(name):
        return True
    nl = name.lower()
    for k in SOCIAL_KEYWORDS:
        if k in nl:
            return True
    return False


def get_flow_id_from_obj(obj):
    if isinstance(obj, dict):
        if "@id" in obj:
            return obj["@id"]
        if "id" in obj:
            return obj["id"]
        if "flow" in obj and isinstance(obj["flow"], (str, dict)):
            return get_flow_id_from_obj(obj["flow"])
    if isinstance(obj, str):
        return obj
    return None


def find_first_numeric_recursive(obj, path=""):
    if isinstance(obj, (int, float)) and not isinstance(obj, bool):
        return float(obj), path or "root"
    if isinstance(obj, str):
        s = obj.strip()
        try:
            if s != "":
                return float(s), path or "root"
        except Exception:
            return None, None
    if isinstance(obj, dict):
        for k in NUMERIC_HINT_KEYS:
            if k in obj:
                v = obj[k]
                if isinstance(v, (int, float)):
                    return float(v), f"{path}.{k}" if path else k
                if isinstance(v, str):
                    try:
                        return float(v), f"{path}.{k}" if path else k
                    except Exception:
                        pass
        for k, v in obj.items():
            new_path = f"{path}.{k}" if path else k
            val, found = find_first_numeric_recursive(v, new_path)
            if val is not None:
                return val, found
        return None, None
    if isinstance(obj, (list, tuple)):
        for i, item in enumerate(obj):
            new_path = f"{path}[{i}]" if path else f"[{i}]"
            val, found = find_first_numeric_recursive(item, new_path)
            if val is not None:
                return val, found
    return None, None


def build_char_map(json_files):
    char_map = {}
    total_files = len(json_files)
    pbar = tqdm(json_files, desc="Indexando caracterizaciones", unit="archivo")
    for jf in pbar:
        data = load_json_file(jf)
        if not data:
            continue

        def scan(obj, base_path=""):
            if isinstance(obj, dict):
                if "flow" in obj:
                    flow_obj = obj["flow"]
                    flow_id = get_flow_id_from_obj(flow_obj)
                    for k in NUMERIC_HINT_KEYS:
                        if k in obj:
                            v = obj[k]
                            try:
                                if isinstance(v, (int, float)):
                                    char_map.setdefault(flow_id, float(v))
                                elif isinstance(v, str):
                                    char_map.setdefault(flow_id, float(v.strip()))
                            except Exception:
                                pass
                    for k in (
                        "factor",
                        "amount",
                        "value",
                        "score",
                        "impact",
                        "coefficient",
                    ):
                        if k in obj:
                            v = obj[k]
                            try:
                                if isinstance(v, (int, float)):
                                    char_map.setdefault(flow_id, float(v))
                                elif isinstance(v, str):
                                    char_map.setdefault(flow_id, float(v.strip()))
                            except Exception:
                                pass
                for k, v in obj.items():
                    scan(v, f"{base_path}.{k}" if base_path else k)
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    scan(item, f"{base_path}[{i}]" if base_path else f"[{i}]")

        scan(data)
    char_map = {k: v for k, v in char_map.items() if k is not None and v is not None}
    return char_map


def get_process_name(process):
    if "label" in process and isinstance(process["label"], str):
        return process["label"]
    name_field = process.get("name")
    if isinstance(name_field, str):
        return name_field
    if isinstance(name_field, dict):
        return name_field.get("en") or next(iter(name_field.values()), None)
    return "Unknown"


def find_process_by_id(json_files, search_id):
    for jf in tqdm(json_files, desc="Buscando proceso", unit="archivo"):
        data = load_json_file(jf)
        if not data:
            continue
        type_val = data.get("@type") or data.get("type")
        if not type_val or str(type_val).lower() != "process":
            continue
        pid = data.get("@id") or data.get("id")
        if pid == search_id:
            return data
    return None


def calculate_lca_using_char_map(process, char_map):
    exchanges = process.get("exchanges", []) or []
    env = {}
    soc = {}
    diag = []
    method_counts = Counter()

    if isinstance(exchanges, dict):
        tmp = []
        for v in exchanges.values():
            if isinstance(v, list):
                tmp.extend(v)
        exchanges = tmp
    if not isinstance(exchanges, list):
        exchanges = []

    social_amounts = []
    for ex in exchanges:
        if not isinstance(ex, dict):
            continue
        name = ex.get("name") or ex.get("label") or (ex.get("flow") or {}).get("name")
        if isinstance(name, dict):
            name = name.get("en") if name.get("en") else next(iter(name.values()), None)
        if not name:
            continue
        if looks_like_social_by_name(name):
            raw_amount = ex.get("amount", None)
            try:
                if isinstance(raw_amount, (int, float)):
                    social_amounts.append(float(raw_amount))
                elif isinstance(raw_amount, str):
                    social_amounts.append(float(raw_amount.strip()))
            except Exception:
                pass
    amounts_vary = len(set(social_amounts)) > 1

    for ex in tqdm(exchanges, desc="Calculando LCA", unit="exchange"):
        if not isinstance(ex, dict):
            continue
        raw_name = (
            ex.get("name") or ex.get("label") or (ex.get("flow") or {}).get("name")
        )
        if isinstance(raw_name, dict):
            raw_name = (
                raw_name.get("en")
                if raw_name.get("en")
                else next(iter(raw_name.values()), None)
            )
        if not raw_name:
            continue
        name = raw_name

        raw_amount = ex.get("amount", None)
        raw_amount_f = None
        try:
            if raw_amount is None:
                raw_amount_f = None
            elif isinstance(raw_amount, (int, float)):
                raw_amount_f = float(raw_amount)
            elif isinstance(raw_amount, str):
                raw_amount_f = float(raw_amount.strip())
        except Exception:
            raw_amount_f = None

        flow_obj = ex.get("flow") or {}
        flow_id = get_flow_id_from_obj(flow_obj)

        if looks_like_social_by_name(name):
            chosen = None
            method = None
            detail = None

            # CORRECCIÓN: char_map * amount
            if flow_id and flow_id in char_map:
                factor = char_map[flow_id]
                base = raw_amount_f if raw_amount_f is not None else 1.0
                chosen = factor * base
                method = "char_map * amount"
                detail = f"flow_id={flow_id}, factor={factor}, amount={base}"
                method_counts[method] += 1

            if chosen is None:
                val, path = find_first_numeric_recursive(flow_obj, "flow")
                if val is not None:
                    base = raw_amount_f if raw_amount_f is not None else 1.0
                    chosen = float(val) * base
                    method = "flow_numeric * amount"
                    detail = path
                    method_counts[method] += 1

            if chosen is None:
                val2, path2 = find_first_numeric_recursive(ex, "exchange")
                if val2 is not None:
                    if "amount" in (path2 or "") and not amounts_vary:
                        pass
                    else:
                        base = raw_amount_f if raw_amount_f is not None else 1.0
                        chosen = float(val2) * base
                        method = f"exchange_numeric({path2}) * amount"
                        detail = path2
                        method_counts[method] += 1

            if chosen is None and raw_amount_f is not None:
                chosen = raw_amount_f
                method = "amount"
                detail = "exchange.amount"
                method_counts[method] += 1

            # CORRECCIÓN: psilca_factor * amount
            if chosen is None:
                m = RISK_OPPORT_PATTERN.search(name)
                if m:
                    rt = m.group(1).lower()
                    factor = PSILCA_FACTOR.get(rt, None)
                    base = raw_amount_f if raw_amount_f is not None else 1.0
                    if factor is not None:
                        chosen = base * factor
                        method = f"psilca_factor:{rt}"
                        detail = f"factor={factor}, base={base}"
                        method_counts[method] += 1

            if chosen is None:
                chosen = 0.0
                method = "zero_fallback"
                detail = ""
                method_counts[method] += 1

            soc[name] = soc.get(name, 0.0) + float(chosen)
            diag.append((name, chosen, method, detail))
        else:
            amt_val = None
            if raw_amount_f is not None:
                amt_val = raw_amount_f
                method_counts["env_amount"] += 1
            else:
                val, path = find_first_numeric_recursive(
                    ex.get("flow", {}) or {}, "flow"
                )
                if val is not None:
                    amt_val = float(val)
                    method_counts["env_flow_numeric"] += 1
                else:
                    val2, path2 = find_first_numeric_recursive(ex, "exchange")
                    if val2 is not None:
                        amt_val = float(val2)
                        method_counts["env_exchange_numeric"] += 1
                    else:
                        amt_val = 0.0
                        method_counts["env_zero_fallback"] += 1
            env[name] = env.get(name, 0.0) + float(amt_val)

    return env, soc, diag, method_counts


# ----------------- Entrypoint -----------------
def main():
    search_id = input("Introduce el ID del proceso a calcular: ").strip()
    if not search_id:
        print("No se introdujo ID. Abortando.")
        return

    print("Recopilando archivos JSON...")
    files = gather_json_files(DB_PATH)
    print(f"Encontrados {len(files)} archivos JSON.")

    print(
        "Construyendo índice de caracterizaciones (char_map). Esto puede tardar un poco..."
    )
    char_map = build_char_map(files)
    print(
        f"Caracterizaciones encontradas (flow_id -> factor): {len(char_map)} entradas."
    )

    process = find_process_by_id(files, search_id)
    if not process:
        print(f"No se encontró ningún proceso con ID {search_id}")
        return

    print(f"Proceso encontrado: {get_process_name(process)} ({search_id})\n")

    env, soc, diag, method_counts = calculate_lca_using_char_map(process, char_map)

    print("=== Resumen: Flujos ambientales ===")
    if env:
        for k, v in sorted(env.items(), key=lambda x: -abs(x[1])):
            print(f"{k}: {v}")
    else:
        print("No se detectaron flujos ambientales.")

    print("\n=== Flujos sociales ===")
    if soc:
        for k, v in sorted(soc.items(), key=lambda x: -abs(x[1])):
            print(f"{k}: {v}")
    else:
        print("No se detectaron flujos sociales.")

    print("\n--- Diagnóstico (métodos usados) ---")
    for m, cnt in method_counts.most_common():
        print(f"{m}: {cnt}")

    print("\n(Muestra de 30 flujos sociales y método empleado)")
    for i, (name, val, method, detail) in enumerate(diag[:30]):
        print(f"{i + 1}. {name} -> value={val}  method={method}  detail={detail}")

    if char_map:
        print("\nEjemplo char_map (primeras 20 entradas):")
        shown = 0
        for k, v in list(char_map.items())[:20]:
            print(f"{k}: {v}")
            shown += 1
        if shown == 0:
            print("(char_map vacío)")

    print("\nTerminado.")


if __name__ == "__main__":
    main()
